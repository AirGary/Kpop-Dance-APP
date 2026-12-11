"""Receipt/control-flow tests with synthetic bytes, never video encoding."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
import local_paths  # noqa: E402
import contextlib
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
EXP = local_paths.EXP_ROOT
SOURCE = str(local_paths.FIVE_MEMBER_SOURCE)


@local_paths.requires(local_paths.EXP_ROOT, local_paths.FIVE_MEMBER_SOURCE)
class RenderReceiptTests(unittest.TestCase):
    def test_receipt_hashes_actual_mock_outputs_and_parameters(self):
        script = ROOT / 'tests/multimodel_render/compare_short.py'
        calls = []

        def fake_render(source, destination, samples, **options):
            calls.append((samples, options))
            destination.write_bytes(b'SYNTHETIC TEST BYTES - NOT VIDEO ' + destination.name.encode())
            return {'synthetic_test_only': True}

        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            output = Path(tmp) / 'synthetic'
            argv = [str(script), str(EXP), SOURCE, str(output), '--render']
            with patch.object(sys, 'argv', argv), patch('stage_lab_analysis.fancam_demo.preview_render.render_preview', fake_render), contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(str(script), run_name='__main__')
            receipt = json.loads((output / 'receipt.json').read_text())
            self.assertEqual(len(calls), 4)
            self.assertEqual(len(receipt['files']), 133)
            self.assertIn('excludes ffmpeg child', receipt['performance']['scope'])
            self.assertGreater(receipt['performance']['processPeakRssBytes'], 0)
            self.assertGreaterEqual(receipt['performance']['wallSeconds'], 0)
            for (name, entry), (samples, options) in zip(receipt['variants'].items(), calls):
                self.assertEqual(entry['videoSha256'], hashlib.sha256((output / f'{name}.mp4').read_bytes()).hexdigest())
                self.assertEqual(set(entry['inferred_times']), options['inferred_times'])
                self.assertEqual({k: v for k, v in options.items() if k != 'inferred_times'}, receipt['parameters'])
                self.assertGreaterEqual(entry['renderWallSeconds'], 0)
                self.assertEqual(len(samples), 1787)

    def test_render_entry_prefix_mismatch_aborts_before_encoder(self):
        script = ROOT / 'scripts/render-combined-trial.py'
        path = EXP / 'cbiou-replay-36s.json'
        changed = json.loads(path.read_text())
        changed['rows'][0]['time'] += .01
        original = Path.read_text

        def altered_read(p, *args, **kwargs):
            return json.dumps(changed) if p == path else original(p, *args, **kwargs)

        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            output = Path(tmp) / 'never.mp4'
            argv = [str(script), str(EXP), SOURCE, str(output)]
            with patch.object(sys, 'argv', argv), patch.object(Path, 'read_text', altered_read), patch('stage_lab_analysis.fancam_demo.preview_render.render_preview') as encoder:
                with self.assertRaisesRegex(ValueError, 'replay prefix mismatch'):
                    runpy.run_path(str(script), run_name='__main__')
                encoder.assert_not_called()
            self.assertFalse(output.exists())
            self.assertFalse(output.with_suffix('.json').exists())


if __name__ == '__main__':
    unittest.main()
