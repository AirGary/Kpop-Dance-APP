"""Report disagreements between anonymous tracks and frozen identity anchors."""
import argparse
import collections
import json
from pathlib import Path

def screen_candidate(assignments, member, candidate, track, conflicts):
    """Read-only preflight: even a nonconflicting track is not identity proof."""
    if track < 0:
        reason = "unassigned_track"
    elif track in conflicts:
        reason = "conflicting_frozen_anchors"
    elif member in assignments:
        reason = "target_already_assigned"
    elif candidate in assignments.values():
        reason = "candidate_already_owned"
    else:
        return {"assignments": dict(assignments), "decision": "pending",
                "reason": "requires_bidirectional_identity_and_scene_validation"}
    return {"assignments": dict(assignments), "decision": "reject", "reason": reason}


def audit(rows, anchors):
    if len(rows) != len(anchors):
        raise ValueError("track/anchor sample count mismatch")
    evidence = collections.defaultdict(list)
    for i, (row, anchor) in enumerate(zip(rows, anchors)):
        if row['frame'] != i or len(row['candidate']) != len(row['track_id']):
            raise ValueError("misaligned frame or candidate/track arrays")
        if len(set(row['candidate'])) != len(row['candidate']):
            raise ValueError("duplicate candidate in track row")
        assigned = [t for t in row['track_id'] if t >= 0]
        if len(set(assigned)) != len(assigned):
            raise ValueError("track assigned to multiple candidates in one frame")
        ids = dict(zip(row['candidate'], row['track_id']))
        for member, candidate in anchor.items():
            if candidate in ids and ids[candidate] >= 0:
                evidence[ids[candidate]].append(
                    {"frame": i, "time": row['time'], "member": member, "candidate": candidate})
    conflicts = {}
    for track, observations in evidence.items():
        counts = collections.Counter(x['member'] for x in observations)
        if len(counts) <= 1:
            continue
        per_frame = collections.defaultdict(set)
        for observation in observations:
            per_frame[observation['frame']].add(observation['member'])
        simultaneous = [i for i, members in per_frame.items() if len(members) > 1]
        conflicts[track] = {
            "counts": dict(counts), "observations": observations,
            "classification": "simultaneous_anchor_contention" if simultaneous else "sequential_anchor_disagreement",
            "simultaneousFrames": simultaneous,
            "memberTransitions": sum(a['member'] != b['member'] for a, b in zip(observations, observations[1:])),
        }
    rejected = 0
    for row, anchor in zip(rows, anchors):
        for candidate, track in zip(row['candidate'], row['track_id']):
            if track in conflicts:
                decision = screen_candidate(anchor, '__probe__', candidate, track, conflicts)
                if decision['decision'] != 'reject' or decision['assignments'] != anchor:
                    raise RuntimeError("unsafe conflict screening")
                rejected += 1
    return {"samples": len(rows), "anchoredTracks": len(evidence),
            "conflictingTracks": len(conflicts),
            "interpretation": "Disagreement with frozen anchors; inspect source to adjudicate.",
            "conflicts": conflicts,
            "safetyPreflight": {"conflictingCandidateOccurrencesRejected": rejected,
                                "newAssignments": 0, "originalAssignmentsChanged": 0,
                                "scope": "read-only screening; not integrated into tracker or renderer"}}


def load_frozen_anchors(run):
    records = json.loads((Path(run) / 'anchors.json').read_text())
    if any(r['frame'] != i for i, r in enumerate(records)):
        raise ValueError('misaligned anchor frames')
    anchors = [r['baseline'] for r in records]
    for change in json.loads((Path(run) / 'early-reentry-continuity-full.json').read_text())['anchorChanges']:
        if anchors[change['frame']] != change['before']:
            raise ValueError('anchor patch precondition failed')
        anchors[change['frame']] = change['after']
    return anchors


def preflight_gap(anchors, short_rows, full_rows):
    """Fixed B gap 288..347 only; no scene-cut detection or generic gap approval."""
    if len(short_rows) != 360 or short_rows != full_rows[:360]:
        raise ValueError('replay prefix mismatch: require identical 360 samples')
    report = audit(full_rows, anchors)
    result = {'decision': 'reject', 'reason': None, 'identity': None,
              'conflictingTracks': list(report['conflicts']),
              'scope': 'fixed B gap 288..347 only; scene cuts not detected',
              'prefixSamplesVerified': 360}
    identities = []
    for frame in (287, 348):
        candidate = anchors[frame].get('1')
        if candidate is None:
            result['reason'] = 'missing_endpoint_anchor'
            return result
        if list(anchors[frame].values()).count(candidate) != 1:
            result['reason'] = 'endpoint_anchor_contention'
            return result
        row = full_rows[frame]
        identity = dict(zip(row['candidate'], row['track_id'])).get(candidate, -1)
        if identity < 0:
            result['reason'] = 'unassigned_endpoint_track'
            return result
        identities.append(identity)
    if identities[0] != identities[1]:
        result['reason'] = 'endpoint_track_disagreement'
    elif identities[0] in report['conflicts']:
        result['reason'] = 'conflicting_frozen_anchors'
    else:
        result.update(decision='pending', reason='requires_local_model_evidence', identity=identities[0])
    return result


def preflight_candidate(gap, assignments, anchor, row, candidate):
    """Preserve originals; pending requires the caller's local model evidence."""
    if gap['decision'] != 'pending':
        return {'assignments': dict(assignments), 'decision': 'reject', 'reason': gap['reason']}
    if not 288 <= row['frame'] < 348:
        return {'assignments': dict(assignments), 'decision': 'reject', 'reason': 'outside_fixed_gap'}
    track = dict(zip(row['candidate'], row['track_id'])).get(candidate, -1)
    result = screen_candidate(assignments, '1', candidate, track, gap['conflictingTracks'])
    if result['decision'] == 'reject':
        return result
    frozen = screen_candidate(anchor, '1', candidate, track, gap['conflictingTracks'])
    if frozen['decision'] == 'reject':
        return {'assignments': dict(assignments), 'decision': 'reject', 'reason': 'frozen_' + frozen['reason']}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("tracks", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    anchors = load_frozen_anchors(args.run)
    report = audit(json.loads(args.tracks.read_text())['rows'], anchors)
    with args.output.open('x') as handle:
        json.dump(report, handle, indent=2)
    print('conflictingTracks', report['conflictingTracks'])
    print(json.dumps(report['safetyPreflight'], sort_keys=True))


if __name__ == '__main__':
    main()
