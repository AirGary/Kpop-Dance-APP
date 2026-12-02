"""Read-only independent checks of frozen experimental evidence; no visual acceptance."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

import cv2


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


parser = argparse.ArgumentParser()
parser.add_argument('experiment', type=Path)
args = parser.parse_args()
p = args.experiment
run = p / 'new-baseline-20261104-run1'
read = lambda path: json.loads(path.read_text())
receipt = read(run / 'B-offline-quality-r10.render.json')
hashes = {name: digest(Path(name)) for name in receipt['files']}
assert hashes == receipt['files'], 'r10 frozen input/code hash drift'
paths = read(run / 'paths.json')
rows = read(run / 'observations.json')
maps = [dict(row['members']['baseline']) for row in paths]
anchors = [dict(row['baseline']) for row in read(run / 'anchors.json')]
step2 = read(run / 'early-reentry-continuity-full.json')
quality = read(run / 'quality-offline-gap-fill.json')
for target, changes in ((maps, step2['comparison']['allMemberChanges']),
                        (anchors, step2['anchorChanges']),
                        (maps, quality['comparison']['allMemberChanges'])):
    for change in changes:
        i = change['frame']
        assert target[i] == change['before']
        assert all(change['after'].get(m) == c for m, c in target[i].items())
        target[i] = change['after']
inferred = [i for i, (m, a) in enumerate(zip(maps, anchors)) if '1' in m and '1' not in a]
assert len(inferred) == receipt['inferredB'] == 283
assert sum('1' in m for m in maps) == receipt['B'] == 942
full = read(p / 'cbiou-replay-full.json')['rows']
evidence = collections.defaultdict(list)
assert len(full) == len(anchors) == 1787
for i, (row, anchor) in enumerate(zip(full, anchors)):
    lookup = dict(zip(row['candidate'], row['track_id']))
    for member, candidate in anchor.items():
        if candidate in lookup:
            evidence[str(lookup[candidate])].append(dict(frame=i, time=row['time'], member=member, candidate=candidate))
conflicts = {track: dict(counts=dict(collections.Counter(v['member'] for v in values)), observations=values)
             for track, values in evidence.items() if len({v['member'] for v in values}) > 1}
audit = read(p / 'cbiou-full-identity-audit.json')
assert conflicts == audit['conflicts'] and len(conflicts) == 12 and len(evidence) == 29
tracks = read(p / 'cbiou-replay-36s.json')['rows']
lookup = lambda i: dict(zip(tracks[i]['candidate'], tracks[i]['track_id']))
identity = lookup(287)[maps[287]['1']]
assert lookup(348)[maps[348]['1']] == identity
comparison = read(p / 'four-way-gap.json')
mask_hash = hashlib.sha256()
for saved in comparison['rows']:
    i = saved['frame']
    masks = []
    for direction in ('forward', 'reverse'):
        path = p / 'sam-gap-run1' / direction / f'{i:05d}.png'
        mask_hash.update(str(path.relative_to(p)).encode() + bytes.fromhex(digest(path)))
        mask = cv2.imread(str(path), 0)
        assert mask is not None and mask.shape == (720, 1280)
        masks.append(mask > 0)
    a, b = masks
    agreement = (a & b).sum() / max(1, (a | b).sum())
    eligible = []
    for j, detection in enumerate(rows[i]['candidates']):
        if j in maps[i].values() or detection['confidence'] < .35:
            continue
        x, y, w, h = detection['box']
        coverage = min(m[int(y*720):int((y+h)*720), int(x*1280):int((x+w)*1280)].sum() / max(1, m.sum()) for m in masks)
        if agreement >= .8 and coverage >= .8:
            eligible.append(j)
    cb = [j for j, track in lookup(i).items() if track == identity and j not in maps[i].values()]
    cb = cb[0] if len(cb) == 1 else None
    assert saved == dict(frame=i, baseline=maps[i].get('1'), cbiou=cb,
                         sam=eligible[0] if len(eligible) == 1 else None,
                         combined=cb if cb in eligible else None, samCandidates=eligible,
                         reviewedReference=paths[i]['members']['step3'].get('1'))
assert [r['frame'] for r in comparison['rows']] == list(range(288, 348))
for name in ('baseline', 'cbiou', 'sam', 'combined'):
    actual = dict(covered=sum(r[name] is not None for r in comparison['rows']),
                  referenceMismatches=[r['frame'] for r in comparison['rows'] if r[name] is not None and r['reviewedReference'] is not None and r[name] != r['reviewedReference']],
                  unreviewed=[r['frame'] for r in comparison['rows'] if r[name] is not None and r['reviewedReference'] is None])
    assert actual == comparison['summary'][name]
for name in ('four-way-gap.json', 'cbiou-full-identity-audit.json', 'cbiou-replay-full.json',
             'cbiou-replay-36s.json', 'sam-gap-run1/receipt.json', 'B-combined-trial-r13.json', 'B-mask-framing-r14.json'):
    hashes[str(p / name)] = digest(p / name)
for path in sorted(Path('scripts').glob('*.py')):
    hashes[str(path)] = digest(path)
print(json.dumps(dict(status='PASS: frozen evidence consistency only',
                      check_groups=7, inferred_baseline=len(inferred), conflicting_tracks=len(conflicts),
                      summary=comparison['summary'], masks_sha256=mask_hash.hexdigest(), hashes=hashes), indent=2))
