"""Execute the authorized frozen r16 experiment and retain reproducible evidence.

No production code edits, model inference, or overwrite of existing outputs.
"""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import time
from unittest.mock import patch

import cv2
import numpy as np
from stage_lab_analysis.detection import NormalizedBox
from stage_lab_analysis.fancam_demo.preview_render import _camera_boxes, _resolve_box_at, _stable_crops

ROOT = Path(__file__).resolve().parents[2]
EXP = Path('/Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb')
RUN = EXP / 'new-baseline-20261104-run1'
R15 = Path('/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15')
OUT = R15 / 'full-regression-r16'
SOURCE = Path('/Users/garysmac/Downloads/videoplayback.mp4')


def digest(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def save(name, value):
    with (OUT / name).open('x') as handle:
        json.dump(value, handle, indent=2)


def command(argv):
    started = time.perf_counter()
    result = subprocess.run(['rtk', 'proxy', *map(str, argv)], capture_output=True, text=True)
    record = dict(argv=['rtk', 'proxy', *map(str, argv)], exitCode=result.returncode,
                  wallSeconds=time.perf_counter()-started, stderr=result.stderr, stdout=result.stdout)
    if result.returncode:
        raise RuntimeError(record)
    return record


def segments(indices):
    spans = []
    for i in indices:
        if spans and spans[-1][1] == i:
            spans[-1][1] = i + 1
        else:
            spans.append([i, i + 1])
    return [dict(startFrame=a, endFrameExclusive=b, frames=b-a,
                 startSeconds=a/30, endSeconds=b/30, seconds=(b-a)/30) for a,b in spans]


def geometry(samples, inferred, count, width, height):
    times = tuple(t for t, _ in samples)
    camera = _camera_boxes(samples, times, count, 30, inferred_times=set(inferred),
                           missing_policy='hold', hold_seconds=.5, expire_scale=True)
    held = {i for i in range(count) if camera[i][0] is not None
            and _resolve_box_at(samples, times, i/30, missing_policy='hold')[0] is None}
    return camera, _stable_crops(camera, width, height, 30, held_frames=held)


def main():
    assert not OUT.exists(), 'Output exists; never overwrite or rerun in place'
    manifest = json.loads((ROOT / 'tests/multimodel_render/preparation-final.json').read_text())
    old = json.loads((RUN / 'B-offline-quality-r10.render.json').read_text())
    for receipt in (manifest, old):
        for path, expected in receipt['files'].items():
            assert digest(path) == expected, path
    baseline_video = RUN / 'B-offline-quality-r10.mp4'
    assert digest(baseline_video) == old['videoSha256']
    mapping_check = command([sys.executable, '-B', ROOT / 'tests/multimodel_tracking/check_full_regression.py',
                             EXP, ROOT / 'tests/multimodel_tracking/four-way-gap-preflight.json'])
    OUT.mkdir()
    save('preflight.json', dict(frozenFilesVerified=len(manifest['files']),
                               baselineFilesVerified=len(old['files']), mappingCheck=mapping_check,
                               runnerSha256=digest(__file__)))
    print('Preflight passed; encoding one frozen full-length candidate', flush=True)
    script = ROOT / 'scripts/render-combined-trial.py'
    video = OUT / 'B-fixed-gap-r16.mp4'
    argv = [str(script), str(EXP), str(SOURCE), str(video)]
    started = time.perf_counter()
    with patch.object(sys, 'argv', argv):
        state = runpy.run_path(str(script), run_name='__main__')
    render_wall = time.perf_counter()-started
    receipt = json.loads(video.with_suffix('.json').read_text())
    assert receipt['addedSamples'] == list(range(288,348))
    assert receipt['inferredB'] == 343
    samples = state['samples']
    save('actual-mappings.json', dict(provenance='Globals returned by actual successful frozen render CLI execution',
        argv=argv, scriptSha256=digest(script), receiptSha256=digest(video.with_suffix('.json')),
        sourceSha256=digest(SOURCE), addedSamples=state['added'], maps=state['maps'],
        anchors=state['anchors'], samples=[dict(time=t, box=None if b is None else [b.x,b.y,b.width,b.height]) for t,b in samples]))
    baseline_maps = [r['members']['baseline'] for r in json.loads((RUN/'paths.json').read_text())]
    for name in ('early-reentry-continuity-full.json', 'quality-offline-gap-fill.json'):
        for c in json.loads((RUN/name).read_text())['comparison']['allMemberChanges']:
            assert baseline_maps[c['frame']] == c['before']
            baseline_maps[c['frame']] = c['after']
    for i,(before,after) in enumerate(zip(baseline_maps,state['maps'])):
        assert all(after.get(k)==v for k,v in before.items())
        assert len(set(after.values()))==len(after)
        if not 288 <= i < 348:
            assert before==after
    baseline = tuple((r['time'], NormalizedBox(*r['candidates'][m['1']]['box']) if '1' in m else None)
                     for r,m in zip(state['rows'],baseline_maps))
    baseline_inferred = {t for (t,b),a in zip(baseline,state['anchors']) if b is not None and '1' not in a}
    cap = cv2.VideoCapture(str(SOURCE))
    width,height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    base_camera, base_crops = geometry(baseline, baseline_inferred,5360,width,height)
    full_camera, full_crops = geometry(samples,state['inferred'],5360,width,height)
    short_camera, short_crops = geometry(samples,state['inferred'],1140,width,height)
    assert full_camera[:1080] == short_camera[:1080]
    assert full_crops[:1080] == short_crops[:1080]
    prefix = json.loads((R15/'receipt.json').read_text())
    assert sorted(state['inferred']) == prefix['variants']['combined']['inferred_times']
    for row in prefix['comparison']['rows']:
        assert state['maps'][row['frame']]['1'] == row['combined']
    gain=[i for i,(a,b) in enumerate(zip(base_crops,full_crops)) if a[0] is None and b[0] is not None]
    loss=[i for i,(a,b) in enumerate(zip(base_crops,full_crops)) if a[0] is not None and b[0] is None]
    difference=[i for i,(a,b) in enumerate(zip(base_crops,full_crops)) if a!=b]
    ledgers={}
    for name,crops,expected in [('baseline',base_crops,old['render']['fallback_frames']),
                               ('candidate',full_crops,receipt['render']['fallback_frames'])]:
        ledger=[]
        for mode in sorted({mode for box,mode in crops if box is None}):
            for span in segments([i for i,(box,m) in enumerate(crops) if box is None and m==mode]):
                ledger.append(dict(span, technicalReason=mode, visualCause='pending visual diagnosis; occlusion/out-of-frame not inferred'))
        ledger.sort(key=lambda x:x['startFrame'])
        assert sum(s['frames'] for s in ledger)==expected
        ledgers[name]=dict(fallbackFrames=expected, fallbackSeconds=expected/30, segments=ledger)
    save('geometry.json',dict(fps=30,frameCount=5360,gain=segments(gain),loss=segments(loss),
        cropDifferences=segments(difference),cameraDifferences=segments([i for i,(a,b) in enumerate(zip(base_camera,full_camera)) if a!=b]),
        r15PrefixCameraMatches=1080,r15PrefixCropMatches=1080, fallbackLedger=ledgers,
        sourceDimensions=[width,height], note='Geometry only; not identity correctness'))
    print('Encoding and geometry complete; decoding both full videos',flush=True)
    validation=dict(renderInvocation=argv,renderExit=0,renderWrapperWallSeconds=render_wall,
                    runnerSha256=digest(__file__),videos={})
    for name,path,expected in [('baseline',baseline_video,old),('candidate',video,receipt)]:
        dec=command(['ffmpeg','-v','error','-i',path,'-f','null','-'])
        probe=command(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',path])
        data=json.loads(probe['stdout']); streams=data['streams']; v=streams[0]
        assert len(streams)==1 and v['codec_type']=='video'
        assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_read_frames']))==(540,960,'30/1',5360)
        assert abs(float(data['format']['duration'])-5360/30)<.001
        assert digest(path)==expected['videoSha256']
        validation['videos'][name]=dict(decode=dec,probe=probe,sha256=digest(path))
    assert digest(R15/'combined.mp4')==prefix['variants']['combined']['videoSha256']
    a,b=cv2.VideoCapture(str(R15/'combined.mp4')),cv2.VideoCapture(str(video))
    changed=[]; abs_sum=0; maximum=0
    for i in range(1080):
        ok1,x=a.read(); ok2,y=b.read(); assert ok1 and ok2 and x.shape==y.shape
        delta=np.abs(x.astype(np.int16)-y.astype(np.int16))
        abs_sum+=int(delta.sum()); maximum=max(maximum,int(delta.max()))
        if delta.any(): changed.append(i)
    a.release(); b.release()
    validation['prefixDecodedComparison']=dict(frames=1080,differingFrames=len(changed),
        changedIntervals=segments(changed),meanAbsoluteChannelError=abs_sum/(1080*540*960*3),
        maxAbsoluteChannelError=maximum,geometryEqual=True,
        interpretation='Lossy encoding pixel equality is measured, not assumed; visual identity remains unverified')
    for source in (manifest,receipt):
        assert all(digest(p)==h for p,h in source['files'].items())
    validation['artifactHashes']={p.name:digest(p) for p in OUT.iterdir() if p.is_file()}
    save('validation.json',validation)
    print(json.dumps(dict(performance=receipt['performance'],render=receipt['render'],
        gain=segments(gain),loss=segments(loss),cropDifferences=segments(difference),
        prefix=validation['prefixDecodedComparison'],validationSha256=digest(OUT/'validation.json')),indent=2),flush=True)


if __name__=='__main__':
    main()
