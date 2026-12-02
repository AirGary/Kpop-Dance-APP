"""Read-only manifest for the frozen 44–56 second face-assist comparison."""
import json
from pathlib import Path

from run_full_regression import OUT, R15, digest


START, END, FPS = 1320, 1680, 30
MAPPING_SHA = '40e5901465f2dd85c975609b45da87f3d210344f20138b5dce8b14d14803286f'
RECEIPT_SHAS = (
    'ccaf25d23b9977e3761701bd8a62e6603aefa4b90b5f529384d81607514093ac',
    '6c434816fcc6dd5fd7a4b03e46bc0359bbc3c7d7bea1f9e23045007284db3525',
    '65dca8c9c25301518c1af5add51e0cc91bf7f978bb58f36fcf31b0a42729ed53',
    '1f0ca6cb03d632a3b7f877a81ba8a37d33d43132922e09fdac210c20417dfc3b',
    'b989c77090551303d8a63c1bc6b3e4e36e105fbbdcd34677570097a5b0d24675',
)


def verify_digest(path, expected):
    if digest(path) != expected:
        raise ValueError(f'Frozen input hash mismatch: {path}')


def baseline():
    mapping = OUT / 'actual-mappings.json'
    verify_digest(mapping, MAPPING_SHA)
    folder = R15 / 'five-member-full-20261125' / 'videos'
    members = []
    for member_id, (code, receipt_sha) in enumerate(zip('ABCDE', RECEIPT_SHAS, strict=True)):
        path = folder / f'id-{member_id}-{code}.json'
        verify_digest(path, receipt_sha)
        receipt = json.loads(path.read_text())
        video = Path(receipt['video'])
        verify_digest(video, receipt['sha256'])
        if receipt['id'] != member_id or receipt['mappingSha256'] != MAPPING_SHA:
            raise ValueError(f'Unexpected baseline mapping: {path}')
        spans = []
        for span in receipt['fallbackLedger']:
            start = max(START, span['startFrame'])
            end = min(END, span['endFrameExclusive'])
            if start < end:
                spans.append([start, end])
        count = sum(end - start for start, end in spans)
        members.append(dict(number=member_id + 1, memberId=member_id, code=code,
                            video=str(video), videoSha256=receipt['sha256'], receipt=str(path),
                            receiptSha256=receipt_sha, fallbackSpans=spans,
                            fallbackFrames=count, fallbackSeconds=count / FPS))
    return dict(windowFrames=[START, END], fps=FPS, mapping=str(mapping),
                mappingSha256=MAPPING_SHA, members=members)


if __name__ == '__main__':
    print(json.dumps(baseline(), indent=2))
