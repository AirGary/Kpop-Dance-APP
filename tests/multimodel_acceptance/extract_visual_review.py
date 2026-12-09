"""Local sampled source/baseline/candidate contact sheets; no video encoding."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
import local_paths  # noqa: E402
import cv2
import numpy as np
from pathlib import Path

root = local_paths.RENDER_R15
out = Path(__file__).parent / 'visual-review-20261120'
out.mkdir(exist_ok=False)
paths = [local_paths.FIVE_MEMBER_SOURCE, root/'baseline.mp4', root/'combined.mp4']
caps = [cv2.VideoCapture(str(p)) for p in paths]
times = [27 + i*.5 for i in range(19)]
for start in range(0, len(times), 4):
    rows=[]
    for t in times[start:start+4]:
        cells=[]
        for cap, name, width in zip(caps, ('source','baseline','combined'), (640,203,203)):
            cap.set(cv2.CAP_PROP_POS_MSEC,t*1000)
            ok, frame=cap.read()
            assert ok, (name,t)
            frame=cv2.resize(frame,(width,360))
            label=np.zeros((28,width,3),np.uint8)
            cv2.putText(label,f'{name} {t:.1f}s',(5,20),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,255,255),1)
            cells.append(np.vstack((label,frame)))
        rows.append(np.hstack(cells))
    assert cv2.imwrite(str(out/f'sheet-{start//4+1}.jpg'),np.vstack(rows))
for cap in caps: cap.release()
print('19 sampled times; 57 source/output frames; 5 contact sheets; no video encoded')
