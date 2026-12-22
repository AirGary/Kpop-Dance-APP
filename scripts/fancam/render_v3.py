"""Trophy gray-cap solo v3: size-stable, de-jittered 9:16 framing from per-frame pose.

Inputs: the 1276x720 Trophy source, the pose JSON from extract_target_pose.py
and (optionally) an audio file to mux. v2 (scripts/trophy/render-manual-solo-v1.py)
is left untouched; this is a separate renderer.

Pipeline
1. Track: re-validate the per-frame pick. A pick whose size disagrees with the
   local median by more than SIZE_JUMP, or whose centre leaves the anchor
   corridor, is re-picked among all boxes (size + position), or dropped.
2. Size (A1): body scale S from torso length (shoulder-mid to hip-mid) x TORSO_TO_BODY
   when the four torso points are confident; else picked box height. Torso length
   barely changes when the dancer crouches or lifts arms/legs, so S tracks distance
   to camera rather than the move being danced.
3. Framing (A2): crop height = S / TARGET_FILL, heavily smoothed; centre follows the
   torso with light smoothing. Crop is then grown where needed so every confident
   body/foot keypoint stays inside with MARGIN, and clamped to the source.
4. Render: crop + resize each source frame to OUT_W x OUT_H, encode H.264, mux audio.

Usage:
  python render_v3.py --source SRC.mp4 --pose pose.json --anchors v2-anchors.csv \
      --output v3.mp4 [--audio trophy-audio.m4a] [--report v3-report.json] [--start S --end E]
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import subprocess

import numpy as np

OUT_W, OUT_H = 720, 1280
ASPECT = OUT_W / OUT_H
TORSO_TO_BODY = 3.22      # median picked-box height / torso length on this video
TARGET_FILL = 0.66        # body height (box-equivalent) as a fraction of crop height
MIN_CROP_H = 0.5           # x source height: caps upscaling (360px on a 720p source)
MAX_CROP_H = 1.0          # x source height while following: 1.0 = never pad with a blurred fill (v3.2-v3.7: 1.3, --allow-pad)
SIZE_SMOOTH_S = 1.0       # gaussian sigma (seconds) for the scale path
SEGMENT_TO_BODY = {"torso": 3.21, "thigh": 4.59, "shin": 4.79}  # median box height / segment, this video
CENTER_SMOOTH_S = 0.18    # gaussian sigma (seconds) for the centre path
SIZE_JUMP = 1.45          # pick rejected if its size differs from local median by more
CORRIDOR = 1.2            # candidate centre must be within this many box widths of the anchor
OCCLUDED_DIST = 0.27      # appearance distance above which the target counts as hidden (clean p90 0.23)
KP_CONF = 0.35            # keypoint confidence considered "visible"
FALLBACK_GAP_S = 0.5      # target unknown for longer than this -> ease out to the full view
FALLBACK_EASE_S = 0.35    # gaussian sigma (seconds) of the zoom-out / zoom-in transition
BRIDGE = True             # re-attach the target inside tracker gaps (bridge_gaps)
BRIDGE_SINGLE_S = 0.0     # one-sided (unconfirmed) following is trusted only this far into a gap
BRIDGE_IOU = 0.3          # frame-to-frame box overlap needed to keep following a person
REACQUIRE = False         # re-identify the target inside unbridged gaps with a ReID model (--reacquire)
REACQUIRE_W = 0.5         # weight of the ReID distance vs. the clothing-colour distance
REACQUIRE_NEG_PCTL = 1    # "nearest" other person: this percentile of the distances to other people
REACQUIRE_NEG_GAP = 0.06  # accept distance up to that nearest other person minus this gap
REACQUIRE_MARGIN = 0.1    # best candidate must beat the second-best by this much
REACQUIRE_MIN_RUN = 8     # and stay best for this many consecutive, overlapping samples
REACQUIRE_MAX_DIST = 0.30 # absolute ceiling on that distance (practice video: own p90 0.20-0.26, other members p1 0.32-0.40)
NEG_CONTAIN = 0.3         # a box sharing this much of its own or the pick's area may be the target itself
CLAIM_IOU = 0.6           # a box this close to another member's frozen pick counts as that member's
MARGIN = 0.06             # fraction of crop height kept free around visible keypoints
MIXED_W = 1.35            # a box this much wider than the target's usual width holds more than one person
TORSO_IDX = (5, 6, 11, 12)
VISIBLE_IDX = tuple(range(23))


def _gauss(values: np.ndarray, sigma_samples: float) -> np.ndarray:
    if sigma_samples <= 0:
        return values.copy()
    radius = int(math.ceil(3 * sigma_samples))
    kernel = np.exp(-0.5 * (np.arange(-radius, radius + 1) / sigma_samples) ** 2)
    kernel /= kernel.sum()
    padded = np.pad(values, radius, mode="edge")
    return np.convolve(padded, kernel, mode="valid")


def _rolling(values: np.ndarray, half: int, fn) -> np.ndarray:
    out = np.empty_like(values)
    for i in range(len(values)):
        window = values[max(0, i - half): i + half + 1]
        window = window[np.isfinite(window)]
        out[i] = fn(window) if len(window) else np.nan
    return out


def _fill(times: np.ndarray, values: np.ndarray) -> np.ndarray:
    ok = np.isfinite(values)
    if not ok.any():
        raise ValueError("no valid samples")
    return np.interp(times, times[ok], values[ok])


def _torso(pose):
    if pose is None:
        return None
    p = np.asarray(pose, dtype=float)
    if min(p[i, 2] for i in TORSO_IDX) < KP_CONF:
        return None
    shoulder = (p[5, :2] + p[6, :2]) / 2
    hip = (p[11, :2] + p[12, :2]) / 2
    return float(np.linalg.norm(shoulder - hip)), (shoulder + hip) / 2


def appearance_features(source: Path, frames: list[dict]) -> dict[int, list[np.ndarray]]:
    """HSV histograms (upper body + legs) of every detected box in every sampled frame."""
    import cv2
    wanted = {f["i"]: f for f in frames}
    capture = cv2.VideoCapture(str(source))
    features, index = {}, -1
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        index += 1
        if index not in wanted:
            continue
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        boxes = []
        for b in wanted[index]["boxes"]:
            x0, y0, x1, y1 = b[:4]
            w, h = x1 - x0, y1 - y0
            rx0, rx1 = int(x0 + .25 * w), int(x1 - .25 * w)
            parts = []
            for a, z in ((.18, .5), (.55, .9)):
                ry0, ry1 = int(y0 + a * h), int(y0 + z * h)
                roi = hsv[max(0, ry0):max(ry0 + 1, ry1), max(0, rx0):max(rx0 + 1, rx1)]
                hist = cv2.calcHist([roi], [0, 1, 2], None, [6, 3, 4], [0, 180, 0, 256, 0, 256]).flatten()
                parts.append(hist / max(hist.sum(), 1))
            boxes.append(np.concatenate(parts))
        features[index] = boxes
    return features


def reid_features(source: Path, frames: list[dict], model_xml: Path) -> dict[int, list]:
    """L2-normalised OpenVINO person-reidentification embedding of every detected box."""
    import cv2
    from openvino import Core
    core = Core()
    compiled = core.compile_model(core.read_model(str(model_xml)), "CPU")
    out_key = compiled.outputs[0]
    wanted = {f["i"]: f for f in frames}
    capture = cv2.VideoCapture(str(source))
    features, index = {}, -1
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        index += 1
        if index not in wanted:
            continue
        h, w = frame.shape[:2]
        vectors = []
        for b in wanted[index]["boxes"]:
            x0, y0, x1, y1 = (int(round(v)) for v in b[:4])
            crop = frame[max(0, y0):min(h, y1), max(0, x0):min(w, x1)]
            if crop.shape[0] < 32 or crop.shape[1] < 16:
                vectors.append(None)
                continue
            v = compiled([cv2.resize(crop, (128, 256)).transpose(2, 0, 1)[None].astype(np.float32)])[out_key].reshape(-1)
            vectors.append(v / np.linalg.norm(v))
        features[index] = vectors
    return features


def claimed_boxes(frames: list[dict], others: list[list[dict]]) -> dict[int, set[int]]:
    """Boxes other members hold at each sample: their frozen tracker pick and near-duplicates of it.

    Only frozen (anchor-confirmed) picks count; the other members' own gap fills are not
    known here. Box lists must be identical (same detection pass) for indices to compare.
    """
    claimed: dict[int, set[int]] = {}
    for other in others:
        if len(other) != len(frames):
            raise ValueError("other member's pose file has a different sampling")
        for i, (f, o) in enumerate(zip(frames, other)):
            if f["i"] != o["i"] or f["boxes"] != o["boxes"]:
                raise ValueError(f"other member's detection boxes differ at frame {f['i']}")
            if o["ax"] is None or o["pick"] is None:
                continue
            held = o["boxes"][o["pick"]][:4]
            claimed.setdefault(i, set()).update(
                k for k, b in enumerate(f["boxes"]) if k == o["pick"] or _iou(b[:4], held) >= CLAIM_IOU)
    return claimed


def reacquire_gaps(frames: list[dict], features, model, reid, skip: dict, claimed=None, info=None) -> dict[int, int]:
    """Re-identify the target inside tracker gaps that bridging could not fill.

    Distance = REACQUIRE_W * ReID cosine distance + (1 - REACQUIRE_W) * clothing distance,
    both against the target's own clean picks. A box is accepted only when it is close
    (below the nearest other person by REACQUIRE_NEG_GAP, and never above
    REACQUIRE_MAX_DIST), clearly better than every other box (REACQUIRE_MARGIN), not held
    by another member (claimed: then the sample is rejected, not given to the runner-up),
    and keeps being the best, frame-to-frame overlapping box for REACQUIRE_MIN_RUN
    samples. Returns {sample index: box index}; `info` (a dict) receives the limit used.

    "Nearest other person" = REACQUIRE_NEG_PCTL percentile of the distances to the boxes
    beside the tracker's own picks that do not overlap them (NEG_CONTAIN), i.e. measured on
    this video. A target whose own spread is tight (distinctive clothing) is no longer cut
    at its own p90; people who look alike shrink the limit.
    """
    claimed = claimed or {}
    clean = []
    for f in frames:
        k = f["pick"]
        if k is None or f["pose"] is None or f["ax"] is None:
            continue
        b = f["boxes"][k]
        if not b[0] <= f["ax"] <= b[2] or any(_iou(b, o) > 0.05 for j, o in enumerate(f["boxes"]) if j != k):
            continue
        if reid[f["i"]][k] is not None:
            clean.append(reid[f["i"]][k])
    target = np.mean(clean, axis=0)
    target /= np.linalg.norm(target)

    def dist(i, k):
        v = reid[frames[i]["i"]][k]
        r = 1 - float(v @ target) if v is not None else 1.0
        return REACQUIRE_W * r + (1 - REACQUIRE_W) * _bhattacharyya(features[frames[i]["i"]][k], model)

    negatives = []
    for i, f in enumerate(frames):
        if f["pick"] is None or f["ax"] is None:
            continue
        b = f["boxes"][f["pick"]][:4]
        for k, o in enumerate(f["boxes"]):
            if k != f["pick"] and _inter(b, o[:4]) < NEG_CONTAIN * min(_area(b), _area(o[:4])):
                negatives.append(dist(i, k))
    neg_low = float(np.percentile(negatives, REACQUIRE_NEG_PCTL)) if negatives else 0.0
    limit = min(neg_low - REACQUIRE_NEG_GAP, REACQUIRE_MAX_DIST)
    if info is not None:
        info.update(limit=limit, negLow=neg_low, negatives=len(negatives))
    confident = {}
    for i, f in enumerate(frames):
        d = sorted((dist(i, k), k) for k in range(len(f["boxes"])))
        if d and d[0][1] in claimed.get(i, ()):
            continue
        if d and d[0][0] <= limit and (len(d) < 2 or d[1][0] - d[0][0] >= REACQUIRE_MARGIN):
            confident[i] = d[0][1]
    found, n, i = {}, len(frames), 0
    while i < n:
        if i not in confident:
            i += 1
            continue
        run, j = [i], i + 1
        while j in confident and _iou(frames[j - 1]["boxes"][confident[j - 1]][:4],
                                      frames[j]["boxes"][confident[j]][:4]) >= BRIDGE_IOU:
            run.append(j)
            j += 1
        if len(run) >= REACQUIRE_MIN_RUN:
            found.update({r: confident[r] for r in run if frames[r]["ax"] is None and r not in skip})
        i = j
    return found


def _area(b) -> float:
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _inter(a, b) -> float:
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def _iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def _bhattacharyya(v: np.ndarray, model: np.ndarray) -> float:
    half = len(model) // 2
    return float(np.mean([1 - np.sum(np.sqrt(v[s] * model[s])) for s in (slice(0, half), slice(half, None))]))


def target_model(frames: list[dict], features) -> np.ndarray:
    """Median appearance of clean picks: pose present, anchor inside the box, no overlapping person."""
    clean = []
    for f in frames:
        k = f["pick"]
        if k is None or f["pose"] is None:
            continue
        b = f["boxes"][k]
        if f["ax"] is None or not b[0] <= f["ax"] <= b[2]:
            continue
        if any(_iou(b, o) > 0.05 for j, o in enumerate(f["boxes"]) if j != k):
            continue
        clean.append(features[f["i"]][k])
    if len(clean) < 20:
        raise ValueError("too few clean frames to build the target appearance model")
    model = np.median(clean, axis=0)
    half = len(model) // 2
    model[:half] /= max(model[:half].sum(), 1e-9)
    model[half:] /= max(model[half:].sum(), 1e-9)
    return model


def _body_height(pose):
    """Standing body height from torso, thigh and shin lengths (median of the available).

    Each segment shortens when it bends towards the camera, so the median of three
    independent estimates is far steadier than any one of them or the box height.
    """
    if pose is None:
        return None
    p = np.asarray(pose, dtype=float)
    ok = lambda *ids: min(p[i, 2] for i in ids) >= KP_CONF
    seg = lambda a, b: float(np.linalg.norm(p[a, :2] - p[b, :2]))
    estimates = []
    if ok(5, 6, 11, 12):
        torso = np.linalg.norm((p[5, :2] + p[6, :2]) / 2 - (p[11, :2] + p[12, :2]) / 2)
        estimates.append(torso * SEGMENT_TO_BODY["torso"])
    thighs = [seg(h, k) for h, k in ((11, 13), (12, 14)) if ok(h, k)]
    if thighs:
        estimates.append(max(thighs) * SEGMENT_TO_BODY["thigh"])
    shins = [seg(k, a) for k, a in ((13, 15), (14, 16)) if ok(k, a)]
    if shins:
        estimates.append(max(shins) * SEGMENT_TO_BODY["shin"])
    return float(np.median(estimates)) if len(estimates) >= 2 else None


def bridge_gaps(frames: list[dict], features=None, model=None, claimed=None, info=None) -> dict[int, int]:
    """Re-attach the target inside stretches where the tracker gave no identity (B line).

    For each gap, follow the person frame to frame (box overlap) forwards from the last
    confirmed box and backwards from the next confirmed box. A gap frame is filled only
    when both directions land on the same detection, or when a single direction reaches it
    and the clothing matches the target model. Everything else stays unknown (full view).
    A box another member's frozen tracker pick holds (claimed) is never filled in.
    Returns {sample index: box index}; `info` (a dict) receives the claimed rejections.
    """
    claimed = claimed or {}
    rejected = 0
    n = len(frames)
    known = [f["ax"] is not None and f["pick"] is not None for f in frames]

    def chain(start_box, indices):
        out, box = {}, start_box
        for i in indices:
            boxes = frames[i]["boxes"]
            scored = sorted(((_iou(b[:4], box), k) for k, b in enumerate(boxes)), reverse=True)
            if not scored or scored[0][0] < BRIDGE_IOU:
                break
            # ambiguous if a second person overlaps the previous box almost as much
            if len(scored) > 1 and scored[1][0] > scored[0][0] - 0.1:
                break
            k = scored[0][1]
            out[i] = k
            box = boxes[k][:4]
        return out

    def matches(i, k):
        return model is None or _bhattacharyya(features[frames[i]["i"]][k], model) <= OCCLUDED_DIST

    filled = {}
    i = 0
    while i < n:
        if known[i]:
            i += 1
            continue
        start = i
        while i < n and not known[i]:
            i += 1
        end = i  # gap is [start, end)
        fwd = chain(frames[start - 1]["boxes"][frames[start - 1]["pick"]][:4], range(start, end)) if start > 0 else {}
        bwd = chain(frames[end]["boxes"][frames[end]["pick"]][:4], range(end - 1, start - 1, -1)) if end < n else {}
        for j in range(start, end):
            a, b = fwd.get(j), bwd.get(j)
            held = claimed.get(j, ())
            if (a is not None and a in held) or (b is not None and b in held):
                rejected += 1
                continue
            if a is not None and a == b and matches(j, a):
                filled[j] = a
            elif a is not None and b is None and matches(j, a) and frames[j]["t"] - frames[start]["t"] <= BRIDGE_SINGLE_S:
                filled[j] = a
            elif b is not None and a is None and matches(j, b) and frames[end - 1]["t"] - frames[j]["t"] <= BRIDGE_SINGLE_S:
                filled[j] = b
    if info is not None:
        info["bridgeClaimedRejected"] = rejected
    return filled


def track(frames: list[dict], features=None, reid=None, claimed=None) -> dict[str, np.ndarray]:
    """Per sampled frame: body scale S, torso centre (x, y), keypoints; NaN when unknown.

    The pick stays the anchor-based one (clothing colour alone cannot tell the several
    black-clad dancers apart). With appearance features, a pick whose clothing does not
    match the target (someone standing in front of it) marks the frame occluded: size
    is held from neighbours and the centre follows the manual anchor, so the camera does
    not zoom onto the person in front.
    """
    n = len(frames)
    t = np.array([f["t"] for f in frames])
    box_h = np.full(n, np.nan)
    for i, f in enumerate(frames):
        if f["pick"] is not None:
            b = f["boxes"][f["pick"]]
            box_h[i] = b[3] - b[1]
    sample_rate = 1 / np.median(np.diff(t))
    local = _rolling(box_h, int(sample_rate * 1.5), np.median)
    # the target's usual box width, from picks no one else overlaps (a merged box is wider)
    solo_w = np.full(n, np.nan)
    for i, f in enumerate(frames):
        if f["pick"] is not None and f["ax"] is not None:
            b = f["boxes"][f["pick"]]
            if not any(_iou(b, o) > 0.05 for j, o in enumerate(f["boxes"]) if j != f["pick"]):
                solo_w[i] = b[2] - b[0]
    usual_w = _rolling(solo_w, int(sample_rate * 3), np.median)
    if np.isfinite(solo_w).any():
        usual_w = np.where(np.isfinite(usual_w), usual_w, np.nanmedian(solo_w))
    mixed_bounds: dict[int, tuple[float, float]] = {}
    model = target_model(frames, features) if features is not None else None
    limit_info = {}
    bridged = bridge_gaps(frames, features, model, claimed, limit_info) if BRIDGE else {}
    reacquired = (reacquire_gaps(frames, features, model, reid, bridged, claimed, limit_info)
                  if REACQUIRE and reid is not None else {})
    bridged = {**bridged, **reacquired}

    scale = np.full(n, np.nan)
    cx = np.full(n, np.nan)
    cy = np.full(n, np.nan)
    occluded = np.zeros(n, dtype=bool)
    lost = np.zeros(n, dtype=bool)
    keypoints = [None] * n
    repicked = dropped = gap_rejected = 0
    for i, f in enumerate(frames):
        boxes = [b[:4] for b in f["boxes"]]
        ref = local[i]
        gap = f["ax"] is None and i in bridged
        if gap:
            b = boxes[bridged[i]]
            f = dict(f, ax=(b[0] + b[2]) / 2, pick=bridged[i], pose=None)
        elif f["ax"] is None:
            # no identity for the target here (tracker gave no box): unknown, not just hidden
            lost[i] = True
            continue

        def bad(k):
            b = boxes[k]
            h = b[3] - b[1]
            far = abs((b[0] + b[2]) / 2 - f["ax"]) > max(CORRIDOR * (b[2] - b[0]), 60)
            return far or (np.isfinite(ref) and max(h / ref, ref / h) > SIZE_JUMP)

        def hidden(k):
            return model is not None and _bhattacharyya(features[f["i"]][k], model) > OCCLUDED_DIST

        # keep the anchor-based pick; only replace it when its size/position is implausible,
        # and never by a box whose clothing does not match the target
        chosen = f["pick"]
        if gap and bad(chosen):
            # a gap fill is an identity claim about this one box: never swap it for a
            # neighbour (that swap is not re-identified); treat the sample as unknown
            lost[i] = True
            gap_rejected += 1
            continue
        if chosen is not None and bad(chosen):
            alternatives = [k for k in range(len(boxes)) if k != chosen and not bad(k) and not hidden(k)]
            chosen = min(alternatives, key=lambda k: abs((boxes[k][0] + boxes[k][2]) / 2 - f["ax"])) if alternatives else None
        if chosen is None or hidden(chosen):
            # target hidden behind someone (or lost): hold size, follow the manual anchor
            occluded[i] = True
            cx[i] = f["ax"]
            continue
        if chosen is None:
            dropped += 1
            continue
        pose = f["pose"] if chosen == f["pick"] else None
        repicked += chosen != f["pick"]
        b = boxes[chosen]
        torso = _torso(pose)
        box_scale = b[3] - b[1]
        body = _body_height(pose)
        if torso is not None and body is not None and 0.6 <= box_scale / body <= 1.6:
            scale[i] = body
            cx[i], cy[i] = torso[1]
        else:
            scale[i] = box_scale
            cx[i] = (b[0] + b[2]) / 2
            cy[i] = b[1] + 0.40 * box_scale  # torso centre sits ~40% down a standing box
            uw = usual_w[i]
            if pose is None and np.isfinite(uw) and b[2] - b[0] > MIXED_W * uw:
                # one box around the target and a neighbour: its centre is between the two.
                # Centre on the target's path instead, kept inside the box (resolved below).
                mixed_bounds[i] = (b[0] + uw / 2, b[2] - uw / 2)
                cx[i] = np.nan
        if pose is not None:
            keypoints[i] = np.asarray(pose, dtype=float)
    if mixed_bounds:
        ok = np.isfinite(cx)
        for i, (lo, hi) in mixed_bounds.items():
            path = np.interp(t[i], t[ok], cx[ok]) if ok.any() else (lo + hi) / 2
            cx[i] = float(np.clip(path, lo, hi))
    return {"t": t, "scale": scale, "cx": cx, "cy": cy, "keypoints": keypoints, "occluded": occluded, "lost": lost,
            "stats": {"samples": n, "repicked": int(repicked), "dropped": dropped,
                      "occluded": int(occluded.sum()), "lost": int(lost.sum()), "bridged": len(bridged) - len(reacquired),
                      "reacquired": len(reacquired), "gapRejected": gap_rejected,
                      "unknown": int(np.isnan(scale).sum()), "mixedCentred": len(mixed_bounds),
                      "bridgeClaimedRejected": limit_info.get("bridgeClaimedRejected", 0),
                      **({"reacquireLimit": round(limit_info["limit"], 4), "reacquireNegLow": round(limit_info["negLow"], 4)}
                         if "limit" in limit_info else {})}}


def plan(tr: dict, fps: float, frame_count: int, width: int, height: int) -> dict[str, np.ndarray]:
    """Per output frame crop (x, y, w, h) in source pixels."""
    t = tr["t"]
    sample_rate = 1 / np.median(np.diff(t))
    scale = _fill(t, tr["scale"])
    # robust: median over 1s kills single-frame spikes before smoothing
    # 75th percentile over 1s: segments only ever look shorter (foreshortening), not longer
    scale = _rolling(scale, int(sample_rate * 0.5), lambda w: np.percentile(w, 75))
    crop_h = _gauss(scale / TARGET_FILL, SIZE_SMOOTH_S * sample_rate)
    cx = _gauss(_rolling(_fill(t, tr["cx"]), 1, np.median), CENTER_SMOOTH_S * sample_rate)
    cy_torso = _gauss(_rolling(_fill(t, tr["cy"]), 1, np.median), CENTER_SMOOTH_S * sample_rate)
    # place the torso centre ~0.41 down the crop (body occupies TARGET_FILL, centred)
    cy = cy_torso + (0.5 - 0.41) * crop_h

    # grow the crop so the vertical extent of the visible keypoints (head, raised hands,
    # feet) keeps a margin, then slide the centre so that extent sits inside it. Sideways
    # arms are ignored: growing for them would change the size.
    n = len(t)
    need = np.zeros(n)
    top = np.full(n, np.nan)
    bottom = np.full(n, np.nan)
    for i, kp in enumerate(tr["keypoints"]):
        if kp is None:
            continue
        vis = kp[list(VISIBLE_IDX)]
        vis = vis[vis[:, 2] >= KP_CONF]
        if not len(vis):
            continue
        top[i], bottom[i] = vis[:, 1].min(), vis[:, 1].max()
        need[i] = (bottom[i] - top[i]) / (1 - 2 * MARGIN)
    need = _gauss(_rolling(need, int(sample_rate * 0.4), np.max), 0.25 * sample_rate)
    crop_h = np.clip(np.maximum(crop_h, need), MIN_CROP_H * height, MAX_CROP_H * height)
    # allowed centre range: cy - h/2 <= top - margin and cy + h/2 >= bottom + margin
    hi = top - MARGIN * crop_h + crop_h / 2
    lo = bottom + MARGIN * crop_h - crop_h / 2
    half = int(sample_rate * 0.4)
    lo = _rolling(lo, half, np.max)
    hi = _rolling(hi, half, np.min)
    shift = np.zeros(n)
    for i in range(n):
        if np.isfinite(lo[i]) and np.isfinite(hi[i]):
            target = cy[i] if lo[i] <= hi[i] else (lo[i] + hi[i]) / 2
            shift[i] = float(np.clip(target, min(lo[i], hi[i]), max(lo[i], hi[i]))) - cy[i]
    cy = cy + _gauss(shift, CENTER_SMOOTH_S * sample_rate)

    # long stretches without a target identity ease out to the full frame (never guess a person)
    full = np.zeros(len(t))
    lost = tr.get("lost", np.zeros(len(t), dtype=bool))
    start = None
    for i, flag in enumerate(list(lost) + [False]):
        if flag and start is None:
            start = i
        if not flag and start is not None:
            if t[i - 1] - t[start] >= FALLBACK_GAP_S:
                full[start:i] = 1.0
            start = None
    if full.any():
        full = np.clip(_gauss(full, FALLBACK_EASE_S * sample_rate) * 2, 0, 1)  # starts easing just before

    frame_t = np.arange(frame_count) / fps
    a = np.interp(frame_t, t, full)
    h_track = np.interp(frame_t, t, crop_h)
    h_full = max(height, width / ASPECT)
    h = np.exp((1 - a) * np.log(h_track) + a * np.log(h_full))
    w = h * ASPECT
    x = (1 - a) * np.interp(frame_t, t, cx) + a * (width / 2) - w / 2
    y = (1 - a) * np.interp(frame_t, t, cy) + a * (height / 2) - h / 2
    # stay inside the source where it fits; beyond it the renderer pads with a blurred fill
    x = np.where(w <= width, np.clip(x, 0, np.maximum(width - w, 0)), (width - w) / 2)
    y = np.where(h <= height, np.clip(y, 0, np.maximum(height - h, 0)), np.clip(y, height - h, 0))
    return {"x": x, "y": y, "w": w, "h": h, "t": frame_t, "full": a}


def metrics(tr: dict, crops: dict, fps: float, v2_x: np.ndarray | None, width: int, height: int) -> dict:
    t = tr["t"]
    idx = np.clip(np.rint(t * fps).astype(int), 0, len(crops["h"]) - 1)
    ok = np.isfinite(tr["scale"])
    size_v3 = tr["scale"][ok] / crops["h"][idx][ok]
    report = {"subjectFillV3": {"median": float(np.median(size_v3)),
                                "cv": float(np.std(size_v3) / np.mean(size_v3)),
                                "p5_p95": [float(np.percentile(size_v3, 5)), float(np.percentile(size_v3, 95))]}}
    size_v2 = tr["scale"][ok] / height
    report["subjectFillV2"] = {"median": float(np.median(size_v2)), "cv": float(np.std(size_v2) / np.mean(size_v2)),
                               "p5_p95": [float(np.percentile(size_v2, 5)), float(np.percentile(size_v2, 95))]}

    def cut(x, y, w, h):
        frames = 0
        for i, kp in enumerate(tr["keypoints"]):
            if kp is None:
                continue
            j = idx[i]
            vis = kp[kp[:, 2] >= KP_CONF]
            if len(vis) and ((vis[:, 0] < x[j]) | (vis[:, 0] > x[j] + w[j]) | (vis[:, 1] < y[j]) | (vis[:, 1] > y[j] + h[j])).any():
                frames += 1
        return frames
    report["framesWithVisibleKeypointOutsideCrop"] = {
        "v3": cut(crops["x"], crops["y"], crops["w"], crops["h"]),
        "sampledFramesWithPose": int(sum(k is not None for k in tr["keypoints"]))}
    if v2_x is not None:
        n = len(v2_x)
        report["framesWithVisibleKeypointOutsideCrop"]["v2"] = cut(
            v2_x, np.zeros(n), np.full(n, 405.0), np.full(n, float(height)))
    # jitter: mean |second difference| of crop centre, in output pixels per frame
    s = OUT_H / crops["h"]
    for name, arr in (("x", crops["x"] + crops["w"] / 2), ("y", crops["y"] + crops["h"] / 2)):
        report[f"jitter_{name}_outputPx"] = float(np.mean(np.abs(np.diff(arr, 2)) * s[2:]))
    report["fullViewSeconds"] = float((crops["full"] > 0.5).sum() / fps)
    following = crops["full"] < 0.5
    padded = following & ((crops["h"] > height + 0.5) | (crops["w"] > width + 0.5) | (crops["y"] < -0.5) | (crops["x"] < -0.5))
    report["paddedFollowingFrames"] = int(padded.sum())
    report["cropHeightSourcePx"] = {"min": float(crops["h"].min()), "median": float(np.median(crops["h"])),
                                    "max": float(crops["h"].max())}
    return report


def v2_path(anchors: Path, fps: float, frame_count: int, scale: float, width: int) -> np.ndarray:
    import csv
    from scipy.interpolate import PchipInterpolator
    with anchors.open(encoding="utf-8-sig") as handle:
        pts = [(float(r["seconds"]), float(r["x"])) for r in csv.DictReader(handle)]
    times, centers = np.asarray(pts).T
    frame_t = np.arange(frame_count) / fps
    path = PchipInterpolator(times, centers)(np.clip(frame_t, times[0], times[-1])) * scale
    return np.clip(path - 405 / 2, 0, width - 405)


def render(source: Path, crops: dict, output: Path, audio: Path | None, start: int, end: int, fps: float) -> None:
    import cv2
    if output.exists():
        raise FileExistsError(output)
    capture = cv2.VideoCapture(str(source))
    capture.set(cv2.CAP_PROP_POS_FRAMES, start)
    command = ["ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
               "-s", f"{OUT_W}x{OUT_H}", "-r", str(fps), "-i", "-"]
    if audio is not None:
        command += ["-ss", f"{start / fps:.6f}", "-t", f"{(end - start) / fps:.6f}", "-i", str(audio),
                    "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"]
    command += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(output)]
    encoder = subprocess.Popen(command, stdin=subprocess.PIPE)
    for i in range(start, end):
        ok, frame = capture.read()
        if not ok:
            break
        x, y, w, h = crops["x"][i], crops["y"][i], crops["w"][i], crops["h"][i]
        # sub-pixel crop via affine warp keeps slow zooms from stepping
        sx, sy = OUT_W / w, OUT_H / h
        matrix = np.array([[sx, 0, -x * sx], [0, sy, -y * sy]], dtype=np.float32)
        image = cv2.warpAffine(frame, matrix, (OUT_W, OUT_H), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE)
        if h > frame.shape[0] + 0.5 or w > frame.shape[1] + 0.5 or x < -0.5 or y < -0.5:
            inside = cv2.warpAffine(np.full(frame.shape[:2], 255, np.uint8), matrix, (OUT_W, OUT_H),
                                    flags=cv2.INTER_LINEAR, borderValue=0)
            # background: the whole frame scaled to cover 9:16, heavily blurred and dimmed
            cover = max(OUT_W / frame.shape[1], OUT_H / frame.shape[0])
            small = cv2.resize(frame, None, fx=cover / 4, fy=cover / 4, interpolation=cv2.INTER_AREA)
            small = cv2.GaussianBlur(small, (0, 0), 6)
            big = cv2.resize(small, None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR)
            oy, ox = (big.shape[0] - OUT_H) // 2, (big.shape[1] - OUT_W) // 2
            fill = big[max(oy, 0):max(oy, 0) + OUT_H, max(ox, 0):max(ox, 0) + OUT_W]
            if fill.shape[:2] != (OUT_H, OUT_W):
                fill = cv2.resize(fill, (OUT_W, OUT_H))
            fill = fill * 0.5
            alpha = (inside.astype(np.float32) / 255)[..., None]
            image = (image * alpha + fill * (1 - alpha)).astype(np.uint8)
        encoder.stdin.write(image.tobytes())
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise RuntimeError("ffmpeg failed")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--pose", required=True, type=Path)
    parser.add_argument("--anchors", type=Path, help="v2 anchors, for v2 comparison metrics")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float)
    parser.add_argument("--no-bridge", action="store_true", help="disable gap re-attachment")
    parser.add_argument("--reacquire", action="store_true",
                        help="re-identify the target in remaining gaps with the OpenVINO ReID model")
    parser.add_argument("--reid-model", type=Path,
                        default=Path(__file__).resolve().parents[2] / ".local-ai/models/person-reidentification-retail-0277.xml")
    parser.add_argument("--exclude-pose", type=Path, action="append", default=[],
                        help="another member's pose JSON (same detections); reacquire never takes the boxes "
                             "its frozen tracker picks hold. Repeat for every other member")
    parser.add_argument("--allow-pad", action="store_true",
                        help="v3.2-v3.7 behaviour: let a close dancer's crop exceed the source height (blurred fill)")
    parser.add_argument("--no-appearance", dest="appearance", action="store_false",
                        help="disable the clothing check (v3.0 behaviour)")
    args = parser.parse_args()

    data = json.loads(args.pose.read_text())
    src = data["source"]
    fps, count, width, height = src["fps"], src["frames"], src["width"], src["height"]
    global BRIDGE, REACQUIRE, MAX_CROP_H
    if args.allow_pad:
        MAX_CROP_H = 1.3
    BRIDGE = not args.no_bridge
    REACQUIRE = args.reacquire and args.appearance
    features = appearance_features(args.source, data["frames"]) if args.appearance else None
    reid = reid_features(args.source, data["frames"], args.reid_model) if REACQUIRE else None
    claimed = claimed_boxes(data["frames"], [json.loads(p.read_text())["frames"] for p in args.exclude_pose])
    tr = track(data["frames"], features, reid, claimed)
    crops = plan(tr, fps, count, width, height)
    v2 = v2_path(args.anchors, fps, count, data["anchors"]["scale"], width) if args.anchors else None
    report = {"track": tr["stats"], **metrics(tr, crops, fps, v2, width, height),
              "parameters": {k: v for k, v in globals().items() if k.isupper() and isinstance(v, (int, float))},
              "excludePoses": [str(p) for p in args.exclude_pose]}
    print(json.dumps(report, indent=1))
    if args.report:
        args.report.write_text(json.dumps(report, indent=1))
    if args.output:
        start = int(round(args.start * fps))
        end = int(round(args.end * fps)) if args.end else count
        render(args.source, crops, args.output, args.audio, start, end, fps)


if __name__ == "__main__":
    main()
