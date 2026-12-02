"""Replay frozen detections without assigning semantic identities to new tracks."""
import argparse
import json
import resource
import time
from pathlib import Path

import numpy as np
import supervision as sv
from trackers import CBIoUTracker

parser = argparse.ArgumentParser()
parser.add_argument("observations", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--end", type=float, default=36)
args = parser.parse_args()
rows = json.loads(args.observations.read_text())
tracker = CBIoUTracker(frame_rate=10)
result = []
started = time.perf_counter()
for index, row in enumerate(rows):
    if row["time"] > args.end:
        break
    candidates = row["candidates"]
    boxes = np.array([c["box"] for c in candidates], dtype=float).reshape(-1, 4)
    boxes[:, 2:] += boxes[:, :2]
    detections = sv.Detections(
        xyxy=boxes,
        confidence=np.array([c["confidence"] for c in candidates]),
        class_id=np.zeros(len(candidates), dtype=int),
        data={"candidate": np.arange(len(candidates))},
    )
    tracked = tracker.update(detections, timestamp=row["time"])
    result.append({"frame": index, "time": row["time"],
                   "candidate": tracked.data["candidate"].tolist(),
                   "track_id": tracked.tracker_id.tolist()})
with args.output.open("x") as handle:
    json.dump({"elapsedSeconds": time.perf_counter() - started,
               "peakRssBytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
               "rows": result}, handle, indent=2)
print(args.output, len(result))
