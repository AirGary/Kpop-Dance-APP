"""Synthetic inputs exercise the real comparison CLI, without model inference."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[2] / 'scripts/compare-gap-models.py'


class ComparePreflightCLITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.run = self.root / 'new-baseline-20261104-run1'
        self.run.mkdir()
        self.anchors = [{'frame': i, 'baseline': {}} for i in range(360)]
        for i in (287, 348):
            self.anchors[i]['baseline'] = {'1': 0}
        self.tracks = [{'frame': i, 'time': i / 10, 'candidate': [0], 'track_id': [7]}
                       for i in range(360)]
        self.native = [{'members': {'baseline': {}, 'step3': {}}} for _ in range(360)]
        self.patch = {'anchorChanges': [], 'comparison': {'allMemberChanges': []}}

    def execute(self, full=None):
        files = {
            self.run / 'anchors.json': self.anchors,
            self.run / 'paths.json': self.native,
            self.run / 'observations.json': [
                {'frame': i, 'time': i / 10, 'candidates': [{'confidence': .9, 'box': [0, 0, 1, 1]}]}
                for i in range(360)],
            self.run / 'early-reentry-continuity-full.json': self.patch,
            self.run / 'quality-offline-gap-fill.json': {'comparison': {'allMemberChanges': []}},
            self.root / 'cbiou-replay-36s.json': {'rows': self.tracks},
            self.root / 'cbiou-replay-full.json': {'rows': full if full is not None else self.tracks},
        }
        for path, value in files.items():
            path.write_text(json.dumps(value))
        output = self.root / 'output.json'
        proc = subprocess.run([sys.executable, '-B', str(SCRIPT), str(self.root), str(output)],
                              capture_output=True, text=True)
        return proc, json.loads(output.read_text()) if output.exists() else None

    def assert_closed(self, reason):
        proc, report = self.execute()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(report['preflight']['reason'], reason)
        for row in report['rows']:
            self.assertTrue(all(row[k] is None for k in ('cbiou', 'sam', 'combined')))
        self.assertTrue(all(x['members']['baseline'] == {} for x in self.native))

    def test_cli_conflicting_track_rejected(self):
        self.anchors[100]['baseline'] = {'2': 0}
        self.assert_closed('conflicting_frozen_anchors')

    def test_cli_missing_anchor_rejected(self):
        self.anchors[348]['baseline'] = {}
        self.assert_closed('missing_endpoint_anchor')

    def test_cli_inconsistent_endpoint_tracks_rejected(self):
        self.tracks[348]['track_id'] = [8]
        self.assert_closed('endpoint_track_disagreement')

    def test_cli_uses_updated_anchors(self):
        self.patch['anchorChanges'] = [{'frame': 348, 'before': {'1': 0}, 'after': {}}]
        self.assert_closed('missing_endpoint_anchor')

    def test_cli_endpoint_contention_rejected(self):
        self.anchors[348]['baseline']['2'] = 0
        self.assert_closed('endpoint_anchor_contention')

    def test_cli_unassigned_endpoint_rejected(self):
        self.tracks[348]['track_id'] = [-1]
        self.assert_closed('unassigned_endpoint_track')

    def test_cli_prefix_mismatch_is_error_without_output(self):
        full = json.loads(json.dumps(self.tracks))
        full[0]['track_id'] = [99]
        proc, report = self.execute(full)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIsNone(report)
        self.assertIn('replay prefix mismatch', proc.stderr)

    def test_cli_occupied_candidates_rejected(self):
        for i in range(288, 348):
            self.native[i]['members']['baseline'] = {'2': 0}
        proc, report = self.execute()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(report['preflight']['decision'], 'pending')
        for row in report['rows']:
            self.assertEqual(row['rejections']['0'], 'candidate_already_owned')
            self.assertEqual(row['baseline'], None)
            self.assertTrue(all(row[k] is None for k in ('cbiou', 'sam', 'combined')))

    def test_cli_existing_target_is_preserved(self):
        for i in range(288, 348):
            self.native[i]['members']['baseline'] = {'1': 0}
        proc, report = self.execute()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for row in report['rows']:
            self.assertEqual(row['baseline'], 0)
            self.assertEqual(row['rejections']['0'], 'target_already_assigned')
            self.assertTrue(all(row[k] is None for k in ('cbiou', 'sam', 'combined')))


if __name__ == '__main__':
    unittest.main()
