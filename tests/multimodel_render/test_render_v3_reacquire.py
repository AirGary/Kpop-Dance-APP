"""render_v3 v3.6 gap-fill safety: no unverified repick, cross-member exclusion, absolute ReID ceiling.

Synthetic frames only (no video, no models).
"""
import importlib.util
import math
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("render_v3_t", ROOT / "scripts/trophy/render_v3.py")
rv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rv)

TARGET = [100, 100, 300, 700, 0.9]
FAR = [1500, 100, 1700, 700, 0.9]
POSE = [[0, 0, 0]] * 23
HIST_T = np.array([1.0, 0, 1.0, 0])   # target clothing (two halves)
HIST_O = np.array([0, 1.0, 0, 1.0])   # someone else


def vec(cos):
    """Unit ReID vector whose cosine to the target direction e0 is `cos`."""
    return np.array([cos, math.sqrt(1 - cos * cos), 0.0])


OTHER_VEC = np.array([0.0, 0.0, 1.0])


def scene(gap_cos=1.0):
    """60 samples: 0-19 clean target picks, 20-39 tracker gap, 40-59 picks with ReID distance 0.4."""
    frames, feats, reid = [], {}, {}
    for s in range(60):
        i = s * 6
        in_gap = 20 <= s < 40
        frames.append({"i": i, "t": s / 10, "boxes": [TARGET, FAR],
                       "ax": None if in_gap else 200.0, "pick": None if in_gap else 0,
                       "pose": POSE if s < 20 else None})
        feats[i] = [HIST_T, HIST_O]
        own = vec(1.0) if s < 20 else vec(gap_cos) if in_gap else vec(0.2)  # 0.5 * (1 - 0.2) = 0.4
        reid[i] = [own, OTHER_VEC]
    return frames, feats, reid


@pytest.fixture(autouse=True)
def defaults(monkeypatch):
    monkeypatch.setattr(rv, "BRIDGE", True)
    monkeypatch.setattr(rv, "REACQUIRE", True)


def reacquire(frames, feats, reid, claimed=None):
    return rv.reacquire_gaps(frames, feats, rv.target_model(frames, feats), reid, {}, claimed)


def test_reacquires_an_unclaimed_close_target():
    frames, feats, reid = scene()
    assert sorted(reacquire(frames, feats, reid)) == list(range(20, 40))


def test_box_held_by_another_member_is_rejected_not_given_to_runner_up():
    frames, feats, reid = scene()
    # make the runner-up (box 1) a candidate that would pass on its own: same clothing,
    # ReID distance 0.5 * (1 - 0.7) = 0.15 (< limit, and 0.15 behind the claimed best box)
    for f in frames[20:40]:
        feats[f["i"]] = [HIST_T, HIST_T]
        reid[f["i"]] = [vec(1.0), vec(0.7)]
    claimed = {s: {0} for s in range(20, 40)}
    assert reacquire(frames, feats, reid, claimed) == {}
    # control: the same runner-up is accepted once the best box is out of the scene
    for f in frames[20:40]:
        f["boxes"] = [FAR, TARGET]
        feats[f["i"]] = [HIST_O, HIST_T]
        reid[f["i"]] = [OTHER_VEC, vec(0.7)]
    assert set(reacquire(frames, feats, reid).values()) == {1}


def test_absolute_ceiling_overrides_a_loose_percentile(monkeypatch):
    # own picks: 20 at distance 0, 20 at 0.4 -> p90 0.4; gap target at 0.5 * (1 - 0.3) = 0.35
    frames, feats, reid = scene(gap_cos=0.3)
    assert reacquire(frames, feats, reid) == {}          # 0.35 > REACQUIRE_MAX_DIST 0.30
    monkeypatch.setattr(rv, "REACQUIRE_MAX_DIST", 0.5)
    assert sorted(reacquire(frames, feats, reid)) == list(range(20, 40))


def tight_scene(gap_cos, other_tracked):
    """Own picks all at distance 0 (own p90 = 0); gap target at 0.5 * (1 - gap_cos).

    `other_tracked` is the (clothing, ReID) of the second person while the tracker holds
    the target: that is where the negatives come from. In the gap she is clearly someone else.
    """
    frames, feats, reid = scene(gap_cos=gap_cos)
    for s, f in enumerate(frames):
        if 20 <= s < 40:
            continue
        reid[f["i"]][0] = vec(1.0)
        feats[f["i"]][1], reid[f["i"]][1] = other_tracked
    return frames, feats, reid


def test_limit_follows_negatives_not_the_targets_own_tight_spread():
    # v3.6 limit = own p90 = 0 would reject the target at 0.2; the nearest other
    # person is at distance 1.0, so the limit is the absolute ceiling 0.30
    frames, feats, reid = tight_scene(0.6, (HIST_O, OTHER_VEC))
    info = {}
    assert sorted(rv.reacquire_gaps(frames, feats, rv.target_model(frames, feats), reid, {}, None, info)) \
        == list(range(20, 40))
    assert info["limit"] == pytest.approx(rv.REACQUIRE_MAX_DIST)
    assert info["negatives"] == 40


def test_limit_shrinks_when_other_people_look_close():
    # other person looks like the target while tracked: same clothing, ReID 0.5 * (1 - 0.5) = 0.25
    # -> limit 0.25 - REACQUIRE_NEG_GAP < 0.2, the gap target is rejected
    frames, feats, reid = tight_scene(0.6, (HIST_T, vec(0.5)))
    info = {}
    assert rv.reacquire_gaps(frames, feats, rv.target_model(frames, feats), reid, {}, None, info) == {}
    assert info["negLow"] == pytest.approx(0.25)
    assert info["limit"] == pytest.approx(0.25 - rv.REACQUIRE_NEG_GAP)


def test_boxes_overlapping_the_pick_are_not_negatives():
    # a part-box inside the target (an arm, a duplicate) is not another person
    part = [120, 300, 220, 500, 0.5]
    frames, feats, reid = tight_scene(0.6, (HIST_O, OTHER_VEC))
    for s, f in enumerate(frames):
        if s >= 40:  # tracked, but not the clean frames the appearance model is built from
            f["boxes"] = [TARGET, FAR, part]
            feats[f["i"]] = feats[f["i"]] + [HIST_T]
            reid[f["i"]] = reid[f["i"]] + [vec(1.0)]
    info = {}
    rv.reacquire_gaps(frames, feats, rv.target_model(frames, feats), reid, {}, None, info)
    assert info["negatives"] == 40


def test_claimed_boxes_include_near_duplicates_and_skip_unanchored():
    dup = [102, 102, 302, 702, 0.8]
    mine = [{"i": 0, "boxes": [TARGET, dup, FAR], "ax": None, "pick": None},
            {"i": 6, "boxes": [TARGET, dup, FAR], "ax": None, "pick": None}]
    other = [{"i": 0, "boxes": [TARGET, dup, FAR], "ax": 200.0, "pick": 0},
             {"i": 6, "boxes": [TARGET, dup, FAR], "ax": None, "pick": 0}]
    assert rv.claimed_boxes(mine, [other]) == {0: {0, 1}}
    other[1]["boxes"] = [TARGET, FAR]
    with pytest.raises(ValueError):
        rv.claimed_boxes(mine, [other])


def test_gap_fill_with_implausible_size_becomes_unknown_not_a_neighbour():
    tall = [100, 100, 300, 1000, 0.9]       # same person position, height jumps x1.67 (> SIZE_JUMP)
    neighbour = [250, 100, 450, 700, 0.9]   # plausible size, inside the corridor: v3.5 swapped to it
    frames = []
    for s in range(40):
        gap = 18 <= s < 22
        frames.append({"i": s * 6, "t": s / 10, "boxes": [tall if gap else TARGET, neighbour],
                       "ax": None if gap else 200.0, "pick": None if gap else 0, "pose": None})
    tr = rv.track(frames)
    st = tr["stats"]
    assert st["bridged"] == 4 and st["gapRejected"] == 4 and st["repicked"] == 0
    assert all(tr["lost"][18:22]) and np.isnan(tr["scale"][18:22]).all()
