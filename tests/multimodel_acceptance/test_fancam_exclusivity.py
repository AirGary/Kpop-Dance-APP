"""Synthetic checks for check_fancam_exclusivity.py (no video, no models)."""
import importlib.util
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("excl", HERE / "check_fancam_exclusivity.py")
excl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(excl)
rv = excl.load_render_v3()


@pytest.fixture(autouse=True)
def tracker_mode():
    rv.BRIDGE, rv.REACQUIRE = False, False


def frames_with(boxes, picks, n=40):
    """n samples at 10 Hz, the same boxes every sample, pick/anchor per sample."""
    out = []
    for i in range(n):
        k = picks(i)
        ax = None if k is None else (boxes[k][0] + boxes[k][2]) / 2
        out.append({"i": i * 6, "t": i / 10, "ax": ax, "boxes": boxes, "pick": k, "pose": None})
    return out


BOXES = [[100, 100, 300, 700, 0.9], [600, 100, 800, 700, 0.9], [605, 105, 805, 705, 0.8]]


def test_distinct_people_no_conflict():
    a, _ = excl.select(rv, frames_with(BOXES, lambda i: 0), None, None)
    b, _ = excl.select(rv, frames_with(BOXES, lambda i: 1), None, None)
    assert excl.find_conflicts(rv, frames_with(BOXES, lambda i: 0), {"A": a, "B": b}, 0.6) == []


def test_same_box_is_conflict_only_where_shared():
    fa = frames_with(BOXES, lambda i: 0)
    a, _ = excl.select(rv, fa, None, None)
    b, _ = excl.select(rv, frames_with(BOXES, lambda i: 0 if 10 <= i < 15 else 1), None, None)
    conflicts = excl.find_conflicts(rv, fa, {"A": a, "B": b}, 0.6)
    assert [c["sample"] for c in conflicts] == list(range(10, 15))
    assert all(c["kind"] == "same-box" for c in conflicts)


def test_duplicate_detection_of_one_person_is_conflict():
    fa = frames_with(BOXES, lambda i: 1)
    a, _ = excl.select(rv, fa, None, None)
    b, _ = excl.select(rv, frames_with(BOXES, lambda i: 2), None, None)
    conflicts = excl.find_conflicts(rv, fa, {"A": a, "B": b}, 0.6)
    assert len(conflicts) == 40 and conflicts[0]["kind"] == "overlapping-boxes"


def test_lost_samples_are_not_counted():
    fa = frames_with(BOXES, lambda i: None if i < 20 else 0)
    a, stats = excl.select(rv, fa, None, None)
    b, _ = excl.select(rv, frames_with(BOXES, lambda i: 0 if i < 20 else 1), None, None)
    assert stats["lost"] == 20
    assert excl.find_conflicts(rv, fa, {"A": a, "B": b}, 0.6) == []


def test_size_jump_repick_is_reported():
    boxes = [[100, 100, 300, 700, 0.9], [120, 500, 280, 560, 0.9], [130, 120, 290, 690, 0.9]]
    # anchor sits on box 0 most of the time; at sample 20 the pick is a tiny box -> repicked to box 2
    fs = frames_with(boxes, lambda i: 1 if i == 20 else 0)
    fs[20]["ax"] = 200
    d, stats = excl.select(rv, fs, None, None)
    assert stats["repicked"] == 1 and d[20]["box"] in (0, 2) and d[20]["original"] == 1


def test_runs_group_contiguous_sources():
    d = [None, {"source": "reacquired"}, {"source": "reacquired"}, None, {"source": "reacquired"}]
    fs = [{"t": i / 10} for i in range(5)]
    assert excl.runs(fs, d, "reacquired") == [
        {"start_t": 0.1, "end_t": 0.2, "samples": 2}, {"start_t": 0.4, "end_t": 0.4, "samples": 1}]
