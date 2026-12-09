"""Render a source-synchronized comparison from fresh Trophy member samples."""
import argparse
import json
import math
from pathlib import Path
import subprocess

import cv2
import numpy as np

from preview_b_pullback import viewport
from run_full_regression import NormalizedBox, command, digest, geometry
from stage_lab_analysis.fancam_demo.preview_render import _letterbox


def render(source, records, inferred, start, end, member, folder):
    capture = cv2.VideoCapture(str(source))
    rate = capture.get(cv2.CAP_PROP_FPS)
    w,h = (int(capture.get(prop)) for prop in (3,4))
    sample_boxes = tuple((t, NormalizedBox(*b) if b is not None else None) for t,b in records)
    stop = round(end*30)
    begin = round(start*30)
    _, crops = geometry(sample_boxes,inferred,stop+15,w,h)
    folder.mkdir(parents=True,exist_ok=False)
    video = folder/'Trophy-original-and-follow.mp4'
    argv = ['ffmpeg','-v','error','-n','-f','rawvideo','-pixel_format','bgr24',
            '-video_size','1390x1000','-framerate','30','-i','pipe:0','-ss',str(begin/30),
            '-i',source,'-map','0:v','-map','1:a:0','-c:v','libx264','-preset','veryfast',
            '-crf','18','-pix_fmt','yuv420p','-c:a','aac','-t',str((stop-begin)/30),
            '-movflags','+faststart',video]
    process = subprocess.Popen(['rtk','proxy',*map(str,argv)],stdin=subprocess.PIPE)
    source_index = math.floor(begin/30*rate+1e-7)
    assert capture.set(cv2.CAP_PROP_POS_FRAMES,source_index)
    last = source_index-1
    counts = dict(focused=0,pullback=0,stage=0)
    last_focus = None
    image = None
    for i in range(begin):
        if crops[i][0] is not None:
            last_focus = i
    for i in range(begin,stop):
        index = math.floor(i/30*rate+1e-7)
        while last < index:
            assert capture.grab()
            last += 1
            if last == index:
                ok,image = capture.retrieve()
                assert ok
        bounds = crops[i][0]
        if bounds is not None:
            last_focus = i
            counts['focused'] += 1
        elif last_focus is not None and i-last_focus < 15:
            bounds = viewport(crops[last_focus][0],(0,0,w,h),i-last_focus)
            counts['pullback'] += 1
        else:
            bounds = (0,0,w,h)
            counts['stage'] += 1
        x,y,r,b = bounds
        canvas = np.zeros((1000,1390,3),np.uint8)
        canvas[280:760,:850] = cv2.resize(image,(850,480))
        canvas[40:,850:] = _letterbox(image[y:b,x:r],540,960)
        cv2.putText(canvas,f'TROPHY  /  ORIGINAL     {i/30:.2f} s',(15,28),0,.72,(255,255,255),2)
        cv2.putText(canvas,f'MEMBER {member}  /  FOLLOW',(865,28),0,.72,(255,255,255),2)
        process.stdin.write(canvas.tobytes())
    process.stdin.close()
    assert process.wait()==0
    capture.release()
    assert command(['ffmpeg','-v','error','-xerror','-i',video,'-f','null','-'])['stderr']==''
    probe=json.loads(command(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',video])['stdout'])
    v,a=probe['streams']
    assert int(v['nb_read_frames'])==stop-begin and v['avg_frame_rate']=='30/1'
    assert a['codec_type']=='audio' and abs(float(a['duration'])-(stop-begin)/30)<.05
    return dict(sourceSha256=digest(source),videoSha256=digest(video),member=member,
                startFrame=begin,endFrameExclusive=stop,counts=counts,probe=probe,decodeExit=0)
