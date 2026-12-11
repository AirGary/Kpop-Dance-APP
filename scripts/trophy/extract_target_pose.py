"""Extract the Trophy gray-cap dancer's per-frame box and body pose (A1 input).

Runs on the Mac that has the hash-gated models (.local-ai/models). For each
sampled frame it detects every person with RTMDet-m, picks the one at the v2
manual anchor (scaled to this source's width, tie-broken by overlap with the
previous pick), and runs RTMPose-m WholeBody on that box only. Output is a
small JSON: all person boxes per sampled frame (so the pick can be redone
elsewhere) plus 23 body+foot keypoints of the picked person.

Usage (repository root, Mac):
  PYTHONPATH=backend/workers/analysis .local-ai/venv/bin/python scripts/trophy/extract_target_pose.py \
      --source <Trophy 1276x720 video> --anchors <Trophy-gray-cap-solo-v2-anchors.csv> \
      --output trophy-gray-cap-pose.json

No pixels, crops or embeddings are written. Output must not already exist.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import numpy as np

ANCHOR_SOURCE_WIDTH = 850  # v1/v2 anchors are pixels of the 850x480 source
BODY_AND_FEET = 23  # COCO body 17 + feet 6, first entries of COCO-WholeBody


def load_anchors(path: Path) -> tuple[list[float], list[float]]:
    with path.open(encoding="utf-8-sig") as handle:
        rows = [(float(r["seconds"]), float(r["x"])) for r in csv.DictReader(handle)]
    times = [t for t, _ in rows]
    if not rows or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("anchors must be non-empty and strictly increasing in time")
    if not all(math.isfinite(v) for row in rows for v in row):
        raise ValueError("anchors must be finite")
    return times, [x for _, x in rows]


def anchor_x(times: list[float], xs: list[float], t: float, scale: float) -> float:
    """Linear interpolation of the anchor centre at time t, in this source's pixels."""
    if t <= times[0]:
        return xs[0] * scale
    if t >= times[-1]:
        return xs[-1] * scale
    lo, hi = 0, len(times) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if times[mid] <= t:
            lo = mid
        else:
            hi = mid
    f = (t - times[lo]) / (times[hi] - times[lo])
    return (xs[lo] + f * (xs[hi] - xs[lo])) * scale


def load_samples(path: Path):
    """Member boxes from `--samples-json` / export_member_samples.py: [[t, [x, y, w, h] | null], ...]."""
    data = json.loads(path.read_text())
    rows = [(float(t), box) for t, box in data["samples"]]
    return [t for t, _ in rows], [box for _, box in rows]


def sample_box(times, boxes, t: float, width: int, height: int, max_gap: float = 0.25):
    """Member box at t in pixels (interpolated between mapped neighbours), or None when unmapped."""
    import bisect
    k = bisect.bisect_left(times, t)
    lo, hi = k - 1, k if k < len(times) else None
    near = [(abs(times[j] - t), j) for j in (lo, hi) if j is not None and 0 <= j < len(times) and boxes[j] is not None]
    near = [(d, j) for d, j in near if d <= max_gap]
    if not near:
        return None
    if len(near) == 2 and times[hi] > times[lo]:
        f = (t - times[lo]) / (times[hi] - times[lo])
        box = [a + f * (b - a) for a, b in zip(boxes[lo], boxes[hi])]
    else:
        box = boxes[min(near)[1]]
    x, y, w, h = box
    return [x * width, y * height, (x + w) * width, (y + h) * height]


def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def pick(boxes, ax: float, width: float, previous=None) -> int | None:
    """Index of the person box at anchor x; prefers boxes containing ax, then overlap with previous pick."""
    best, best_score = None, math.inf
    for index, box in enumerate(boxes):
        centre = (box[0] + box[2]) / 2
        score = abs(centre - ax) / width
        if not box[0] <= ax <= box[2]:
            score += 0.5
        if previous is not None:
            score -= 0.3 * iou(box, previous)
        if score < best_score:
            best, best_score = index, score
    return best


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _models():
    import mmpose
    from stage_lab_analysis.detection import RTMDetPersonDetector
    from stage_lab_analysis.pose import RTMPoseEstimator
    from stage_lab_analysis.runtime_probe import load_model_manifest, resolve_model_checkpoint, resolve_model_config
    from stage_lab_analysis.fancam_demo.benchmark_cli import _default_model_root

    root = _default_model_root()
    manifest = load_model_manifest(Path(__file__).resolve().parents[2] / "backend/workers/analysis/model-manifest.json")
    det = next(m for m in manifest["models"] if m["role"] == "detector")
    pose = next(m for m in manifest["models"] if m["role"] == "pose")
    detector = RTMDetPersonDetector(
        config=str(root / det["configLocalPath"]),
        checkpoint=str(resolve_model_checkpoint(det, model_root=root)),
        device="cpu", threshold=0.35)
    estimator = RTMPoseEstimator(
        config=str(resolve_model_config(pose, model_root=root, package_root=Path(mmpose.__file__).resolve().parent)),
        checkpoint=str(resolve_model_checkpoint(pose, model_root=root)),
        expected_sha256=pose["sha256"], device="cpu")
    return detector, estimator


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--anchors", type=Path, help="manual anchor CSV (seconds,x in 850px source)")
    source_group.add_argument("--samples", type=Path, help="tracked member boxes JSON (normalized)")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--stride", type=int, default=2, help="analyse every Nth frame (default 2 = 12 fps)")
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f"output already exists: {args.output}")

    import cv2

    if args.anchors:
        times, xs = load_anchors(args.anchors)
    else:
        sample_times, sample_boxes = load_samples(args.samples)
    capture = cv2.VideoCapture(str(args.source))
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = capture.get(cv2.CAP_PROP_FPS)
    total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    scale = width / ANCHOR_SOURCE_WIDTH
    detector, estimator = _models()

    frames, previous, started, index = [], None, time.monotonic(), -1
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        index += 1
        if index % args.stride:
            continue
        t = index / fps
        guide = None
        if args.anchors:
            ax = anchor_x(times, xs, t, scale)
        else:
            guide = sample_box(sample_times, sample_boxes, t, width, height)
            ax = None if guide is None else (guide[0] + guide[2]) / 2
        boxes = []
        for d in detector.detect(frame):
            b = d.box
            boxes.append([round(b.x * width, 1), round(b.y * height, 1),
                          round((b.x + b.width) * width, 1), round((b.y + b.height) * height, 1),
                          round(d.confidence, 3)])
        if ax is None:
            chosen = None
        elif guide is not None:
            # tracked box given: take the detection that overlaps it most
            overlaps = [iou(b[:4], guide) for b in boxes]
            chosen = int(np.argmax(overlaps)) if overlaps and max(overlaps) >= 0.3 else None
        else:
            chosen = pick([b[:4] for b in boxes], ax, width, previous)
        keypoints = None
        if chosen is not None:
            x0, y0, x1, y1 = boxes[chosen][:4]
            pose = estimator.estimate(frame, (x0 / width, y0 / height, (x1 - x0) / width, (y1 - y0) / height), t)
            keypoints = [[round(k.x * width, 1), round(k.y * height, 1), round(k.confidence, 3)]
                         for k in pose.keypoints[:BODY_AND_FEET]]
            previous = boxes[chosen][:4]
        frames.append({"i": index, "t": round(t, 4), "ax": None if ax is None else round(ax, 1), "boxes": boxes,
                       "pick": chosen, "pose": keypoints})
        if len(frames) % 100 == 0:
            elapsed = time.monotonic() - started
            done = index / max(1, total)
            print(f"{index}/{total} frames, {elapsed:.0f}s elapsed, ~{elapsed / max(done, 1e-6) - elapsed:.0f}s left",
                  file=sys.stderr, flush=True)

    report = {
        "schemaVersion": 1,
        "source": {"width": width, "height": height, "fps": fps, "frames": index + 1, "sha256": _sha256(args.source)},
        "anchors": ({"sha256": _sha256(args.anchors), "count": len(times), "scale": scale} if args.anchors
                    else {"samplesSha256": _sha256(args.samples), "count": len(sample_times)}),
        "stride": args.stride,
        "keypointNames": "COCO-WholeBody first 23 (body 17 + feet 6)",
        "models": "RTMDet-m person + RTMPose-m COCO-WholeBody, CPU, hash-gated manifest",
        "elapsedSeconds": round(time.monotonic() - started, 1),
        "frames": frames,
    }
    temporary = args.output.with_suffix(".partial")
    temporary.write_text(json.dumps(report, separators=(",", ":")))
    os.replace(temporary, args.output)
    print(f"done: {len(frames)} sampled frames -> {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
