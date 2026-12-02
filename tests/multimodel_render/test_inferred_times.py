"""Frozen-input call-contract checks; no video encoding or model inference."""
import json
import contextlib
import io
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

EXPERIMENT = Path('/Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb')
ROOT = Path(__file__).resolve().parents[2]


class InferredTimesTests(unittest.TestCase):
    def test_actual_short_preparation_entry(self):
        script = ROOT / 'tests/multimodel_render/compare_short.py'
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            output = Path(tmp) / 'not-created'
            argv = [str(script), str(EXPERIMENT), '/Users/garysmac/Downloads/videoplayback.mp4', str(output)]
            stdout = io.StringIO()
            with patch.object(sys, 'argv', argv), contextlib.redirect_stdout(stdout):
                runpy.run_path(str(script), run_name='__main__')
            report = json.loads(stdout.getvalue())
            self.assertFalse(report['rendered'])
            self.assertFalse(output.exists())
            self.assertEqual(report['comparison']['preflight']['prefixSamplesVerified'], 360)
            self.assertEqual(report['variants']['baseline']['inferredB'], 283)
            for name in ('cbiou', 'sam', 'combined'):
                self.assertEqual(report['variants'][name]['inferredB'], 343)
            self.assertTrue(report['singleModelsEqualCombined'])

    def test_conflicting_track_is_rejected_by_render_entry(self):
        run = EXPERIMENT / 'new-baseline-20261104-run1'
        anchor_path = run / 'anchors.json'
        anchors = json.loads(anchor_path.read_text())
        full = json.loads((EXPERIMENT / 'cbiou-replay-full.json').read_text())['rows']
        patched = {c['frame'] for c in json.loads((run / 'early-reentry-continuity-full.json').read_text())['anchorChanges']}
        row = next(r for r in full if 1 in r['track_id'] and r['frame'] not in patched and r['frame'] < 287)
        anchors[row['frame']]['baseline']['synthetic_conflict'] = row['candidate'][row['track_id'].index(1)]
        original_read = Path.read_text

        def read_text(path, *args, **kwargs):
            return json.dumps(anchors) if path == anchor_path else original_read(path, *args, **kwargs)

        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            argv = ['render-combined-trial.py', str(EXPERIMENT), '/Users/garysmac/Downloads/videoplayback.mp4', str(Path(tmp) / 'trial.mp4')]
            with patch.object(sys, 'argv', argv), patch.object(Path, 'read_text', read_text), patch('stage_lab_analysis.fancam_demo.preview_render.render_preview', return_value={}) as render:
                runpy.run_path(str(ROOT / 'scripts/render-combined-trial.py'), run_name='__main__')
            samples = render.call_args.args[2]
            self.assertTrue(all(samples[i][1] is None for i in range(288, 348)))
            receipt = json.loads((Path(tmp) / 'trial.json').read_text())
            self.assertEqual(receipt['addedSamples'], [])
            self.assertEqual(receipt['preflight']['reason'], 'conflicting_frozen_anchors')

    def test_frozen_r10_provenance_is_preserved(self):
        run = EXPERIMENT / 'new-baseline-20261104-run1'
        rows = json.loads((run / 'observations.json').read_text())
        mappings = [r['members']['baseline'] for r in json.loads((run / 'paths.json').read_text())]
        for name in ('early-reentry-continuity-full.json', 'quality-offline-gap-fill.json'):
            for c in json.loads((run / name).read_text())['comparison']['allMemberChanges']:
                mappings[c['frame']] = c['after']
        anchors = [r['baseline'] for r in json.loads((run / 'anchors.json').read_text())]
        for c in json.loads((run / 'early-reentry-continuity-full.json').read_text())['anchorChanges']:
            self.assertEqual(anchors[c['frame']], c['before'])
            anchors[c['frame']] = c['after']
        for mask in (False, True):
            with self.subTest(mask=mask), tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
                argv = ['render-combined-trial.py', str(EXPERIMENT), '/Users/garysmac/Downloads/videoplayback.mp4', str(Path(tmp) / 'trial.mp4')]
                if mask:
                    argv.append('--mask-framing')
                with patch.object(sys, 'argv', argv), patch('stage_lab_analysis.fancam_demo.preview_render.render_preview', return_value={}) as render:
                    runpy.run_path(str(ROOT / 'scripts/render-combined-trial.py'), run_name='__main__')
                samples = render.call_args.args[2]
                expected = {t for (t, box), anchor in zip(samples, anchors) if box is not None and '1' not in anchor}
                self.assertEqual(len(expected), 343)
                self.assertEqual(set(render.call_args.kwargs.get('inferred_times', [])), expected)
                self.assertEqual(render.call_args.kwargs['duration'], 178.661807)
                self.assertEqual(render.call_args.kwargs['missing_policy'], 'hold')
                self.assertEqual(render.call_args.kwargs['hold_seconds'], .5)
                receipt = json.loads((Path(tmp) / 'trial.json').read_text())
                self.assertEqual(receipt['parameters']['fps'], 30)
                self.assertEqual(receipt['parameters']['width'], 540)
                self.assertEqual(receipt['parameters']['height'], 960)
                self.assertEqual(receipt['parameters']['inferred_times'], sorted(expected))
                self.assertGreaterEqual(receipt['performance']['wallSeconds'], 0)
                self.assertGreater(receipt['performance']['processPeakRssBytes'], 0)
                self.assertEqual(len(samples), len(rows))
                from stage_lab_analysis.detection import NormalizedBox
                for i, ((_, box), mapping) in enumerate(zip(samples, mappings)):
                    if not 288 <= i < 348:
                        expected_box = NormalizedBox(*rows[i]['candidates'][mapping['1']]['box']) if '1' in mapping else None
                        self.assertEqual(box, expected_box)


if __name__ == '__main__':
    unittest.main()
