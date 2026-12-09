"""Compare the approved B preview with a 15-frame return to full stage."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
import local_paths  # noqa: E402
import json
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np

from check_face_comparison import samples_for
from run_full_regression import OUT, R15, RUN, SOURCE, command, digest, geometry
from stage_lab_analysis.fancam_demo.preview_render import _letterbox


def viewport(start, end, step):
    # Interpolate on a log zoom scale so each step is relative to the current view.
    t = step / 15
    easing = t * t * (3 - 2 * t)
    zoom = math.log((end[2] - end[0]) / (start[2] - start[0]))
    fraction = math.expm1(zoom * easing) / math.expm1(zoom) if zoom else easing
    return tuple(round(a + fraction * (b - a)) for a, b in zip(start, end))


def main():
    previous = R15 / 'B-face-f917aaeb-20261126' / 'B-prefix.mp4'
    assert digest(previous) == 'c9e87d7627021d6aa7bc15ccdf8c43900f2df271358667384478414c210f6ac2'
    patch_path = local_paths.FACE_GAP_DIR / 'B-local-530-533-v1.json'
    assert digest(patch_path) == 'f917aaebdff4b89fee4088f8579931159614e2c5e8e23dbe3a08c5874b88cb7c'
    patch = json.loads(patch_path.read_text())
    assert digest(SOURCE) == patch['sourceSha256'] and digest(OUT/'actual-mappings.json') == patch['actualMappingsSha256']
    actual = json.loads((OUT/'actual-mappings.json').read_text())
    rows = json.loads((RUN/'observations.json').read_text())
    for addition in patch['additions']:
        actual['maps'][addition['sample']][addition['member']] = addition['candidate']
    args = samples_for(rows, actual['maps'], actual['anchors'], '1')
    _, crops = geometry(*args, 5360, 2560, 1440)
    start = crops[1614][0]
    end = (0, 0, 2560, 1440)
    assert start == crops[1599][0] and all(crops[i][0] is None for i in range(1615,1631))
    boxes = [viewport(start, end, j) for j in range(16)]
    assert boxes[0] == start and boxes[-1] == end
    assert all(a[0]>=b[0] and a[1]>=b[1] and a[2]<=b[2] and a[3]<=b[3] for a,b in zip(boxes,boxes[1:]))
    folder = R15 / 'B-pullback-20261126'
    folder.mkdir()
    video = folder / 'B-before-after-44-56.mp4'
    old, source = [cv2.VideoCapture(str(p)) for p in (previous, SOURCE)]
    assert old.set(cv2.CAP_PROP_POS_FRAMES,1320)
    fps = source.get(cv2.CAP_PROP_FPS)
    proc = subprocess.Popen(['rtk','proxy','ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1024','-r','30','-i','pipe:0','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
    endpoint_errors = {}
    for i in range(1320,1680):
        ok, before = old.read()
        assert ok and round(old.get(cv2.CAP_PROP_POS_FRAMES)) == i+1
        after = before
        if 1614 <= i <= 1629:
            idx = math.floor(i/30*fps+1e-7)
            assert source.set(cv2.CAP_PROP_POS_FRAMES,idx)
            ok, image = source.read()
            assert ok and round(source.get(cv2.CAP_PROP_POS_FRAMES)) == idx+1
            left,top,right,bottom = boxes[i-1614]
            raw = _letterbox(image[top:bottom,left:right],540,960)
            if i in (1614,1629):
                # Compare below the original text overlay, before the comparison encode.
                error = cv2.absdiff(raw[40:],before[40:]).mean()
                assert error < 4, error
                endpoint_errors[i] = error
            else:
                after = raw
                cv2.putText(after,'B  |  RETURN TO STAGE',(6,26),0,.65,(0,0,0),3,cv2.LINE_AA)
                cv2.putText(after,'B  |  RETURN TO STAGE',(6,26),0,.65,(255,255,255),1,cv2.LINE_AA)
        canvas = np.zeros((1024,1080,3),np.uint8)
        canvas[64:] = np.hstack((before,after))
        for x,title in [(12,'BEFORE'),(552,'AFTER')]:
            cv2.putText(canvas,title,(x,25),0,.72,(255,255,255),2)
        cv2.putText(canvas,f'{i/30:.3f} s    frame {i}',(12,52),0,.6,(220,220,220),1)
        label = 'HOLD / NO NEW EVIDENCE' if 1600<=i<1615 else 'PULLBACK / NO NEW EVIDENCE' if 1615<=i<1629 else ''
        cv2.putText(canvas,label,(552,52),0,.6,(20,210,255),2)
        proc.stdin.write(canvas.tobytes())
    proc.stdin.close()
    assert proc.wait()==0
    old.release()
    source.release()
    assert not command(['ffmpeg','-v','error','-xerror','-i',video,'-f','null','-'])['stderr']
    stream = json.loads(command(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',video])['stdout'])['streams'][0]
    assert (int(stream['nb_read_frames']),stream['avg_frame_rate'],float(stream['duration'])) == (360,'30/1',12.)
    evidence = dict(viewports=boxes,firstFrame=1614,lastFrame=1629,endpointMeanAbsoluteError=endpoint_errors,
                    sha256=digest(video),frames=360,fullDecodeExit=0)
    (folder/'validation.json').write_text(json.dumps(evidence,indent=2))
    print(evidence)


if __name__ == '__main__':
    main()
