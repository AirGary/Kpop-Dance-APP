"""Verify captured successful-render mappings, not projected proposals."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

parser = argparse.ArgumentParser()
parser.add_argument('output', type=Path)
args = parser.parse_args()
p = args.output
root = Path(__file__).resolve().parents[2]
def read(path):
    return json.loads(path.read_text())
def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()
def require(value, message):
    if not value:
        raise ValueError(message)

actual = read(p / 'actual-mappings.json')
receipt = read(p / 'B-fixed-gap-r16.json')
validation = read(p / 'validation.json')
prefix = read(p.parent / 'receipt.json')
for name, expected in validation['artifactHashes'].items():
    require(digest(p / name) == expected, f'artifact hash mismatch: {name}')
for name, expected in receipt['files'].items():
    require(digest(Path(name)) == expected, f'input/code hash mismatch: {name}')
    require(prefix['files'].get(name) == expected, f'not frozen r15 input/code: {name}')
script, experiment, source, video = map(Path, actual['argv'])
require(actual['argv'] == validation['renderInvocation'] and validation['renderExit'] == 0, 'invocation mismatch')
require(actual['scriptSha256'] == digest(script) == receipt['files'][str(script)], 'script linkage')
require(actual['receiptSha256'] == digest(p / 'B-fixed-gap-r16.json'), 'receipt linkage')
require(actual['sourceSha256'] == receipt['files'][str(source)], 'source linkage')
require(receipt['videoSha256'] == digest(video), 'video linkage')
require(validation['runnerSha256'] == digest(root / 'tests/multimodel_render/run_full_regression.py'), 'runner linkage')
run = experiment / 'new-baseline-20261104-run1'
rows = read(run / 'observations.json')
native = [r['members']['baseline'] for r in read(run / 'paths.json')]
for name in ('early-reentry-continuity-full.json', 'quality-offline-gap-fill.json'):
    for c in read(run / name)['comparison']['allMemberChanges']:
        require(native[c['frame']] == c['before'], 'patch precondition')
        native[c['frame']] = c['after']
api = runpy.run_path(str(root / 'scripts/audit-track-identities.py'))
anchors = api['load_frozen_anchors'](run)
require(actual['anchors'] == anchors, 'anchors changed')
require(len(actual['maps']) == len(actual['samples']) == len(rows) == len(native), 'sample lengths')
full = read(experiment / 'cbiou-replay-full.json')['rows']
short = read(experiment / 'cbiou-replay-36s.json')['rows']
gate = api['preflight_gap'](anchors, short, full)
require(gate == receipt['preflight'], 'preflight differs')
added = []
counts = {str(i): 0 for i in range(5)}
inferred = []
baseline_inferred = []
for i, (before, after, row, anchor, sample) in enumerate(zip(native, actual['maps'], rows, anchors, actual['samples'])):
    require(all(after.get(k) == v for k, v in before.items()), f'original lost/changed at {i}')
    require(len(set(after.values())) == len(after), f'ownership contention at {i}')
    require(all(after.get(k) == v for k, v in anchor.items()), f'anchor assignment changed at {i}')
    for member, candidate in after.items():
        require(member in counts and isinstance(candidate, int) and 0 <= candidate < len(row['candidates']), f'invalid mapping {i}')
        counts[member] += 1
    if before != after:
        require(288 <= i < 348 and '1' not in before and after == dict(before, **{'1': after['1']}), f'unapproved addition {i}')
        require(api['preflight_candidate'](gate, before, anchor, full[i], after['1'])['decision'] == 'pending', f'unsafe addition {i}')
        added.append(i)
    expected_box = row['candidates'][after['1']]['box'] if '1' in after else None
    require(sample == {'time': row['time'], 'box': expected_box}, f'actual render sample differs at {i}')
    if '1' in after and '1' not in anchor:
        inferred.append(row['time'])
    if '1' in before and '1' not in anchor:
        baseline_inferred.append(row['time'])
require(added == actual['addedSamples'] == receipt['addedSamples'] == list(range(288, 348)), 'addition list differs')
require(inferred == receipt['parameters']['inferred_times'] == prefix['variants']['combined']['inferred_times'], 'inferred differs from r15')
require(set(inferred) - set(baseline_inferred) == {rows[i]['time'] for i in added}, 'unexpected inferred additions')
require(set(baseline_inferred) <= set(inferred) and receipt['inferredB'] == len(inferred), 'inferred loss/count')
print(json.dumps({'samples': len(rows), 'memberCounts': counts, 'originalLostOrChanged': 0,
                  'duplicateOwnership': 0, 'addedB': len(added), 'anchorsChanged': 0,
                  'baselineInferred': len(baseline_inferred), 'actualInferred': len(inferred),
                  'r15InferredUnchanged': True, 'receiptFilesVerified': len(receipt['files']),
                  'artifactsVerified': len(validation['artifactHashes']),
                  'actualMappingsSha256': digest(p / 'actual-mappings.json'),
                  'checkSha256': digest(Path(__file__))}, indent=2))
