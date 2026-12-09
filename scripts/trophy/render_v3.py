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
TARGET_FILL = 0.62        # standing body height as a fraction of crop height
MIN_CROP_H = 400          # caps upscaling at 3.2x of source pixels
SIZE_SMOOTH_S = 0.9       # gaussian sigma (seconds) for the scale path
CENTER_SMOOTH_S = 0.18    # gaussian sigma (seconds) for the centre path
SIZE_JUMP = 1.45          # pick rejected if its size differs from local median by more
KP_CONF = 0.35            # keypoint confidence considered "visible"
MARGIN = 0.06             # fraction of crop height kept free around visible keypoints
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


def track(frames: list[dict]) -> dict[str, np.ndarray]:
    """Per sampled frame: body scale S, torso centre (x, y), keypoints; NaN when unknown."""
    n = len(frames)
    t = np.array([f["t"] for f in frames])
    box_h = np.full(n, np.nan)
    for i, f in enumerate(frames):
        if f["pick"] is not None:
            b = f["boxes"][f["pick"]]
            box_h[i] = b[3] - b[1]
    sample_rate = 1 / np.median(np.diff(t))
    local = _rolling(box_h, int(sample_rate * 1.5), np.median)

    scale = np.full(n, np.nan)
    cx = np.full(n, np.nan)
    cy = np.full(n, np.nan)
    keypoints = [None] * n
    repicked = dropped = 0
    for i, f in enumerate(frames):
        boxes = [b[:4] for b in f["boxes"]]
        chosen = f["pick"]
        ref = local[i]
        def bad(k):
            b = boxes[k]
            h = b[3] - b[1]
            far = abs((b[0] + b[2]) / 2 - f["ax"]) > max(1.2 * (b[2] - b[0]), 60)
            return far or (np.isfinite(ref) and max(h / ref, ref / h) > SIZE_JUMP)
        if chosen is not None and bad(chosen):
            alternatives = [k for k in range(len(boxes)) if k != chosen and not bad(k)]
            if alternatives:
                chosen = min(alternatives, key=lambda k: abs((boxes[k][0] + boxes[k][2]) / 2 - f["ax"]))
                repicked += 1
                pose = None  # pose was estimated on the rejected box
            else:
                chosen = None
                dropped += 1
                pose = None
        else:
            pose = f["pose"]
        if chosen is None:
            continue
        b = boxes[chosen]
        torso = _torso(pose)
        box_scale = b[3] - b[1]
        if torso is not None and 2.4 <= box_scale / torso[0] <= 4.4:
            scale[i] = torso[0] * TORSO_TO_BODY
            cx[i], cy[i] = torso[1]
        else:
            scale[i] = box_scale
            cx[i] = (b[0] + b[2]) / 2
            cy[i] = b[1] + 0.40 * box_scale  # torso centre sits ~40% down a standing box
        if pose is not None:
            keypoints[i] = np.asarray(pose, dtype=float)
    return {"t": t, "scale": scale, "cx": cx, "cy": cy, "keypoints": keypoints,
            "stats": {"samples": n, "repicked": repicked, "dropped": dropped,
                      "unknown": int(np.isnan(scale).sum())}}


def plan(tr: dict, fps: float, frame_count: int, width: int, height: int) -> dict[str, np.ndarray]:
    """Per output frame crop (x, y, w, h) in source pixels."""
    t = tr["t"]
    sample_rate = 1 / np.median(np.diff(t))
    scale = _fill(t, tr["scale"])
    # robust: median over 1s kills single-frame spikes before smoothing
    scale = _rolling(scale, int(sample_rate * 0.5), np.median)
    crop_h = _gauss(scale / TARGET_FILL, SIZE_SMOOTH_S * sample_rate)
    cx = _gauss(_rolling(_fill(t, tr["cx"]), 1, np.median), CENTER_SMOOTH_S * sample_rate)
    cy_torso = _gauss(_rolling(_fill(t, tr["cy"]), 1, np.median), CENTER_SMOOTH_S * sample_rate)
    # place the torso centre ~0.41 down the crop (body occupies TARGET_FILL, centred)
    cy = cy_torso + (0.5 - 0.41) * crop_h

    # grow crop so visible keypoints keep a margin
    need = np.zeros_like(crop_h)
    for i, kp in enumerate(tr["keypoints"]):
        if kp is None:
            continue
        vis = kp[list(VISIBLE_IDX)]
        vis = vis[vis[:, 2] >= KP_CONF]
        if not len(vis):
            continue
        dy = np.abs(vis[:, 1] - cy[i]).max()
        dx = np.abs(vis[:, 0] - cx[i]).max()
        need[i] = max(dy, dx / ASPECT) * 2 / (1 - 2 * MARGIN)
    need = _gauss(_rolling(need, int(sample_rate * 0.4), np.max), 0.25 * sample_rate)
    crop_h = np.clip(np.maximum(crop_h, need), MIN_CROP_H, height)

    frame_t = np.arange(frame_count) / fps
    h = np.interp(frame_t, t, crop_h)
    w = h * ASPECT
    x = np.clip(np.interp(frame_t, t, cx) - w / 2, 0, width - w)
    y = np.clip(np.interp(frame_t, t, cy) - h / 2, 0, height - h)
    return {"x": x, "y": y, "w": w, "h": h, "t": frame_t}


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
        encoder.stdin.write(cv2.warpAffine(frame, matrix, (OUT_W, OUT_H), flags=cv2.INTER_CUBIC,
                                           borderMode=cv2.BORDER_REPLICATE).tobytes())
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
    args = parser.parse_args()

    data = json.loads(args.pose.read_text())
    src = data["source"]
    fps, count, width, height = src["fps"], src["frames"], src["width"], src["height"]
    tr = track(data["frames"])
    crops = plan(tr, fps, count, width, height)
    v2 = v2_path(args.anchors, fps, count, data["anchors"]["scale"], width) if args.anchors else None
    report = {"track": tr["stats"], **metrics(tr, crops, fps, v2, width, height),
              "parameters": {k: v for k, v in globals().items() if k.isupper() and isinstance(v, (int, float))}}
    print(json.dumps(report, indent=1))
    if args.report:
        args.report.write_text(json.dumps(report, indent=1))
    if args.output:
        start = int(round(args.start * fps))
        end = int(round(args.end * fps)) if args.end else count
        render(args.source, crops, args.output, args.audio, start, end, fps)


if __name__ == "__main__":
    main()
