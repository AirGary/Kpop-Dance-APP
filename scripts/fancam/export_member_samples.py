"""Export one member's per-sample boxes from the frozen five-member r16 mapping.

Same format as `edgetam_preview_cli --samples-json`, so the result can drive the
v3 framing (scripts/trophy/render_v3.py) without EdgeTAM. Read-only on the frozen data.

  PYTHONPATH=backend/workers/analysis python scripts/fancam/export_member_samples.py --member A --output member-A-samples.json
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tests'))
import local_paths  # noqa: E402

RUN = local_paths.EXP_ROOT / 'new-baseline-20261104-run1'
MAPPINGS = local_paths.RENDER_R15 / 'full-regression-r16' / 'actual-mappings.json'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--member', required=True, choices=tuple('ABCDE'))
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    key = str('ABCDE'.index(args.member))
    rows = json.loads((RUN / 'observations.json').read_text())
    state = json.loads(MAPPINGS.read_text())
    samples, inferred = [], []
    for row, mapping, anchor in zip(rows, state['maps'], state['anchors']):
        box = row['candidates'][mapping[key]]['box'] if key in mapping else None
        samples.append([row['time'], box])
        if box is not None and key not in anchor:
            inferred.append(row['time'])
    with args.output.open('x') as handle:
        json.dump({'member': args.member, 'source': 'frozen r16 mapping', 'samples': samples,
                   'inferredTimes': inferred}, handle)
    print(f'{args.member}: {sum(b is not None for _, b in samples)}/{len(samples)} samples mapped')


if __name__ == '__main__':
    main()
