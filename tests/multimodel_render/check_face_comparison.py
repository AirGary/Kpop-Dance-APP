"""Verify an empty face-reconnect delta through the real camera and crop path."""
import json
from pathlib import Path
import sys

from face_comparison_baseline import END, MAPPING_SHA, START, baseline, verify_digest
from run_full_regression import OUT, RUN, command, geometry, segments
from stage_lab_analysis.detection import NormalizedBox


def samples_for(rows, assignments, anchors, member):
    samples, inferred = [], []
    for row, mapping, anchor in zip(rows, assignments, anchors, strict=True):
        box = NormalizedBox(*row['candidates'][mapping[member]]['box']) if member in mapping else None
        samples.append((row['time'], box))
        if box is not None and member not in anchor:
            inferred.append(row['time'])
    return tuple(samples), inferred


def main():
    frozen = baseline()
    replay = Path(__file__).resolve().parents[1] / 'multimodel_tracking' / 'face_gap_replay.py'
    args = [sys.executable, '-B', replay, OUT, '.local-ai/face-zoo-48b10fa']
    off = json.loads(command(args)['stdout'])
    on = json.loads(command([*args, '--enable-face-reconnect'])['stdout'])
    actual = json.loads(Path(frozen['mapping']).read_text())
    if (off['enabled'] is not False or on['enabled'] is not True
            or on['actualMappingsSha256'] != MAPPING_SHA
            or on['sourceSha256'] != actual['sourceSha256']
            or on['windowSeconds'] != [44, 56] or on['samples'] != 120):
        raise ValueError('Replay does not match the frozen comparison')
    if off['additions'] != [] or on['additions'] != []:
        raise ValueError('Nonempty delta requires a fixed candidate and separate review')
    rows_path = RUN / 'observations.json'
    original = json.loads((OUT / 'B-fixed-gap-r16.json').read_text())
    verify_digest(rows_path, original['files'][str(rows_path)])
    rows = json.loads(rows_path.read_text())
    with_face = [mapping.copy() for mapping in actual['maps']]
    result = []
    for member in frozen['members']:
        key = str(member['memberId'])
        off_input = samples_for(rows, actual['maps'], actual['anchors'], key)
        on_input = samples_for(rows, with_face, actual['anchors'], key)
        if off_input != on_input:
            raise ValueError(f'Sample mismatch for member {key}')
        off_geometry = geometry(*off_input, 5360, 2560, 1440)
        on_geometry = geometry(*on_input, 5360, 2560, 1440)
        if off_geometry != on_geometry:
            raise ValueError(f'Camera or crop mismatch for member {key}')
        fallback = segments(i for i in range(START, END) if off_geometry[1][i][0] is None)
        spans = [[s['startFrame'], s['endFrameExclusive']] for s in fallback]
        if spans != member['fallbackSpans']:
            raise ValueError(f'Frozen fallback mismatch for member {key}')
        result.append(dict(number=member['number'], equalCameraAndCropFrames=5360,
                           fallbackFrames=member['fallbackFrames'], gained=[], lost=[]))
    print(json.dumps(dict(offAdditions=0, onAdditions=0, candidateGenerated=False,
                          members=result), indent=2))


if __name__ == '__main__':
    main()
