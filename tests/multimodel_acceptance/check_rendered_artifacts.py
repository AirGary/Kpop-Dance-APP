"""Read-only verification of real r15 artifacts and recorded decoder evidence."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
import local_paths  # noqa: E402
import hashlib
import json
from pathlib import Path

ROOT = local_paths.RENDER_R15


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


receipt = json.loads((ROOT / 'receipt.json').read_text())
validation = json.loads((ROOT / 'validation.json').read_text())
prepared = json.loads(Path('tests/multimodel_acceptance/preparation-review-final.json').read_text())
assert digest(ROOT / 'receipt.json') == validation['receiptSha256'] == '9e1e449ee0cd34b4b840e2198d8c6ab1a7776544d07d939a93dcc6238e04ed46'
assert digest(ROOT / 'validation.json') == '2f324e83222d88a6179d0cc236cdc77c228a450991df1fe30c9d46f72c927639'
assert len(receipt['files']) == validation['inputHashesVerified'] == 133
assert receipt['files'] == prepared['files']
assert receipt['parameters'] == prepared['parameters']
assert receipt['comparison'] == prepared['comparison']
assert receipt['rendered'] is True
for name, expected in receipt['files'].items():
    assert digest(Path(name)) == expected, name
results = {}
for name, entry in receipt['variants'].items():
    path = ROOT / f'{name}.mp4'
    v = validation['variants'][name]
    actual = digest(path)
    assert actual == entry['videoSha256'] == v['videoSha256']
    assert v['decodeExit'] == v['probeExit'] == 0 and v['decodeStderr'] == ''
    assert v['decodeCommand'] == ['rtk', 'proxy', 'ffmpeg', '-v', 'error', '-i', str(path), '-f', 'null', '-']
    assert v['probeCommand'] == ['rtk', 'proxy', 'ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', str(path)]
    streams = v['probe']['streams']
    assert len(streams) == 1 and streams[0]['codec_type'] == 'video'
    stream = streams[0]
    assert (stream['width'], stream['height'], stream['avg_frame_rate'], stream['nb_read_frames']) == (540, 960, '30/1', '1140')
    assert float(stream['duration']) == 38 and int(v['probe']['format']['size']) == path.stat().st_size
    r = entry['render']
    assert (r['frame_count'], r['duration'], r['fps'], r['width'], r['height'], r['has_audio']) == (1140, 38, 30, 540, 960, False)
    assert r['observed_frames'] + r['bridged_frames'] == r['focused_frames']
    assert r['focused_frames'] + r['fallback_frames'] == 1140
    assert sum(r['framing_counts'].values()) == 1140
    for key in ('inferredB', 'samplesB', 'inferred_times'):
        assert entry[key] == prepared['variants'][name][key]
    results[name] = dict(sha256=actual, fallback_frames=r['fallback_frames'],
                         fallback_seconds=r['fallback_frames']/30, focused_frames=r['focused_frames'])
assert len({results[n]['sha256'] for n in ('cbiou', 'sam', 'combined')}) == 1
assert receipt['variants']['cbiou']['render'] == receipt['variants']['sam']['render'] == receipt['variants']['combined']['render']
delta = results['baseline']['fallback_frames'] - results['combined']['fallback_frames']
assert delta == 168
print(json.dumps(dict(status='PASS', inputs_verified=133, media_verified=4,
                      decoder_commands_reviewed=8, decoder_commands_rerun=0,
                      variants=results, interval='0–38s', fallback_reduction_frames=delta,
                      fallback_reduction_seconds=delta/30,
                      identity_correct_seconds='NOT HUMAN VALIDATED'), indent=2))
