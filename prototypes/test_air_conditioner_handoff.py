import json
from pathlib import Path
import subprocess
import sys
import unittest


SCRIPT = Path(__file__).with_name("air_conditioner_handoff.py")


class DepartureHandoffTests(unittest.TestCase):
    def cli(self, *args):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args],
            check=True, capture_output=True, encoding="utf-8",
        )
        result = json.loads(result.stdout)
        self.assertEqual(result["appliance_commands"], [])
        self.assertEqual(result["transitions"][0], {
            "action": "deferred_shutoff_not_available", "appliance": "demo-ac",
            "reason": "local_only_outside_sensing_range",
        })
        return result

    def test_shutoff_request_alone_does_not_arm_reminder(self):
        result = self.cli()
        self.assertEqual(len(result["transitions"]), 1)
        self.assertTrue(all(row["request"] is None for row in result["replay"]))

    def test_request_creates_a_proposal_but_no_speech(self):
        result = self.cli("--request-reminder")
        proposal = result["transitions"][1]
        self.assertEqual(proposal["action"], "propose_reminder_rule")
        self.assertEqual(proposal["rule"], {
            "appliance": "demo-ac", "message": "离开空调感应范围了，记得关空调。",
            "trigger": "confirmed_departure", "frequency": "once_per_departure",
        })
        self.assertTrue(all(row["request"] is None for row in result["replay"]))

    def test_confirm_without_a_request_is_rejected(self):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--confirm-reminder"],
            capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("requires --request-reminder", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_withdrawing_a_proposal_leaves_all_departures_silent(self):
        result = self.cli("--request-reminder", "--withdraw-reminder")
        self.assertEqual([row["action"] for row in result["transitions"]], [
            "deferred_shutoff_not_available", "propose_reminder_rule",
            "withdraw_reminder_proposal",
        ])
        self.assertTrue(all(row["request"] is None for row in result["replay"]))
        # Same inputs are known to trigger when consent is explicit.
        confirmed = self.cli("--request-reminder", "--confirm-reminder")
        self.assertEqual(
            [row["observation"] for row in confirmed["replay"]],
            [row["observation"] for row in result["replay"]],
        )
        self.assertEqual(sum(row["request"] is not None for row in confirmed["replay"]), 1)

    def test_invalid_withdrawal_or_confirming_a_withdrawn_proposal_is_rejected(self):
        for args, reason in [
            (["--withdraw-reminder"], "requires --request-reminder"),
            (["--request-reminder", "--withdraw-reminder", "--confirm-reminder"],
             "cannot confirm a withdrawn reminder"),
        ]:
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, "-B", str(SCRIPT), *args],
                    capture_output=True, encoding="utf-8",
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(reason, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_unknown_range_is_not_exit_confirmation_and_valid_exit_emits_once(self):
        result = self.cli("--request-reminder", "--confirm-reminder")
        self.assertEqual(result["transitions"][2]["action"], "confirm_reminder_rule")
        self.assertEqual([row["request"] for row in result["replay"] if row["request"]], [{
            "action": "request_spoken_reminder", "appliance": "demo-ac",
            "message": "离开空调感应范围了，记得关空调。", "observed_at": 16,
        }])


if __name__ == "__main__":
    unittest.main()
