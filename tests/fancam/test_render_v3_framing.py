"""render_v3 v3.8 framing: no blurred padding while following, mixed-box centring,
cross-member exclusion for bridged gap fills. Synthetic data only (no video, no models)."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("render_v3_f", ROOT / "scripts/fancam/render_v3.py")
rv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rv)

H, W = 1440, 2560


@pytest.fixture(autouse=True)
def defaults(monkeypatch):
    monkeypatch.setattr(rv, "BRIDGE", True)
    monkeypatch.setattr(rv, "REACQUIRE", False)


def tracked(n=60, scale=600.0, cy=700.0, keypoints=None):
    t = np.arange(n) / 10
    return {"t": t, "scale": np.full(n, scale), "cx": np.full(n, 1280.0), "cy": np.full(n, cy),
            "keypoints": keypoints or [None] * n, "lost": np.zeros(n, dtype=bool)}


def pose(top, bottom, x=1280.0):
    p = np.zeros((23, 3))
    p[:, 0] = x
    p[:, 1] = np.linspace(top, bottom, 23)
    p[:, 2] = 0.9
    return p


def test_close_dancer_is_never_padded_while_following():
    # body 1100 px on a 1440 source: 1100 / 0.66 = 1667 > 1440 -> v3.7 padded, v3.8 caps at the source
    crops = rv.plan(tracked(scale=1100.0), 59.94, 360, W, H)
    assert crops["h"].max() <= H + 1e-6
    assert crops["y"].min() >= -1e-6 and (crops["y"] + crops["h"]).max() <= H + 1e-6


def test_allow_pad_restores_the_old_ceiling(monkeypatch):
    monkeypatch.setattr(rv, "MAX_CROP_H", 1.3)
    crops = rv.plan(tracked(scale=1100.0), 59.94, 360, W, H)
    assert crops["h"].max() > H


def test_off_centre_keypoints_slide_the_crop_instead_of_growing_it():
    # torso centre at 700 but the raised hands reach 150 and the feet 900: the extent
    # (750 px) fits in the 909 px crop once the centre moves up; symmetric growth did not
    kp = [pose(150, 900)] * 60
    crops = rv.plan(tracked(scale=600.0, cy=700.0, keypoints=kp), 59.94, 360, W, H)
    mid = slice(120, 240)
    assert np.allclose(crops["h"][mid], 600 / rv.TARGET_FILL, rtol=0.02)
    margin = rv.MARGIN * crops["h"][mid]
    assert (crops["y"][mid] <= 150 - margin + 2).all()
    assert (crops["y"][mid] + crops["h"][mid] >= 900 + margin - 2).all()


def frame(i, boxes, ax=None, pick=None, p=None):
    return {"i": i, "t": i / 10, "boxes": boxes, "ax": ax, "pick": pick, "pose": p}


def test_merged_box_in_a_gap_is_centred_on_the_target_path():
    solo = [1000, 300, 1200, 1100, 0.9]           # target alone, 200 px wide
    far = [2200, 300, 2400, 1100, 0.9]
    merged = [1000, 300, 1500, 1100, 0.9]         # target + neighbour to its right
    frames = []
    for s in range(30):
        if 10 <= s < 20:
            frames.append(frame(s, [merged, far]))
        else:
            frames.append(frame(s, [solo, far], ax=1100.0, pick=0))
    frames_bridged = {s: 0 for s in range(10, 20)}
    rv_bridge = rv.bridge_gaps
    try:
        rv.bridge_gaps = lambda *a, **k: frames_bridged
        tr = rv.track(frames)
    finally:
        rv.bridge_gaps = rv_bridge
    assert tr["stats"]["mixedCentred"] == 10
    # v3.7 centred at 1250 (between the two); now on the target's own path, inside the box
    assert np.allclose(tr["cx"][10:20], 1100.0)


def test_normal_width_gap_box_keeps_its_own_centre():
    solo = [1000, 300, 1200, 1100, 0.9]
    moved = [1100, 300, 1300, 1100, 0.9]
    frames = [frame(s, [moved] if 10 <= s < 20 else [solo], ax=None if 10 <= s < 20 else 1100.0,
                    pick=None if 10 <= s < 20 else 0) for s in range(30)]
    rv_bridge = rv.bridge_gaps
    try:
        rv.bridge_gaps = lambda *a, **k: {s: 0 for s in range(10, 20)}
        tr = rv.track(frames)
    finally:
        rv.bridge_gaps = rv_bridge
    assert tr["stats"]["mixedCentred"] == 0
    assert np.allclose(tr["cx"][10:20], 1200.0)


def test_bridge_never_fills_a_box_another_member_holds():
    a = [1000, 300, 1200, 1100, 0.9]
    frames = [frame(s, [a], ax=None if 5 <= s < 10 else 1100.0, pick=None if 5 <= s < 10 else 0)
              for s in range(15)]
    assert sorted(rv.bridge_gaps(frames)) == list(range(5, 10))
    info = {}
    claimed = {7: {0}, 8: {0}}
    filled = rv.bridge_gaps(frames, claimed=claimed, info=info)
    assert sorted(filled) == [5, 6, 9]
    assert info["bridgeClaimedRejected"] == 2


def test_metrics_count_padded_following_frames():
    crops = rv.plan(tracked(scale=600.0), 59.94, 360, W, H)
    report = rv.metrics(tracked(scale=600.0), crops, 59.94, None, W, H)
    assert report["paddedFollowingFrames"] == 0
