"""Read-only mapping regression; no inference, rendering, or visual adjudication."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import runpy

parser = argparse.ArgumentParser()
parser.add_argument('experiment', type=Path)
parser.add_argument('comparison', type=Path)
args = parser.parse_args()
repo = Path(__file__).resolve().parents[2]
api = runpy.run_path(str(repo / 'scripts/audit-track-identities.py'))
run = args.experiment / 'new-baseline-20261104-run1'
files = [run / name for name in ('paths.json', 'observations.json', 'anchors.json',
         'early-reentry-continuity-full.json', 'quality-offline-gap-fill.json')]
files += [args.experiment / name for name in ('cbiou-replay-full.json', 'cbiou-replay-36s.json')]
files += [args.comparison, repo / 'scripts/audit-track-identities.py', Path(__file__)]
hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
rows = json.loads((run / 'observations.json').read_text())
maps = [r['members']['baseline'] for r in json.loads((run / 'paths.json').read_text())]
for name in ('early-reentry-continuity-full.json', 'quality-offline-gap-fill.json'):
    for change in json.loads((run / name).read_text())['comparison']['allMemberChanges']:
        if maps[change['frame']] != change['before']:
            raise ValueError('native patch precondition failed')
        maps[change['frame']] = change['after']
anchors = api['load_frozen_anchors'](run)
tracks = json.loads((args.experiment / 'cbiou-replay-full.json').read_text())['rows']
short = json.loads((args.experiment / 'cbiou-replay-36s.json').read_text())['rows']
if not len(rows) == len(maps) == len(anchors) == len(tracks):
    raise ValueError('full input sample count mismatch')
gate = api['preflight_gap'](anchors, short, tracks)
audit = api['audit'](tracks, anchors)
comparison = json.loads(args.comparison.read_text())
if comparison['preflight'] != gate:
    raise ValueError('comparison preflight differs from current frozen inputs')
if [r['frame'] for r in comparison['rows']] != list(range(288, 348)):
    raise ValueError('comparison must cover exactly the fixed gap')

def check_mappings(values):
    counts = {str(i): 0 for i in range(5)}
    for i, mapping in enumerate(values):
        if len(set(mapping.values())) != len(mapping):
            raise ValueError(f'duplicate candidate ownership at sample {i}')
        for member, candidate in mapping.items():
            if member not in counts or not isinstance(candidate, int) or not 0 <= candidate < len(rows[i]['candidates']):
                raise ValueError(f'invalid member/candidate at sample {i}')
            counts[member] += 1
        for member, candidate in anchors[i].items():
            if mapping.get(member) != candidate:
                raise ValueError(f'frozen anchor lost/changed at sample {i}, member {member}')
    return counts

baseline_counts = check_mappings(maps)
variants = {}
for variant in ('cbiou', 'sam', 'combined'):
    projected = copy.deepcopy(maps)
    additions = []
    for row in comparison['rows']:
        i, candidate = row['frame'], row[variant]
        if candidate is None:
            continue
        decision = api['preflight_candidate'](gate, maps[i], anchors[i], tracks[i], candidate)
        if decision['decision'] != 'pending':
            raise ValueError(f'{variant} proposal rejected at {i}: {decision["reason"]}')
        projected[i]['1'] = candidate
        additions.append(i)
    for before, after in zip(maps, projected):
        if any(after.get(member) != candidate for member, candidate in before.items()):
            raise ValueError(f'{variant} lost/changed original mapping')
    variants[variant] = {'memberCounts': check_mappings(projected), 'addedSamples': additions,
                         'originalMappingsLostOrChanged': 0, 'duplicateOwnership': 0}

probes = 0
for i, row in enumerate(tracks):
    for candidate, track in zip(row['candidate'], row['track_id']):
        if track in audit['conflicts']:
            for member in baseline_counts:
                decision = api['screen_candidate'](maps[i], member, candidate, track, audit['conflicts'])
                if decision['decision'] != 'reject' or decision['assignments'] != maps[i]:
                    raise ValueError('conflict quarantine altered native mapping or accepted proposal')
                probes += 1
if hashes != {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}:
    raise RuntimeError('inputs changed during diagnostic')
print(json.dumps({'samples': len(rows), 'baselineMemberCounts': baseline_counts,
                  'variants': variants, 'conflictingTracks': list(audit['conflicts']),
                  'conflictRejectionProbes': probes, 'files': hashes,
                  'scope': 'projected frozen proposal mappings only; not rendered outputs or visual truth'}, indent=2))
