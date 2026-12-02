"""Prepare the fixed 0–38s comparison; encoding requires --render authorization.

Keep the entire prefix so camera scale history is identical to the full render.
Review 27–36s; 36–38s provides smoothing tail, not a new acceptance interval.
"""
import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import resource
import runpy
import sys
import tempfile
import time
from unittest.mock import patch

from stage_lab_analysis.detection import NormalizedBox
from stage_lab_analysis.fancam_demo.preview_render import render_preview
from stage_lab_analysis.fancam_demo import preview_render


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('experiment', type=Path)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--render', action='store_true')
    args = parser.parse_args()
    started = time.perf_counter()
    root = Path(__file__).resolve().parents[2]
    script = root / 'scripts/render-combined-trial.py'
    compare_script = root / 'scripts/compare-gap-models.py'
    run = args.experiment / 'new-baseline-20261104-run1'
    files = [script, compare_script, root / 'scripts/audit-track-identities.py', Path(__file__), Path(preview_render.__file__), args.source,
             args.experiment / 'cbiou-replay-36s.json', args.experiment / 'cbiou-replay-full.json']
    files += [run / name for name in ('observations.json', 'paths.json', 'anchors.json', 'early-reentry-continuity-full.json', 'quality-offline-gap-fill.json')]
    files += [args.experiment / 'sam-gap-run1' / d / f'{i:05d}.png' for d in ('forward', 'reverse') for i in range(288, 348)]
    hashes = {str(p): digest(p) for p in files}
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp, contextlib.redirect_stdout(io.StringIO()):
        comparison_path = Path(tmp) / 'safe-comparison.json'
        with patch.object(sys, 'argv', [str(compare_script), str(args.experiment), str(comparison_path)]):
            runpy.run_path(str(compare_script), run_name='__main__')
        comparison_report = json.loads(comparison_path.read_text())
        with patch.object(sys, 'argv', [str(script), str(args.experiment), str(args.source), str(Path(tmp) / 'capture.mp4')]), patch('stage_lab_analysis.fancam_demo.preview_render.render_preview', return_value={}) as captured:
            trial_state = runpy.run_path(str(script), run_name='__main__')
        samples = captured.call_args.args[2]
        options = dict(captured.call_args.kwargs, duration=38.0)
    if comparison_report['preflight'] != trial_state['preflight']:
        raise ValueError('Comparison and renderer preflight disagree')
    rows = json.loads((run / 'observations.json').read_text())
    comparison = comparison_report['rows']
    assert [r['frame'] for r in comparison] == list(range(288, 348))
    variants = {}
    for name in ('baseline', 'cbiou', 'sam', 'combined'):
        variant = list(samples)
        for row in comparison:
            i, candidate = row['frame'], row[name]
            box = NormalizedBox(*rows[i]['candidates'][candidate]['box']) if candidate is not None else None
            if name == 'combined':
                assert box == samples[i][1], 'Frozen comparison differs from current combined trial'
            variant[i] = (samples[i][0], box)
        variants[name] = tuple(variant)
    report = {'files': hashes, 'rendered': args.render, 'runtime': {'python': sys.version, 'opencv': trial_state['cv2'].__version__, 'numpy': trial_state['np'].__version__}, 'parameters': {k: v for k, v in options.items() if k != 'inferred_times'}, 'reviewInterval': [27, 36], 'comparison': comparison_report, 'singleModelsEqualCombined': variants['cbiou'] == variants['sam'] == variants['combined'], 'variants': {}}
    if args.render:
        args.output.mkdir(exist_ok=False, parents=True)
    for name, variant in variants.items():
        inferred = {t for (t, box), anchor in zip(variant, trial_state['anchors'])
                    if box is not None and '1' not in anchor}
        entry = {'inferredB': len(inferred), 'samplesB': sum(box is not None for _, box in variant), 'inferred_times': sorted(inferred)}
        if args.render:
            destination = args.output / f'{name}.mp4'
            render_started = time.perf_counter()
            entry['render'] = render_preview(args.source, destination, variant, **dict(options, inferred_times=inferred))
            entry['renderWallSeconds'] = time.perf_counter() - render_started
            entry['videoSha256'] = digest(destination)
        report['variants'][name] = entry
    assert hashes == {str(p): digest(p) for p in files}
    report['performance'] = {'wallSeconds': time.perf_counter() - started,
        'processPeakRssBytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024),
        'scope': 'wall: whole preparation/render/hash run; RSS: Python process lifetime high-water mark, excludes ffmpeg child; per-variant wall: render_preview call only'}
    if args.render:
        with (args.output / 'receipt.json').open('x') as handle:
            json.dump(report, handle, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
