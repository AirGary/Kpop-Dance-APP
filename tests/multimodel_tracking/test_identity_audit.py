import copy
import runpy
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[2] / 'scripts/audit-track-identities.py'


class IdentityAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = runpy.run_path(str(SCRIPT), run_name='audit_test')

    def audit(self, anchors, ids=None):
        rows = [{'frame': i, 'time': i / 10, 'candidate': [0, 1],
                 'track_id': (ids or [[7, 8]] * len(anchors))[i]}
                for i in range(len(anchors))]
        return self.api['audit'](rows, anchors)

    def test_sequential_conflict(self):
        report = self.audit([{'A': 0}, {'B': 0}])
        self.assertEqual(report['conflicts'][7]['classification'], 'sequential_anchor_disagreement')
        self.assertEqual(report['conflicts'][7]['memberTransitions'], 1)

    def test_simultaneous_conflict(self):
        report = self.audit([{'A': 0, 'B': 0}])
        self.assertEqual(report['conflicts'][7]['classification'], 'simultaneous_anchor_contention')

    def test_unassigned_is_not_track(self):
        report = self.audit([{'A': 0}, {'B': 0}], [[-1, 8], [-1, 8]])
        self.assertEqual(report['anchoredTracks'], 0)
        self.assertEqual(report['conflictingTracks'], 0)

    def test_malformed_parallel_arrays_rejected(self):
        with self.assertRaises(ValueError):
            self.api['audit']([{'frame': 0, 'time': 0, 'candidate': [0], 'track_id': []}], [{}])

    def test_frame_misalignment_rejected(self):
        with self.assertRaises(ValueError):
            self.api['audit']([{'frame': 3, 'time': 0, 'candidate': [], 'track_id': []}], [{}])

    def test_conflict_rejection_preserves_assignments(self):
        original = {'A': 1}
        saved = copy.deepcopy(original)
        result = self.api['screen_candidate'](original, 'B', 0, 7, {7})
        self.assertEqual(result, {'assignments': saved, 'decision': 'reject', 'reason': 'conflicting_frozen_anchors'})
        self.assertEqual(original, saved)

    def test_occupied_candidate_rejected(self):
        result = self.api['screen_candidate']({'A': 0}, 'B', 0, 8, set())
        self.assertEqual(result['reason'], 'candidate_already_owned')

    def test_existing_target_not_overwritten(self):
        result = self.api['screen_candidate']({'B': 1}, 'B', 0, 8, set())
        self.assertEqual(result['reason'], 'target_already_assigned')

    def test_nonconflict_is_not_identity_proof(self):
        result = self.api['screen_candidate']({}, 'B', 0, 8, set())
        self.assertEqual(result['decision'], 'pending')
        self.assertEqual(result['assignments'], {})

    def test_unassigned_rejected(self):
        result = self.api['screen_candidate']({}, 'B', 0, -1, set())
        self.assertEqual(result['reason'], 'unassigned_track')


if __name__ == '__main__':
    unittest.main()
