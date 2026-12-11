import json
from pathlib import Path
import subprocess
import sys
import unittest

from vehicle_status_replay import Selection, VehicleStatusReplay


class VehicleStatusTest(unittest.TestCase):
    def test_explicit_readout_never_guesses_state(self):
        replay = VehicleStatusReplay()
        scope = replay.select("fixture-a", 100)
        self.assertEqual(replay.read(scope, 100)["status"], "unavailable")
        self.assertTrue(replay.observe(scope, 101, 101, True, "warming"))
        self.assertEqual(replay.read(scope, 106),
                         {"vehicle": "fixture-a", "status": "warming", "simulated": True})
        self.assertEqual(replay.read(scope, 107)["status"], "unavailable")
        self.assertIsNone(replay.read(scope, 106))

    def test_disconnect_reselect_and_close_do_not_restore_status(self):
        replay = VehicleStatusReplay()
        first = replay.select("fixture-a", 100)
        self.assertTrue(replay.observe(first, 101, 101, True, "warming"))
        self.assertTrue(replay.observe(first, 103, 103, False, "warming"))
        self.assertFalse(replay.observe(first, 102, 103, True, "warming"))
        self.assertEqual(replay.read(first, 103)["status"], "unavailable")
        second = replay.select("fixture-a", 103)
        self.assertFalse(replay.observe(first, 104, 104, True, "warming"))
        self.assertFalse(replay.close(first))
        self.assertTrue(replay.observe(second, 104, 104, True, "stopped"))
        self.assertEqual(replay.read(second, 104)["status"], "stopped")
        self.assertTrue(replay.close(second))
        self.assertIsNone(replay.read(second, 105))

    def test_matching_fields_do_not_confer_selection(self):
        replay = VehicleStatusReplay()
        selected = replay.select("fixture-a", 100)
        foreign = VehicleStatusReplay().select("fixture-a", 100)
        for wrong in (foreign, Selection("fixture-a", 100)):
            self.assertFalse(replay.observe(wrong, 101, 101, True, "warming"))
            self.assertIsNone(replay.read(wrong, 101))
        self.assertFalse(replay.observe(selected, 105, 104, True, "warming"))
        self.assertTrue(replay.observe(selected, 104, 104, True, "unknown"))
        self.assertEqual(replay.read(selected, 104)["status"], "unavailable")

    def test_same_capture_conflict_retires_state_until_newer_observation(self):
        for reachable, status in ((False, "warming"), (True, "stopped")):
            with self.subTest(reachable=reachable, status=status):
                replay = VehicleStatusReplay()
                selected = replay.select("fixture", 100)
                self.assertTrue(replay.observe(selected, 101, 101, True, "warming"))
                self.assertFalse(replay.observe(selected, 101, 102, True, "warming"))
                self.assertEqual(replay.read(selected, 102)["status"], "warming")
                self.assertTrue(replay.observe(selected, 101, 102, reachable, status))
                self.assertEqual(replay.read(selected, 102)["status"], "unavailable")
                self.assertFalse(replay.observe(selected, 101, 103, True, "warming"))
                self.assertEqual(replay.read(selected, 103)["status"], "unavailable")
                self.assertTrue(replay.observe(selected, 102, 103, True, "idle"))
                self.assertEqual(replay.read(selected, 103)["status"], "idle")

    def test_same_capture_at_selection_floor_is_not_a_sample(self):
        replay = VehicleStatusReplay()
        selected = replay.select("fixture", 100)
        self.assertFalse(replay.observe(selected, 100, 100, False, "warming"))
        self.assertFalse(replay.observe(selected, 100, 100, True, "warming"))
        self.assertEqual(replay.read(selected, 100)["status"], "unavailable")

    def test_cli_replays_conflict_without_acting(self):
        result = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).with_name("vehicle_status_replay.py")),
             "observation-conflict"],
            check=True, capture_output=True, text=True,
        )
        replay = json.loads(result.stdout)
        self.assertEqual([row["status"] for row in replay["readouts"]],
                         ["warming", "unavailable", "unavailable", "idle"])
        self.assertTrue(all(row["simulated"] is True for row in replay["readouts"]))
        self.assertIsNone(replay["action"])
