"""Additional real-CLI refusal checks, without masks or model execution."""
import copy
import importlib.util
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('tracking_cli_fixture', ROOT / 'tests/multimodel_tracking/test_compare_preflight_cli.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


class IndependentR2Tests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture.ComparePreflightCLITests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def test_time_only_prefix_drift_aborts_without_report(self):
        f = self.fixture
        full = copy.deepcopy(f.tracks)
        full[100]['time'] += .01
        process, report = f.execute(full)
        self.assertNotEqual(process.returncode, 0)
        self.assertIsNone(report)
        self.assertIn('replay prefix mismatch', process.stderr)

    def test_anchor_patch_precondition_aborts_without_report(self):
        f = self.fixture
        f.patch['anchorChanges'] = [dict(frame=348, before={}, after={'1': 0})]
        process, report = f.execute()
        self.assertNotEqual(process.returncode, 0)
        self.assertIsNone(report)
        self.assertIn('anchor patch precondition failed', process.stderr)

    def test_frozen_ownership_blocks_candidate_before_masks(self):
        f = self.fixture
        # A different, nonconflicting anonymous track belongs to member 2.
        for i in range(288, 348):
            f.tracks[i]['track_id'] = [8]
            f.anchors[i]['baseline'] = {'2': 0}
        original = copy.deepcopy(f.anchors)
        process, report = f.execute()
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(report['preflight']['decision'], 'pending')
        for row in report['rows']:
            self.assertEqual(row['rejections']['0'], 'frozen_candidate_already_owned')
            self.assertTrue(all(row[k] is None for k in ('cbiou', 'sam', 'combined')))
        self.assertEqual(f.anchors, original)

    def test_preflight_does_not_mutate_inputs_or_expose_assignment_alias(self):
        api = runpy.run_path(str(ROOT / 'scripts/audit-track-identities.py'))
        f = self.fixture
        anchors = [r['baseline'] for r in f.anchors]
        snapshot = copy.deepcopy((anchors, f.tracks))
        gap = api['preflight_gap'](anchors, f.tracks, f.tracks)
        assignments = {'2': 1}
        decision = api['preflight_candidate'](gap, assignments, {}, f.tracks[288], 0)
        self.assertEqual(decision['decision'], 'pending')
        decision['assignments']['3'] = 2
        self.assertEqual(assignments, {'2': 1})
        self.assertEqual((anchors, f.tracks), snapshot)


if __name__ == '__main__':
    unittest.main()
