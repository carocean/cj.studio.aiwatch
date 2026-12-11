import json
from pathlib import Path
import subprocess
import sys
import unittest

from room_comfort_replay import RoomComfortReplay, RoomReading


SCOPE = {"owner": "owner-a", "room": "room-a"}
CUE = {"event": "room_notice_available"}
READING = {"event": "room_temperature_read", "temperature_c": 31}
DISMISSED = {"event": "room_notice_dismissed"}
PREVIEW = {"event": "cooling_preview", "preferred_temperature_c": 22,
           "appliance_action_executed": False}


class RoomComfortTests(unittest.TestCase):
    def setUp(self):
        self.replay = RoomComfortReplay(**SCOPE, preferred_c=22)

    def test_notice_without_disclosure_and_explicit_read(self):
        self.assertIsNone(self.replay.speak(**SCOPE))
        self.assertEqual(self.replay.offer_notice(RoomReading("room-a", 31)), CUE)
        self.assertEqual(self.replay.speak(**SCOPE), READING)
        self.assertIsNone(self.replay.speak(**SCOPE))

    def test_other_room_and_other_owner_cannot_read_or_consume(self):
        self.assertIsNone(self.replay.offer_notice(RoomReading("room-b", 33)))
        self.assertEqual(self.replay.offer_notice(RoomReading("room-a", 31)), CUE)
        self.assertIsNone(self.replay.speak(owner="owner-b", room="room-a"))
        self.assertIsNone(self.replay.speak(owner="owner-a", room="room-b"))
        self.assertEqual(self.replay.speak(**SCOPE), READING)

    def test_one_scripted_notice_is_neither_replayed_nor_overwritten(self):
        self.assertEqual(self.replay.offer_notice(RoomReading("room-a", 31)), CUE)
        self.assertIsNone(self.replay.offer_notice(RoomReading("room-a", 32)))
        self.assertEqual(self.replay.speak(**SCOPE), READING)
        self.assertIsNone(self.replay.offer_notice(RoomReading("room-a", 31)))
        self.assertIsNone(self.replay.speak(**SCOPE))

    def test_cooling_preview_is_separate_and_does_not_consume_reading(self):
        self.replay.offer_notice(RoomReading("room-a", 31))
        self.assertIsNone(self.replay.preview_cooling(owner="owner-b", room="room-a"))
        self.assertIsNone(self.replay.preview_cooling(owner="owner-a", room="room-b"))
        self.assertEqual(self.replay.preview_cooling(**SCOPE), PREVIEW)
        self.assertEqual(self.replay.speak(**SCOPE), READING)

    def test_scope_checked_dismissal_retires_only_the_pending_reading(self):
        self.assertIsNone(self.replay.dismiss_notice(**SCOPE))
        self.assertEqual(self.replay.offer_notice(RoomReading("room-a", 31)), CUE)
        self.assertIsNone(self.replay.dismiss_notice(owner="owner-b", room="room-a"))
        self.assertIsNone(self.replay.dismiss_notice(owner="owner-a", room="room-b"))
        self.assertEqual(self.replay.speak(**SCOPE), READING)

    def test_dismissed_reading_cannot_speak_reopen_or_disable_separate_preview(self):
        self.assertEqual(self.replay.offer_notice(RoomReading("room-a", 31)), CUE)
        self.assertEqual(self.replay.dismiss_notice(**SCOPE), DISMISSED)
        self.assertIsNone(self.replay.dismiss_notice(**SCOPE))
        self.assertIsNone(self.replay.speak(**SCOPE))
        self.assertIsNone(self.replay.offer_notice(RoomReading("room-a", 32)))
        self.assertEqual(self.replay.preview_cooling(**SCOPE), PREVIEW)

    def test_cli_dismissal_cannot_leak_the_old_temperature(self):
        script = Path(__file__).with_name("room_comfort_replay.py")
        output = subprocess.check_output(
            [sys.executable, str(script), "--dismiss", "--speak", "--preview-cooling"],
            text=True,
        )
        self.assertEqual([json.loads(line) for line in output.splitlines()],
                         [CUE, DISMISSED, PREVIEW])

    def test_cli_distinguishes_cue_read_and_explicit_inert_preview(self):
        script = Path(__file__).with_name("room_comfort_replay.py")

        def run(*args):
            return [json.loads(line) for line in subprocess.check_output(
                [sys.executable, str(script), *args], text=True).splitlines()]

        self.assertEqual(run(), [CUE])
        self.assertEqual(run("--speak"), [CUE, READING])
        self.assertEqual(run("--preview-cooling"), [CUE, PREVIEW])
        self.assertEqual(run("--speak", "--preview-cooling"), [CUE, READING, PREVIEW])


if __name__ == "__main__":
    unittest.main()
