from dataclasses import asdict
import json
from pathlib import Path
import subprocess
import sys
import unittest

from perception_pair_replay import Availability, Cue, PerceptionPairReplay


class AvailabilityTests(unittest.TestCase):
    def test_explicit_session_reports_each_source_without_payload(self):
        replay = PerceptionPairReplay()
        self.assertIsNone(replay.availability(None, 0))
        session = replay.open("local-synthetic", 0)
        self.assertEqual(replay.availability(session, 0),
                         Availability("missing", "missing", "not-ready"))
        replay.add(session, Cue("fixture-sight", 0, 1, "moving-shape"), 1)
        status = replay.availability(session, 6)
        self.assertEqual(status, Availability("fresh", "missing", "not-ready"))
        self.assertEqual(set(asdict(status)), {"sight", "hearing", "pairing", "simulated"})
        self.assertEqual(replay.availability(session, 7),
                         Availability("expired", "missing", "not-ready"))
        self.assertIsNone(replay.availability(session, 6))

    def test_pairing_does_not_equate_two_fresh_sources_with_alignment(self):
        replay = PerceptionPairReplay()
        s = replay.open("local-synthetic", 0)
        replay.add(s, Cue("fixture-sight", 0, 1, "bright-shape"), 1)
        replay.add(s, Cue("fixture-hearing", 0, 4, "short-tone"), 4)
        self.assertEqual(replay.availability(s, 4),
                         Availability("fresh", "fresh", "out-of-window"))
        self.assertIsNone(replay.read(s, 4))
        replay.add(s, Cue("fixture-sight", 1, 6, "moving-shape"), 6)
        self.assertEqual(replay.availability(s, 6),
                         Availability("fresh", "fresh", "ready"))
        self.assertIsNotNone(replay.read(s, 6))
        self.assertEqual(replay.availability(s, 10),
                         Availability("fresh", "expired", "not-ready"))
        self.assertIsNone(replay.read(s, 10))

    def test_close_or_replace_never_restores_old_status(self):
        replay = PerceptionPairReplay()
        old = replay.open("same-name-fixture", 0)
        replay.add(old, Cue("fixture-hearing", 0, 1, "steady-tone"), 1)
        current = replay.open("same-name-fixture", 1)
        self.assertIsNone(replay.availability(old, 1))
        self.assertEqual(replay.availability(current, 1),
                         Availability("missing", "missing", "not-ready"))
        self.assertTrue(replay.close(current))
        self.assertIsNone(replay.availability(current, 1))

    def test_cli_renders_only_fixed_read_only_synthetic_status(self):
        p = Path(__file__).with_name("perception_pair_replay.py")
        output = subprocess.check_output([sys.executable, "-B", str(p)], text=True)
        rows = [json.loads(line) for line in output.splitlines()]
        self.assertEqual([row["pairing"] for row in rows],
                         ["not-ready", "out-of-window", "ready", "not-ready"])
        for row in rows:
            self.assertEqual(set(row), {"tick", "sight", "hearing", "pairing", "simulated"})
            self.assertTrue(row["simulated"])
        self.assertNotIn("moving-shape", output)
        self.assertNotIn("short-tone", output)
