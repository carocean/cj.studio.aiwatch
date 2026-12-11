import unittest

from perception_pair_replay import Cue, Pair, PerceptionPairReplay, Session


def sight(tick, sequence=0):
    return Cue("fixture-sight", sequence, tick, "bright-shape")


def hearing(tick, sequence=0):
    return Cue("fixture-hearing", sequence, tick, "short-tone")


class PerceptionPairTests(unittest.TestCase):
    def setUp(self):
        self.replay = PerceptionPairReplay()
        self.session = self.replay.open("fixture-stand-in", 10)

    def test_two_current_sources_preserve_separate_provenance(self):
        self.assertTrue(self.replay.add(self.session, hearing(12), 12))
        self.assertIsNone(self.replay.read(self.session, 12))
        self.assertTrue(self.replay.add(self.session, sight(10), 13))
        self.assertEqual(
            self.replay.read(self.session, 15),
            Pair("fixture-stand-in", sight(10), hearing(12), 2),
        )
        self.assertIsNone(self.replay.read(self.session, 16))
        self.assertIsNone(self.replay.read(self.session, 15))

    def test_latest_sight_can_disarm_without_searching_history(self):
        self.replay.add(self.session, sight(10), 10)
        self.replay.add(self.session, hearing(11), 11)
        self.assertIsNotNone(self.replay.read(self.session, 11))
        self.assertTrue(self.replay.add(self.session, sight(14, 1), 14))
        self.assertIsNone(self.replay.read(self.session, 14))
        self.assertTrue(self.replay.add(self.session, hearing(14, 1), 14))
        self.assertEqual(self.replay.read(self.session, 14).skew, 0)

    def test_duplicate_conflicting_and_older_updates_are_ignored(self):
        self.assertTrue(self.replay.add(self.session, sight(12, 2), 12))
        self.assertFalse(self.replay.add(self.session, sight(13, 2), 13))
        self.assertFalse(self.replay.add(self.session, sight(13, 1), 13))
        self.assertFalse(self.replay.add(self.session, sight(11, 3), 13))
        self.assertTrue(self.replay.add(self.session, hearing(13), 13))
        self.assertEqual(self.replay.read(self.session, 13).sight, sight(12, 2))

    def test_stale_and_impossible_or_nonsynthetic_inputs(self):
        self.assertFalse(self.replay.add(self.session, sight(14), 13))
        self.assertFalse(self.replay.add(self.session, sight(9), 13))
        self.assertFalse(self.replay.add(self.session, sight(11, True), 13))
        for item in (Cue("camera", 0, 11, "bright-shape"),
                     Cue("fixture-hearing", 0, 11, "bright-shape"),
                     Cue("fixture-sight", 0, 11, b"pixels")):
            self.assertFalse(self.replay.add(self.session, item, 13))
        self.assertTrue(self.replay.add(self.session, sight(11), 18))
        self.assertTrue(self.replay.add(self.session, hearing(18), 18))
        self.assertIsNone(self.replay.read(self.session, 18))

    def test_identical_reopen_and_closure_do_not_reuse_cues(self):
        self.replay.add(self.session, sight(10), 10)
        self.replay.add(self.session, hearing(10), 10)
        self.assertIsNotNone(self.replay.read(self.session, 10))
        current = self.replay.open("fixture-stand-in", 10)
        self.assertFalse(self.replay.add(self.session, sight(10), 10))
        self.assertFalse(self.replay.close(Session("fixture-stand-in", 10)))
        self.assertIsNone(self.replay.read(current, 10))
        self.assertTrue(self.replay.add(current, sight(10), 10))
        self.assertTrue(self.replay.close(current))
        self.assertIsNone(self.replay.read(current, 10))
        self.assertFalse(self.replay.add(current, hearing(10), 10))
