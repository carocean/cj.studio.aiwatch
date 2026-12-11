import json
from pathlib import Path
import subprocess
import sys
import unittest

from restaurant_rating_replay import RatingOffer, RatingReplay


class RatingReplayTest(unittest.TestCase):
    scope = {"owner": "demo-diner", "restaurant": "demo-restaurant"}

    def setUp(self):
        self.replay = RatingReplay(**self.scope)

    def test_dismissal_retires_the_held_offer(self):
        offer = self.replay.propose(**self.scope, score=2)
        card = self.replay.preview(**self.scope, offer=offer)
        self.assertEqual(card, {"event": "restaurant_rating_held",
                                "restaurant": "demo-restaurant", "score": 2, "out_of": 5})
        self.assertTrue(self.replay.dismiss(**self.scope, offer=offer))
        self.assertIsNone(self.replay.preview(**self.scope, offer=offer))
        self.assertFalse(self.replay.dismiss(**self.scope, offer=offer))

    def test_foreign_same_score_or_stale_offer_cannot_be_used(self):
        old = self.replay.propose(**self.scope, score=2)
        current = self.replay.propose(**self.scope, score=2)
        for wrong in (old, RatingOffer(2)):
            self.assertIsNone(self.replay.preview(**self.scope, offer=wrong))
            self.assertFalse(self.replay.dismiss(**self.scope, offer=wrong))
        for field in self.scope:
            foreign = {**self.scope, field: "foreign"}
            self.assertIsNone(self.replay.propose(**foreign, score=2))
            self.assertFalse(self.replay.dismiss(**foreign, offer=current))
            self.assertIsNone(self.replay.preview(**foreign, offer=current))
        self.assertEqual(self.replay.preview(**self.scope, offer=current)["score"], 2)

    def test_invalid_scores_leave_current_offer_unchanged(self):
        current = self.replay.propose(**self.scope, score=5)
        for score in (False, 0, 6, 2.0, "2"):
            self.assertIsNone(self.replay.propose(**self.scope, score=score))
        self.assertEqual(self.replay.preview(**self.scope, offer=current)["score"], 5)

    def test_cli_dismissal_has_only_local_projection(self):
        path = Path(__file__).with_name("restaurant_rating_replay.py")

        def replay(*options):
            return subprocess.run([sys.executable, str(path), *options],
                                  capture_output=True, text=True)

        self.assertEqual(replay().stdout, "")
        result = replay("--offer", "--dismiss")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([json.loads(line) for line in result.stdout.splitlines()],
                         [{"event": "restaurant_rating_held", "restaurant": "demo-restaurant",
                           "score": 2, "out_of": 5}, {"event": "restaurant_rating_dismissed"}])
        for flags in (("--dismiss",), ("--offer", "--publish")):
            invalid = replay(*flags)
            self.assertEqual(invalid.returncode, 2)
            self.assertEqual(invalid.stdout, "")


if __name__ == "__main__":
    unittest.main()
