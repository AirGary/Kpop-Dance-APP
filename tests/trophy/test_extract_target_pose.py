"""Pick/anchor logic and an end-to-end run with fake models on a synthetic clip."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('extract', ROOT / 'scripts/trophy/extract_target_pose.py')
extract = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extract)


class Box:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.width, self.height = x, y, w, h


class Det:
    def __init__(self, box, conf):
        self.box, self.confidence = box, conf


class Kp:
    def __init__(self, x, y, c):
        self.x, self.y, self.confidence = x, y, c


class FakeDetector:
    def detect(self, frame):
        return (Det(Box(.1, .2, .1, .6), .9), Det(Box(.5, .2, .1, .6), .8))


class FakePose:
    def estimate(self, frame, box, t):
        class P:
            keypoints = tuple(Kp(box[0] + box[2] / 2, box[1] + i / 200, .9) for i in range(133))
        return P()


class PickTests(unittest.TestCase):
    def test_anchor_interpolates_and_scales(self):
        self.assertAlmostEqual(extract.anchor_x([0, 2], [100, 200], 1, 1.5), 225)
        self.assertEqual(extract.anchor_x([0, 2], [100, 200], 9, 2), 400)

    def test_prefers_box_containing_anchor(self):
        boxes = [[0, 0, 100, 300], [150, 0, 260, 300]]
        self.assertEqual(extract.pick(boxes, 170, 1000), 1)
        self.assertIsNone(extract.pick([], 170, 1000))

    def test_previous_overlap_breaks_near_ties(self):
        boxes = [[100, 0, 200, 300], [110, 0, 210, 300]]
        self.assertEqual(extract.pick(boxes, 160, 1000, previous=[100, 0, 200, 300]), 0)

    def test_rejects_unordered_anchors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'a.csv'
            path.write_text('seconds,x\n1,10\n1,20\n')
            with self.assertRaises(ValueError):
                extract.load_anchors(path)


class EndToEndTests(unittest.TestCase):
    def test_fake_models_on_synthetic_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            video = tmp / 'clip.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=1276x720:r=24:d=1',
                            '-c:v', 'libx264', '-preset', 'ultrafast', str(video)], check=True)
            anchors = tmp / 'a.csv'
            anchors.write_text('seconds,x\n0,470\n1,470\n')  # 470*1.5 = 706 px, inside the second fake box
            output = tmp / 'out.json'
            argv = ['x', '--source', str(video), '--anchors', str(anchors), '--output', str(output)]
            with patch.object(extract, '_models', lambda: (FakeDetector(), FakePose())), patch.object(sys, 'argv', argv):
                extract.main()
            report = json.loads(output.read_text())
            self.assertEqual(report['source']['frames'], 24)
            self.assertEqual(len(report['frames']), 12)
            self.assertTrue(all(f['pick'] == 1 for f in report['frames']))
            self.assertEqual(len(report['frames'][0]['pose']), 23)
            with patch.object(sys, 'argv', argv), self.assertRaises(SystemExit):
                extract.main()


if __name__ == '__main__':
    unittest.main()
