import json
from pathlib import Path
import subprocess
import sys
import unittest

from parking_approach_replay import ParkingReference
from parking_plan_handoff import ParkingPlanHandoff, ParkingProposal


class ParkingPlanHandoffTests(unittest.TestCase):
    def setUp(self):
        self.host = ParkingPlanHandoff("owner", (
            ParkingReference("park", "Curb", "metered-curb", False),
            ParkingReference("park", "Booked-only", "lot", True),
            ParkingReference("other", "Other lot", "lot", False),
        ))
        self.proposal = self.host.offer("owner", "vehicle-a", "park", 10)

    def test_decline_is_not_acceptance_and_predecision_sample_is_not_retained(self):
        h, p = self.host, self.proposal
        self.assertFalse(h.accept_guidance("owner", p, 11))
        self.assertTrue(h.decline_reservation("owner", p, 12))
        self.assertFalse(h.observe("owner", p, 13, 13, 450, 20, True, True))
        self.assertIsNone(h.preview("owner", p, 13))
        self.assertTrue(h.accept_guidance("owner", p, 14))
        self.assertFalse(h.observe("owner", p, 13, 15, 450, 20, True, True))
        self.assertIsNone(h.preview("owner", p, 15))
        self.assertTrue(h.observe("owner", p, 16, 16, 450, 20, True, True))
        result = h.preview("owner", p, 17)
        self.assertEqual(result["references"], [
            {"label": "Curb", "kind": "metered-curb", "availability": "unknown"}
        ])
        self.assertEqual(result["wait"], "unknown")
        self.assertIsNone(h.preview("owner", p, 22))

    def test_copied_old_and_foreign_proposals_cannot_drive_replacement(self):
        h, old = self.host, self.proposal
        self.assertTrue(h.decline_reservation("owner", old, 11))
        self.assertTrue(h.accept_guidance("owner", old, 12))
        current = h.offer("owner", "vehicle-b", "park", 13)
        forged = ParkingProposal(current.vehicle, current.destination)
        self.assertFalse(h.decline_reservation("owner", old, 1000))
        self.assertFalse(h.decline_reservation("owner", forged, 1000))
        self.assertFalse(h.decline_reservation("other", current, 1000))
        self.assertTrue(h.decline_reservation("owner", current, 14))
        self.assertTrue(h.accept_guidance("owner", current, 15))
        self.assertFalse(h.observe("owner", old, 16, 16, 450, 20, True, True))
        self.assertIsNone(h.preview("owner", current, 16))

    def test_duplicate_decisions_do_not_recreate_or_clear_the_scope(self):
        h, p = self.host, self.proposal
        self.assertTrue(h.decline_reservation("owner", p, 11))
        self.assertTrue(h.accept_guidance("owner", p, 12))
        self.assertTrue(h.observe("owner", p, 13, 13, 450, 20, True, True))
        self.assertFalse(h.decline_reservation("owner", p, 14))
        self.assertFalse(h.accept_guidance("owner", p, 14))
        self.assertIsNotNone(h.preview("owner", p, 14))
        self.assertTrue(h.observe("owner", p, 15, 15, 450, 20, False, True))
        self.assertIsNone(h.preview("owner", p, 15))

    def test_cli_only_explicit_guidance_produces_reference(self):
        script = Path(__file__).with_name("parking_plan_handoff.py")
        for flags in ([], ["--decline"], ["--accept-guidance"]):
            self.assertIsNone(json.loads(subprocess.check_output(
                [sys.executable, "-B", str(script), *flags], text=True
            )))
        result = json.loads(subprocess.check_output(
            [sys.executable, "-B", str(script), "--decline", "--accept-guidance"],
            text=True,
        ))
        self.assertEqual(result["reservation"], "declined")
        self.assertEqual(len(result["references"]), 1)


if __name__ == "__main__":
    unittest.main()
