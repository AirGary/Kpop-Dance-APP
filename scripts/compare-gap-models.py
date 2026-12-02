"""Compare frozen proposals; this report does not imply visual acceptance."""
import argparse
import json
import runpy
from pathlib import Path
import cv2

parser = argparse.ArgumentParser()
parser.add_argument("experiment", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
p = args.experiment
run = p / "new-baseline-20261104-run1"
rows = json.loads((run / "observations.json").read_text())
paths = json.loads((run / "paths.json").read_text())
native = [r["members"]["baseline"] for r in paths]
for name in ("early-reentry-continuity-full.json", "quality-offline-gap-fill.json"):
    for change in json.loads((run / name).read_text())["comparison"]["allMemberChanges"]:
        assert native[change["frame"]] == change["before"]
        native[change["frame"]] = change["after"]
tracks = json.loads((p / "cbiou-replay-36s.json").read_text())["rows"]
full_tracks = json.loads((p / "cbiou-replay-full.json").read_text())["rows"]
gate = runpy.run_path(str(Path(__file__).with_name('audit-track-identities.py')))
anchors = gate['load_frozen_anchors'](run)
preflight = gate['preflight_gap'](anchors, tracks, full_tracks)
lookup = lambda i: dict(zip(tracks[i]["candidate"], tracks[i]["track_id"]))
identity = preflight['identity']
result = []
for i in range(288, 348):
    rejections = {}
    screened = []
    for j in range(len(rows[i]['candidates'])):
        decision = gate['preflight_candidate'](preflight, native[i], anchors[i], tracks[i], j)
        if decision['decision'] == 'reject':
            rejections[j] = decision['reason']
        else:
            screened.append(j)
    eligible = []
    if screened:
        masks = [cv2.imread(str(p / 'sam-gap-run1' / d / f'{i:05d}.png'), 0)
                 for d in ('forward', 'reverse')]
        if any(m is None or m.shape != (720, 1280) for m in masks):
            raise ValueError('missing or invalid fixed-gap mask')
        a, b = [m > 0 for m in masks]
        agreement = float((a & b).sum() / max(1, (a | b).sum()))
        for j in screened:
            detection = rows[i]['candidates'][j]
            if detection['confidence'] < .35:
                continue
            x, y, w, h = detection['box']
            coverage = min(float(m[int(y*720):int((y+h)*720), int(x*1280):int((x+w)*1280)].sum()
                                 / max(1, m.sum())) for m in (a, b))
            if agreement >= .8 and coverage >= .8:
                eligible.append(j)
    cbiou = [j for j, t in lookup(i).items() if t == identity and j in screened]
    sam = eligible[0] if len(eligible) == 1 else None
    cb = cbiou[0] if len(cbiou) == 1 else None
    result.append({"frame": i, "baseline": native[i].get("1"), "cbiou": cb,
                   "sam": sam, "combined": cb if cb in eligible else None,
                   "samCandidates": eligible,
                   "rejections": rejections,
                   "reviewedReference": paths[i]["members"]["step3"].get("1")})
summary = {}
for name in ("baseline", "cbiou", "sam", "combined"):
    summary[name] = {
        "covered": sum(r[name] is not None for r in result),
        "referenceMismatches": [r["frame"] for r in result if r[name] is not None
                                and r["reviewedReference"] is not None
                                and r[name] != r["reviewedReference"]],
        "unreviewed": [r["frame"] for r in result if r[name] is not None
                       and r["reviewedReference"] is None]}
with args.output.open("x") as handle:
    json.dump({"summary": summary, "rows": result, "preflight": preflight}, handle, indent=2)
print(json.dumps(summary, indent=2))
