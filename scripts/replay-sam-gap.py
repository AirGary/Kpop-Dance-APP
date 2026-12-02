"""Bidirectional SAM experiment using native anchors around the B gap."""
import argparse
import json
import resource
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from sam2.build_sam import build_sam2_video_predictor

parser = argparse.ArgumentParser()
parser.add_argument("run", type=Path)
parser.add_argument("video", type=Path)
parser.add_argument("weights", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
args.output.mkdir(exist_ok=False)
frames = args.output / "frames"
frames.mkdir()
rows = json.loads((args.run / "observations.json").read_text())
paths = json.loads((args.run / "paths.json").read_text())
left, right = 287, 348
cap = cv2.VideoCapture(str(args.video))
for i in range(left, right + 1):
    cap.set(cv2.CAP_PROP_POS_MSEC, rows[i]["time"] * 1000)
    ok, frame = cap.read()
    if not ok:
        raise RuntimeError(f"Cannot decode sample {i}")
    frame = cv2.resize(frame, (1280, 720))
    if not cv2.imwrite(str(frames / f"{i-left:05d}.jpg"), frame):
        raise RuntimeError("Cannot save frame")
cap.release()
started = time.perf_counter()
device = "mps" if torch.backends.mps.is_available() else "cpu"
predictor = build_sam2_video_predictor(
    "configs/sam2.1/sam2.1_hiera_t.yaml", str(args.weights), device=device)
with torch.inference_mode():
    state = predictor.init_state(str(frames), offload_video_to_cpu=True)
    for direction, anchor in (("forward", left), ("reverse", right)):
        predictor.reset_state(state)
        j = paths[anchor]["members"]["baseline"]["1"]
        x, y, w, h = rows[anchor]["candidates"][j]["box"]
        box = np.array([x * 1280, y * 720, (x+w)*1280, (y+h)*720])
        predictor.add_new_points_or_box(state, anchor-left, 1, box=box)
        target = args.output / direction
        target.mkdir()
        for i, ids, logits in predictor.propagate_in_video(
                state, start_frame_idx=anchor-left, reverse=direction == "reverse"):
            mask = (logits[0, 0] > 0).cpu().numpy().astype(np.uint8)
            cv2.imwrite(str(target / f"{i+left:05d}.png"), mask * 255)
        print(direction, "complete", flush=True)
with (args.output / "receipt.json").open("x") as handle:
    json.dump({"device": device, "left": left, "right": right,
               "elapsedSeconds": time.perf_counter()-started,
               "peakRssBytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
              handle, indent=2)
