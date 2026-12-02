"""Render the four remaining members from the frozen r16 execution mapping."""
import json
from pathlib import Path
import time

from run_full_regression import OUT, R15, RUN, SOURCE, command, digest, geometry, segments
from stage_lab_analysis.detection import NormalizedBox
from stage_lab_analysis.fancam_demo import preview_render


def main():
    output = R15 / 'five-member-full-20261125'
    target = output / 'videos'
    frozen = OUT / 'actual-mappings.json'
    assert digest(frozen) == '40e5901465f2dd85c975609b45da87f3d210344f20138b5dce8b14d14803286f'
    state = json.loads(frozen.read_text())
    b_video = OUT / 'B-fixed-gap-r16.mp4'
    b_receipt_path = b_video.with_suffix('.json')
    assert digest(b_receipt_path) == state['receiptSha256']
    b_receipt = json.loads(b_receipt_path.read_text())
    assert digest(b_video) == b_receipt['videoSha256']
    observations = RUN / 'observations.json'
    inputs = [observations, SOURCE, Path(preview_render.__file__)]
    for path in inputs:
        assert digest(path) == b_receipt['files'][str(path)], path
    rows = json.loads(observations.read_text())
    assert len(rows) == len(state['maps']) == len(state['anchors']) == 1787
    target.mkdir()
    for member in range(5):
        key = str(member)
        code = 'ABCDE'[member]
        samples = []
        inferred = []
        for row, mapping, anchor in zip(rows, state['maps'], state['anchors']):
            assert len(set(mapping.values())) == len(mapping)
            if key in mapping and key in anchor:
                assert mapping[key] == anchor[key]
            box = NormalizedBox(*row['candidates'][mapping[key]]['box']) if key in mapping else None
            samples.append((row['time'], box))
            if box is not None and key not in anchor:
                inferred.append(row['time'])
        if member == 1:
            assert inferred == b_receipt['parameters']['inferred_times']
            assert [dict(time=t, box=None if b is None else [b.x,b.y,b.width,b.height])
                    for t,b in samples] == state['samples']
        params = dict(b_receipt['parameters'], member_code=code, inferred_times=inferred)
        video = b_video if member == 1 else target / f'id-{key}-{code}.mp4'
        print(f'{code}: {"reusing" if member == 1 else "encoding"} {video}', flush=True)
        start = time.perf_counter()
        result = (b_receipt['render'] if member == 1 else
                  preview_render.render_preview(SOURCE, video, tuple(samples), **params))
        wall = None if member == 1 else time.perf_counter() - start
        decode = command(['ffmpeg', '-v', 'error', '-xerror', '-i', video, '-f', 'null', '-'])
        assert not decode['stderr']
        probe = command(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',video])
        data = json.loads(probe['stdout'])
        stream, = data['streams']
        assert (stream['codec_type'], stream['width'], stream['height'], stream['avg_frame_rate'],
                int(stream['nb_read_frames'])) == ('video', 540, 960, '30/1', 5360)
        assert abs(float(data['format']['duration'])-5360/30) < .001
        _, crops = geometry(tuple(samples), inferred, 5360, 2560, 1440)
        fallback = []
        for reason in sorted({mode for box,mode in crops if box is None}):
            fallback.extend(dict(span, technicalReason=reason, visualCause='pending visual diagnosis')
                            for span in segments([i for i,(box,mode) in enumerate(crops)
                                                  if box is None and mode == reason]))
        fallback.sort(key=lambda item: item['startFrame'])
        assert sum(span['frames'] for span in fallback) == result['fallback_frames']
        with (target / f'id-{key}-{code}.json').open('x') as f:
            json.dump(dict(id=member, code=code, video=str(video), sha256=digest(video),
                           mappingSha256=digest(frozen), mappedSamples=sum(b is not None for _,b in samples),
                           reused=member==1, renderWallSeconds=wall, parameters=params, render=result,
                           decode=decode, probe=probe, fallbackLedger=fallback), f, indent=2)
        print(f'{code}: verified 5360 frames, fallback {result["fallback_frames"]}', flush=True)
    for path in inputs:
        assert digest(path) == b_receipt['files'][str(path)], path
    assert digest(b_video) == b_receipt['videoSha256']


if __name__ == '__main__':
    main()
