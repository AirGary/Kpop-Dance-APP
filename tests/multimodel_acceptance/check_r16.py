"""Read-only actual r16 mapping, artifact and geometry audit; never encode."""
import hashlib
import json
from pathlib import Path
import cv2
import numpy as np
from stage_lab_analysis.detection import NormalizedBox
from stage_lab_analysis.fancam_demo.preview_render import _camera_boxes, _resolve_box_at, _stable_crops

EXP = Path('/Users/garysmac/.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb')
RUN = EXP/'new-baseline-20261104-run1'
R15 = Path('/Users/garysmac/.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15')
OUT = R15/'full-regression-r16'
read = lambda p: json.loads(p.read_text())
def digest(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

actual=read(OUT/'actual-mappings.json'); receipt=read(OUT/'B-fixed-gap-r16.json')
validation=read(OUT/'validation.json'); geo=read(OUT/'geometry.json')
old=read(RUN/'B-offline-quality-r10.render.json'); short=read(R15/'receipt.json')
assert digest(OUT/'validation.json')=='20718e5e1faa1206342f04f072d5af3d9c0407d95981961405849da9792fac74'
assert digest(OUT/'crop-history-diagnosis.json')=='548b8bce592dcb38f9dc3da542c5684040c77f7c30da4065bf3e8d5100efcff0'
for r in (receipt,old,short):
    for p,h in r['files'].items(): assert digest(p)==h, p
for name,h in validation['artifactHashes'].items(): assert digest(OUT/name)==h,name
assert digest('tests/multimodel_render/run_full_regression.py')==validation['runnerSha256']
assert actual['receiptSha256']==digest(OUT/'B-fixed-gap-r16.json')
assert actual['scriptSha256']==digest('scripts/render-combined-trial.py')
rows=read(RUN/'observations.json'); maps=[r['members']['baseline'] for r in read(RUN/'paths.json')]
anchors=[r['baseline'] for r in read(RUN/'anchors.json')]
step=read(RUN/'early-reentry-continuity-full.json')
for target,changes in ((maps,step['comparison']['allMemberChanges']),(anchors,step['anchorChanges']),
                       (maps,read(RUN/'quality-offline-gap-fill.json')['comparison']['allMemberChanges'])):
    for c in changes:
        assert target[c['frame']]==c['before']; target[c['frame']]=c['after']
expected=[dict(m) for m in maps]
for r in short['comparison']['rows']: expected[r['frame']]['1']=r['combined']
assert actual['maps']==expected and actual['anchors']==anchors
assert actual['addedSamples']==receipt['addedSamples']==list(range(288,348))
assert all(len(set(m.values()))==len(m) for m in actual['maps'])
def samples(mapping):
    return tuple((r['time'],NormalizedBox(*r['candidates'][m['1']]['box']) if '1' in m else None) for r,m in zip(rows,mapping))
base=samples(maps); candidate=samples(actual['maps'])
assert actual['samples']==[dict(time=t,box=None if b is None else [b.x,b.y,b.width,b.height]) for t,b in candidate]
def geometry(ss,count):
    inferred={t for (t,b),a in zip(ss,anchors) if b is not None and '1' not in a}
    times=tuple(t for t,b in ss)
    cam=_camera_boxes(ss,times,count,30,inferred_times=inferred,missing_policy='hold',hold_seconds=.5,expire_scale=True)
    held={i for i,(b,_) in enumerate(cam) if b is not None and _resolve_box_at(ss,times,i/30,missing_policy='hold')[0] is None}
    crops=_stable_crops(cam,2560,1440,30,held_frames=held)
    return cam,crops,held
bc,bp,bh=geometry(base,5360); cc,cp,ch=geometry(candidate,5360)
sc,sp,_=geometry(candidate,1140)
assert cc[:1080]==sc[:1080] and cp[:1080]==sp[:1080]
def expand(spans):
    return [i for s in spans for i in range(s['startFrame'],s['endFrameExclusive'])]
assert [i for i,(a,b) in enumerate(zip(bp,cp)) if a[0] is None and b[0] is not None]==expand(geo['gain'])==list(range(877,1045))
assert [i for i,(a,b) in enumerate(zip(bp,cp)) if a[0] is not None and b[0] is None]==geo['loss']==[]
assert [i for i,(a,b) in enumerate(zip(bp,cp)) if a!=b]==expand(geo['cropDifferences'])==list(range(856,1123))
assert [i for i,(a,b) in enumerate(zip(bc,cc)) if a!=b]==expand(geo['cameraDifferences'])
assert bc[1057:]==cc[1057:] and bp[1123:]==cp[1123:] and bc[1123][0] is None
# Diagnostic fresh-state calculation isolates history; does not change actual render.
reset=lambda cam,held:_stable_crops(cam[1057:],2560,1440,30,held_frames={i-1057 for i in held if i>=1057})
assert reset(bc,bh)==reset(cc,ch)
for name,crops,r,path in (('baseline',bp,old,RUN/'B-offline-quality-r10.mp4'),('candidate',cp,receipt,OUT/'B-fixed-gap-r16.mp4')):
    ledger=geo['fallbackLedger'][name]
    missing=[i for i,(b,_) in enumerate(crops) if b is None]
    assert missing==expand(ledger['segments'])
    assert len(missing)==ledger['fallbackFrames']==r['render']['fallback_frames']
    for s in ledger['segments']:
        assert s['frames']==s['endFrameExclusive']-s['startFrame']
        assert s['seconds']==s['frames']/30
        assert all(crops[i][1]==s['technicalReason'] for i in range(s['startFrame'],s['endFrameExclusive']))
    v=validation['videos'][name]
    assert digest(path)==r['videoSha256']==v['sha256']
    assert v['decode']['exitCode']==v['probe']['exitCode']==0 and not v['decode']['stderr']
    assert v['decode']['argv']==['rtk','proxy','ffmpeg','-v','error','-i',str(path),'-f','null','-']
    probe=json.loads(v['probe']['stdout']); stream=probe['streams'][0]
    assert len(probe['streams'])==1 and stream['codec_type']=='video'
    assert (stream['width'],stream['height'],stream['avg_frame_rate'],int(stream['nb_read_frames']))==(540,960,'30/1',5360)
    assert abs(float(probe['format']['duration'])-5360/30)<.000001
    assert int(probe['format']['size'])==path.stat().st_size
caps=[cv2.VideoCapture(str(p)) for p in (R15/'combined.mp4',OUT/'B-fixed-gap-r16.mp4')]
for i in range(1080):
    a,x=caps[0].read(); b,y=caps[1].read()
    assert a and b and np.array_equal(x,y),i
for cap in caps: cap.release()
print(json.dumps(dict(status='PASS',actualMappings=1787,addedB=60,prefixPixelsEqual=1080,
    gainFrames=168,lossFrames=0,cropDifference=[856,1123],cameraIdenticalFrom=1057,
    resetDiagnosisConfirmed=True,fallbackFrames=[len([b for b,m in bp if b is None]),len([b for b,m in cp if b is None])],
    visualAcceptance=False),indent=2))
