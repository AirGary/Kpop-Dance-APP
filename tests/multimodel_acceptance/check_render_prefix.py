"""Audit frozen R1/prefix preparation without encoding or model inference."""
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
from unittest.mock import patch

from stage_lab_analysis.detection import NormalizedBox
from stage_lab_analysis.fancam_demo.preview_render import _camera_boxes

ROOT = Path(__file__).resolve().parents[2]
EXP = local_paths.EXP_ROOT
PINNED = {
    'scripts/render-combined-trial.py': 'b5e306adccd6f7dbdfa48c36a1fb16efbd9914976b11f8b55e98865df5d5a9ad',
    'tests/multimodel_render/compare_short.py': 'e4e2324746fbe4e7cea02be9d91064752d8893f996152e3c3286d0a0e69e4b9a',
    'tests/multimodel_render/test_inferred_times.py': 'ed44ef7d4089543606a80dda7ae738d28fca4d4548df09f19c0db4b4f5c0f743',
    'scripts/audit-track-identities.py': '4c4c17e1e5af21bbf0f73577ac9618a84b4c6f10621236438bd7013db80bd1a5',
    'scripts/compare-gap-models.py': 'bdb4b46535c647d8fe97980334619871c0474b0cf1108ee8298a3ecab7f81d58',
    'tests/multimodel_render/preparation-final.json': 'f26e5db0674a7dfd524e6460b21776777c79776f38010ec21ff5541c3e51187a',
}


def check_hashes():
    for name, expected in PINNED.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name


check_hashes()
manifest = json.loads((ROOT / 'tests/multimodel_render/preparation-final.json').read_text())['files']
assert len(manifest) == 133
for name, expected in manifest.items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
script = ROOT / 'tests/multimodel_render/compare_short.py'
captured = {}


def trace(frame, event, arg):
    if event == 'return' and frame.f_code.co_name == 'main' and frame.f_code.co_filename == str(script):
        captured.update(frame.f_locals)
    return trace


original_tempdir = tempfile.TemporaryDirectory


def owned_tempdir(*args, **kwargs):
    kwargs['dir'] = Path(__file__).parent
    return original_tempdir(*args, **kwargs)


argv = [str(script), str(EXP), str(local_paths.FIVE_MEMBER_SOURCE), str(Path(__file__).parent / 'not-rendered')]
with patch.object(sys, 'argv', argv), patch('tempfile.TemporaryDirectory', owned_tempdir), contextlib.redirect_stdout(io.StringIO()):
    old_trace = sys.gettrace()
    sys.settrace(trace)
    try:
        runpy.run_path(str(script), run_name='__main__')
    finally:
        sys.settrace(old_trace)
assert captured['report']['rendered'] is False
assert captured['options']['duration'] == 38.0
assert captured['options']['missing_policy'] == 'hold'
assert captured['options']['hold_seconds'] == .5
run = EXP / 'new-baseline-20261104-run1'
read = lambda name: json.loads((run / name).read_text())
rows = read('observations.json')
maps = [r['members']['baseline'] for r in read('paths.json')]
anchors = [r['baseline'] for r in read('anchors.json')]
step2 = read('early-reentry-continuity-full.json')
for target, changes in ((maps, step2['comparison']['allMemberChanges']),
                        (anchors, step2['anchorChanges']),
                        (maps, read('quality-offline-gap-fill.json')['comparison']['allMemberChanges'])):
    for change in changes:
        assert target[change['frame']] == change['before']
        target[change['frame']] = change['after']
baseline = tuple((r['time'], NormalizedBox(*r['candidates'][m['1']]['box']) if '1' in m else None)
                 for r, m in zip(rows, maps))
assert captured['variants']['baseline'] == baseline
results = {}
for name, samples in captured['variants'].items():
    assert len(samples) == 1787 and samples[0][0] == 0
    assert samples[:288] == baseline[:288] and samples[348:] == baseline[348:]
    inferred = set(captured['report']['variants'][name]['inferred_times'])
    expected = {t for (t, box), anchor in zip(samples, anchors) if box is not None and '1' not in anchor}
    assert inferred == expected
    assert len(inferred) == (283 if name == 'baseline' else 343)
    options = dict(inferred_times=inferred, missing_policy='hold', hold_seconds=.5, expire_scale=True)
    times = tuple(t for t, _ in samples)
    short = _camera_boxes(samples, times, 1140, 30, **options)
    full = _camera_boxes(samples, times, 5360, 30, **options)
    # Full prefix through the review interval, before the short render's end boundary.
    assert short[:1080] == full[:1080], name
    results[name] = dict(samples=len(samples), inferred=len(inferred), matching_camera_frames=1080)
    assert captured['report']['parameters'] == dict(duration=38.0, member_code='B', fps=30,
                                                   width=540, height=960, missing_policy='hold', hold_seconds=.5)
check_hashes()
print(json.dumps(dict(status='PASS', scope='frozen R1 and 0–36s camera geometry only; no encoding',
                      hashes=PINNED, variants=results), indent=2))
