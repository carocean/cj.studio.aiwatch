import unittest
from dataclasses import replace

from parking_approach_replay import (
    ParkingApproachReplay, ParkingReference, RouteSample, Trip, demo,
)


class ParkingApproachTests(unittest.TestCase):
    def setUp(self):
        self.trip = Trip("owner", "park", 8, 100)
        self.replay = ParkingApproachReplay(self.trip, [
            ParkingReference("park", "Metered curb", "metered-curb", False),
            ParkingReference("park", "Advance booking", "lot", True),
            ParkingReference("other", "Other place", "curb", False),
        ])
        self.fix = RouteSample(self.trip, 101, 470, 30, True, True)

    def test_paid_reservation_decline_retains_metered_curbs_without_availability_claim(self):
        self.assertIsNone(self.replay.preview(self.trip, 100))
        self.replay.observe(self.fix, 101)
        self.assertEqual(self.replay.preview(self.trip, 101), {
            "guidance": "check-posted-signs-and-local-conditions",
            "references": [{"label": "Metered curb", "kind": "metered-curb",
                            "availability": "unknown"}],
            "reservation": "declined",
            "wait": "unknown",
        })

    def test_uncertainty_crossing_boundary_suppresses_guidance(self):
        self.replay.observe(replace(self.fix, uncertainty_m=31), 101)
        self.assertIsNone(self.replay.preview(self.trip, 101))
        self.replay.observe(replace(self.fix, acquired_at=102), 102)
        self.assertIsNotNone(self.replay.preview(self.trip, 102))
        self.replay.observe(replace(self.fix, acquired_at=103, distance_m=800), 103)
        self.assertIsNone(self.replay.preview(self.trip, 103))

    def test_newer_loss_of_permission_clears_until_fresh_sample(self):
        self.replay.observe(self.fix, 101)
        self.replay.observe(replace(self.fix, acquired_at=102, permission=False), 102)
        self.replay.observe(self.fix, 103)
        self.assertIsNone(self.replay.preview(self.trip, 103))
        self.replay.observe(replace(self.fix, acquired_at=104), 104)
        self.assertIsNotNone(self.replay.preview(self.trip, 104))

    def test_delayed_stale_or_backwards_time_cannot_reopen_guidance(self):
        self.replay.observe(self.fix, 101)
        self.assertIsNotNone(self.replay.preview(self.trip, 106))
        self.assertIsNone(self.replay.preview(self.trip, 107))
        self.assertIsNone(self.replay.preview(self.trip, 104))
        self.replay.observe(replace(self.fix, acquired_at=102), 108)
        self.assertIsNone(self.replay.preview(self.trip, 108))

    def test_exact_trip_scope_and_retirement(self):
        for other in [replace(self.trip, owner="other"),
                      replace(self.trip, destination="other"),
                      replace(self.trip, epoch=7)]:
            self.replay.observe(replace(self.fix, trip=other), 999)
            self.assertIsNone(self.replay.preview(other, 999))
            self.assertIsNone(self.replay.preview(self.trip, 101))
            self.replay.finish(other)
        self.replay.observe(self.fix, 101)
        self.assertIsNotNone(self.replay.preview(self.trip, 101))
        self.replay.finish(self.trip)
        self.replay.observe(replace(self.fix, acquired_at=102), 102)
        self.assertIsNone(self.replay.preview(self.trip, 102))

    def test_confirmation_time_and_newer_unknown_quality(self):
        self.replay.observe(replace(self.fix, acquired_at=100), 101)
        self.replay.observe(replace(self.fix, acquired_at=102), 101)
        self.assertIsNone(self.replay.preview(self.trip, 101))
        self.replay.observe(replace(self.fix, uncertainty_m=-1, acquired_at=102), 102)
        self.assertIsNone(self.replay.preview(self.trip, 102))
        self.replay.observe(replace(self.fix, acquired_at=103), 103)
        self.assertIsNotNone(self.replay.preview(self.trip, 103))
        self.replay.observe(replace(self.fix, acquired_at=104, distance_m=float("inf")), 104)
        self.assertIsNone(self.replay.preview(self.trip, 104))

    def test_near_but_no_longer_approaching_is_not_guidance(self):
        self.replay.observe(self.fix, 101)
        self.assertIsNotNone(self.replay.preview(self.trip, 101))
        self.replay.observe(replace(self.fix, acquired_at=102, approaching=False), 102)
        self.assertIsNone(self.replay.preview(self.trip, 102))
        self.replay.observe(replace(self.fix, acquired_at=103, approaching=None), 103)
        self.assertIsNone(self.replay.preview(self.trip, 103))

    def test_demo_remote_silent_and_approach_nonbinding(self):
        self.assertIsNone(demo())
        self.assertEqual(demo(True)["wait"], "unknown")

    def test_no_catalogue_match_does_not_invent_an_option(self):
        replay = ParkingApproachReplay(self.trip, [])
        replay.observe(self.fix, 101)
        self.assertEqual(replay.preview(self.trip, 101)["references"], [])


if __name__ == "__main__":
    unittest.main()
