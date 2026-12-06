import unittest
from air_conditioner_replay import Observation, Replay, Rule


class DepartureTests(unittest.TestCase):
    def setUp(self):
        self.replay = Replay(Rule("ac1", "remember"))
        self.replay.confirm(-1)

    def report(self, at, relation="outside", *, received=None, appliance="ac1"):
        return self.replay.observe(Observation(
            appliance, at, at if received is None else received, relation,
        ))

    def test_departure_once_and_new_inside_can_rearm(self):
        self.assertIsNone(self.report(0, "inside"))
        self.assertIsNone(self.report(1))
        self.assertEqual(self.report(5), {
            "action": "request_spoken_reminder", "appliance": "ac1",
            "message": "remember", "observed_at": 5,
        })
        self.assertIsNone(self.report(5))
        self.assertIsNone(self.report(3))
        self.assertIsNone(self.report(6))
        self.assertIsNone(self.report(7, "inside"))
        self.assertIsNone(self.report(8))
        self.assertEqual(self.report(12)["action"], "request_spoken_reminder")

    def test_silence_and_unknown_are_not_exit(self):
        self.report(0, "inside")
        self.report(1)
        self.report(2, "unknown")
        self.assertIsNone(self.report(5))
        self.assertIsNone(self.report(9))
        self.report(10, "inside")
        self.report(11)
        self.assertIsNone(self.report(18))
        self.assertIsNone(self.report(22))

    def test_short_outside_does_not_accumulate(self):
        self.report(0, "inside")
        self.report(1)
        self.report(3, "inside")
        self.assertIsNone(self.report(5))
        self.assertIsNone(self.report(8))

    def test_stale_and_out_of_order_observations_do_not_confirm(self):
        self.report(0, "inside")
        self.report(1)
        self.assertIsNone(self.report(5, received=10))
        self.assertIsNone(self.report(4))
        self.assertIsNone(self.report(6))
        self.assertIsNone(self.report(10))

    def test_wrong_appliance_cannot_complete_or_disarm(self):
        self.report(0, "inside")
        self.report(1)
        self.assertIsNone(self.report(5, appliance="ac2"))
        self.assertEqual(self.report(5)["appliance"], "ac1")

    def test_cancel_discards_partial_departure(self):
        self.report(0, "inside")
        self.report(1)
        self.replay.cancel()
        self.assertIsNone(self.report(5))
        self.replay.confirm(5)
        self.assertIsNone(self.report(6))
        self.assertIsNone(self.report(10))

    def test_delayed_inside_from_before_reconfirmation_cannot_arm(self):
        self.replay.cancel()
        self.replay.confirm(5)
        self.assertIsNone(self.report(3, "inside", received=5))
        self.assertIsNone(self.report(6))
        self.assertIsNone(self.report(10))
        self.assertIsNone(self.report(11, "inside"))
        self.assertIsNone(self.report(12))
        self.assertEqual(self.report(16)["action"], "request_spoken_reminder")
        self.assertIsNone(self.report(17))

    def test_same_tick_is_not_proof_of_post_confirmation_acquisition(self):
        self.replay = Replay(Rule("ac1", "remember"))
        self.replay.confirm(5)
        self.assertIsNone(self.report(5, "inside", received=6))
        self.assertIsNone(self.report(6))
        self.assertIsNone(self.report(10))

    def test_older_confirmation_cannot_reopen_cancelled_window(self):
        self.replay = Replay(Rule("ac1", "remember"))
        self.replay.confirm(5)
        self.replay.cancel()
        for at in (4, 5):
            with self.assertRaisesRegex(ValueError, "must advance"):
                self.replay.confirm(at)
        self.assertIsNone(self.report(6, "inside"))
        self.assertIsNone(self.report(7))
        self.assertIsNone(self.report(11))

    def test_proposal_without_confirmation_is_inert(self):
        self.replay = Replay(Rule("ac1", "remember"))
        self.assertIsNone(self.report(0, "inside"))
        self.assertIsNone(self.report(1))
        self.assertIsNone(self.report(5))


if __name__ == "__main__":
    unittest.main()
