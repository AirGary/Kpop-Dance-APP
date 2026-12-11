"""Render a gap-only trial while preserving every existing r10 sample."""
import argparse
import hashlib
import json
from pathlib import Path
import resource
import runpy
import sys
import time

import cv2
import numpy as np
from stage_lab_analysis.detection import NormalizedBox
from stage_lab_analysis.fancam_demo.preview_render import render_preview
from stage_lab_analysis.fancam_demo import preview_render


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()

parser = argparse.ArgumentParser()
parser.add_argument("experiment", type=Path)
parser.add_argument("source", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--mask-framing", action="store_true")
args = parser.parse_args()
started = time.perf_counter()
run = args.experiment / "new-baseline-20261104-run1"
gate_path = Path(__file__).with_name('audit-track-identities.py')
files = [Path(__file__), gate_path, Path(preview_render.__file__), args.source,
         args.experiment / 'cbiou-replay-36s.json', args.experiment / 'cbiou-replay-full.json']
files += [run / name for name in ('observations.json', 'paths.json', 'anchors.json',
                                  'early-reentry-continuity-full.json', 'quality-offline-gap-fill.json')]
files += [args.experiment / 'sam-gap-run1' / d / f'{i:05d}.png'
          for d in ('forward', 'reverse') for i in range(288, 348)]
hashes = {str(p): digest(p) for p in files}
rows = json.loads((run / "observations.json").read_text())
maps = [r["members"]["baseline"] for r in json.loads((run / "paths.json").read_text())]
gate = runpy.run_path(str(gate_path))
anchors = gate['load_frozen_anchors'](run)
for name in ("early-reentry-continuity-full.json", "quality-offline-gap-fill.json"):
    for change in json.loads((run / name).read_text())["comparison"]["allMemberChanges"]:
        assert maps[change["frame"]] == change["before"]
        maps[change["frame"]] = change["after"]
tracks = json.loads((args.experiment / "cbiou-replay-36s.json").read_text())["rows"]
full_tracks = json.loads((args.experiment / 'cbiou-replay-full.json').read_text())['rows']
preflight = gate['preflight_gap'](anchors, tracks, full_tracks)
identity = preflight['identity']
added = []
framing = {}
rejections = {}
for i in range(288, 348):
    if preflight['decision'] != 'pending':
        rejections[i] = preflight['reason']
        continue
    row = tracks[i]
    candidates = [c for c, t in zip(row["candidate"], row["track_id"]) if t == identity]
    if len(candidates) != 1:
        continue
    candidate = candidates[0]
    decision = gate['preflight_candidate'](preflight, maps[i], anchors[i], row, candidate)
    if decision['decision'] == 'reject':
        rejections[i] = decision['reason']
        continue
    if rows[i]['candidates'][candidate]['confidence'] < .35:
        continue
    masks = [cv2.imread(str(args.experiment / "sam-gap-run1" / direction / f"{i:05d}.png"), 0)
             for direction in ("forward", "reverse")]
    if any(m is None or m.shape != (720, 1280) for m in masks):
        raise ValueError('missing or invalid fixed-gap mask')
    masks = [m > 0 for m in masks]
    a, b = masks
    if (a & b).sum() / max(1, (a | b).sum()) < .8:
        continue
    x, y, w, h = rows[i]["candidates"][candidate]["box"]
    if any(mask[int(y*720):int((y+h)*720), int(x*1280):int((x+w)*1280)].sum()
           / max(1, mask.sum()) < .8 for mask in masks):
        continue
    maps[i] = dict(maps[i], **{"1": candidate})
    added.append(i)
    if args.mask_framing:
        # Union preserves pixels visible in either direction, including limbs.
        yy, xx = np.nonzero(a | b)
        framing[i] = NormalizedBox(float(xx.min()/1280), float(yy.min()/720),
                                  float((xx.max()-xx.min()+1)/1280),
                                  float((yy.max()-yy.min()+1)/720))
samples = tuple((r["time"], NormalizedBox(*r["candidates"][m["1"]]["box"]) if "1" in m else None)
                for r, m in zip(rows, maps))
samples = tuple((t, framing.get(i, box)) for i, (t, box) in enumerate(samples))
assert len(rows) == len(maps) == len(anchors)
# Offline additions remain inferred, exactly as in the frozen r10 renderer.
inferred = set()
for row, mapping, anchor in zip(rows, maps, anchors):
    if "1" in mapping:
        if "1" not in anchor:
            inferred.add(row["time"])
        else:
            assert anchor["1"] == mapping["1"]
parameters = dict(duration=178.661807, member_code='B', fps=30, width=540, height=960,
                  inferred_times=sorted(inferred), missing_policy='hold', hold_seconds=.5)
result = render_preview(args.source, args.output, samples, **parameters)
performance = {'wallSeconds': time.perf_counter() - started,
               'processPeakRssBytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024),
               'scope': 'wall: hashing, preparation and render call; RSS: Python process lifetime high-water mark, excludes ffmpeg child'}
if hashes != {str(p): digest(p) for p in files}:
    raise RuntimeError('Render input or code changed during execution')
with args.output.with_suffix(".json").open("x") as handle:
    json.dump({"experimental": True, "maskFraming": args.mask_framing,
               "preflight": preflight, "rejections": rejections,
               "parameters": parameters, "performance": performance, "files": hashes,
               "runtime": {"python": sys.version, "opencv": cv2.__version__, "numpy": np.__version__},
               "videoSha256": digest(args.output) if args.output.is_file() else None,
               "addedSamples": added, "inferredB": len(inferred), "render": result}, handle, indent=2)
print("added", len(added), result)
