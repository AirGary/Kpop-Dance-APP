import unittest

from face_gap_replay import FIRST_LOCAL_TRIAL, replay
from local_face_reconnect import propose


class LocalReconnectTests(unittest.TestCase):
    def setUp(self):
        # Use a different member and range to exercise the reusable gate.
        self.scope = ("3", 8, 11)
        self.frames = [{"sample": i, "time": i / 10, "mapping": {}, "anchors": {},
                        "candidates": [{"box": [.1, .1, .2, .5]}, {"box": [.7, .1, .2, .5]}],
                        "faceAudit": [("unique", [0])], "votes": {0: "3"}} for i in range(8, 12)]

    def decide(self, distance=.2):
        return propose(self.scope, self.frames, lambda *args: distance)

    def assert_rejected(self, reason):
        result = self.decide()
        self.assertEqual(result["reason"], reason)
        self.assertEqual(result["additions"], [])

    def test_default_off_reads_no_inputs(self):
        self.assertEqual(replay(None, None, 44, 56, local_scope=FIRST_LOCAL_TRIAL),
                         {"enabled": False, "additions": []})

    def test_live_trial_refuses_other_scope(self):
        with self.assertRaisesRegex(ValueError, "530"):
            replay(None, None, 44, 56, enabled=True, local_scope=self.scope)

    def test_four_direct_points_and_no_global_track(self):
        result = self.decide()
        self.assertEqual(result["decision"], "candidate")
        self.assertEqual([(p["sample"], p["member"], p["candidate"]) for p in result["additions"]],
                         [(i, "3", 0) for i in range(8, 12)])
        self.assertTrue(all(set(p) == {"sample", "time", "member", "candidate"} for p in result["additions"]))

    def test_wrong_face(self):
        self.frames[2]["votes"] = {0: "4"}
        self.assert_rejected("missing_face_vote")

    def test_face_ambiguity(self):
        self.frames[1]["faceAudit"].append(("ambiguous", [0, 1]))
        self.assert_rejected("face_body_ambiguity")

    def test_parallel_identity(self):
        self.frames[1]["votes"][1] = "3"
        self.assert_rejected("parallel_identity_competition")

    def test_occupied_candidate_and_member(self):
        for key, occupied in (("mapping", {"4": 0}), ("anchors", {"3": 1})):
            with self.subTest(key=key):
                self.frames[0][key] = occupied
                self.assert_rejected("frozen_occupancy")
                self.frames[0][key] = {}

    def test_out_of_scope(self):
        self.frames.append(dict(self.frames[-1], sample=12))
        self.assert_rejected("out_of_scope_or_nonconsecutive")

    def test_nonconsecutive(self):
        self.frames.pop(1)
        self.assert_rejected("out_of_scope_or_nonconsecutive")

    def test_body_link_ambiguity(self):
        self.frames[2]["candidates"][1] = self.frames[2]["candidates"][0]
        self.assert_rejected("body_track_ambiguity")

    def test_body_distance(self):
        result = self.decide(.42001)
        self.assertEqual(result["reason"], "insufficient_local_body_support")
        self.assertEqual(result["additions"], [])


if __name__ == "__main__":
    unittest.main()
