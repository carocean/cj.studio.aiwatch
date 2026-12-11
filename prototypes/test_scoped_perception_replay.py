import json
from pathlib import Path
import subprocess
import sys
import unittest

from perception_pair_replay import Cue
from scoped_perception_replay import Scope, ScopedPerceptionReplay


SIGHT = Cue("fixture-sight", 0, 1, "bright-shape")
HEARING = Cue("fixture-hearing", 0, 2, "short-tone")


class ScopedPerceptionTests(unittest.TestCase):
    def setUp(self):
        self.replay = ScopedPerceptionReplay()
        self.scope = self.replay.observe(0, "fixture-guide", sight=True, hearing=True)
        self.session = self.replay.request(self.scope, 0)
        self.assertTrue(self.replay.add(self.scope, self.session, SIGHT, 1))
        self.assertTrue(self.replay.add(self.scope, self.session, HEARING, 2))

    def test_revoke_regrant_does_not_bring_back_old_pair(self):
        self.assertEqual(self.replay.read(self.scope, self.session, 2).pairing, "ready")
        limited = self.replay.observe(1, "fixture-guide", sight=True, hearing=False)
        self.assertIsNone(self.replay.read(self.scope, self.session, 2))
        self.assertIsNone(self.replay.request(self.scope, 2))
        current = self.replay.request(limited, 2)
        self.assertFalse(self.replay.add(limited, current, HEARING, 2))
        self.assertEqual(self.replay.read(limited, current, 2).hearing, "unavailable")
        reopened = self.replay.observe(2, "fixture-guide", sight=True, hearing=True)
        fresh = self.replay.request(reopened, 2)
        self.assertFalse(self.replay.add(reopened, self.session, HEARING, 2))
        self.assertEqual(self.replay.read(reopened, fresh, 2).pairing, "not-ready")

    def test_cross_creature_and_duplicate_observation(self):
        self.assertIsNone(self.replay.observe(0, "fixture-companion", sight=True, hearing=True))
        fake = Scope(0, "fixture-guide", True, True)
        self.assertIsNone(self.replay.request(fake, 2))
        self.assertIsNone(self.replay.read(fake, self.session, 2))
        other = self.replay.observe(1, "fixture-companion", sight=True, hearing=True)
        self.assertFalse(self.replay.add(other, self.session, HEARING, 2))
        fresh = self.replay.request(other, 2)
        self.assertEqual(self.replay.read(other, fresh, 2).sight, "missing")
        self.assertTrue(self.replay.close(other, fresh))
        self.assertIsNone(self.replay.read(other, fresh, 2))

    def test_withdrawal_and_explicit_reopen(self):
        second = self.replay.request(self.scope, 2)
        self.assertFalse(self.replay.add(self.scope, self.session, HEARING, 2))
        self.assertEqual(self.replay.read(self.scope, second, 2).sight, "missing")
        withdrawn = self.replay.observe(1, "fixture-guide", sight=False, hearing=False)
        self.assertIsNone(self.replay.request(withdrawn, 2))
        self.assertIsNone(self.replay.read(self.scope, second, 2))

    def test_exact_focus_only_reports_one_channel_status(self):
        read = self.replay.read_source
        self.assertEqual(
            vars(read(self.scope, self.session, 2, "hearing")),
            {"source": "hearing", "status": "fresh", "simulated": True},
        )
        self.assertEqual(read(self.scope, self.session, 7, "sight").status, "expired")
        self.assertEqual(read(self.scope, self.session, 7, "hearing").status, "fresh")
        # A presentation filter is not a grant change or an action.
        self.assertEqual(self.replay.read(self.scope, self.session, 7).hearing, "fresh")

    def test_invalid_focus_does_not_advance_time_or_revive_old_scope(self):
        read = self.replay.read_source
        self.assertIsNone(read(self.scope, self.session, 90, "HearING"))
        self.assertEqual(read(self.scope, self.session, 2, "hearing").status, "fresh")
        other = self.replay.observe(1, "fixture-companion", sight=True, hearing=False)
        current = self.replay.request(other, 2)
        self.assertIsNone(read(self.scope, self.session, 99, "hearing"))
        self.assertIsNone(read(other, self.session, 99, "hearing"))
        self.assertEqual(read(other, current, 2, "hearing").status, "unavailable")
        self.assertEqual(read(other, current, 2, "sight").status, "missing")

    def test_cli_source_focus_is_silent_without_request_and_keeps_scope(self):
        path = Path(__file__).with_name("scoped_perception_replay.py")
        focus = ["--focus", "hearing"]
        self.assertEqual(subprocess.check_output([sys.executable, "-B", path, *focus]), b"")
        rows = subprocess.check_output([sys.executable, "-B", path, "--request", *focus])
        self.assertEqual([json.loads(row) for row in rows.splitlines()], [
            {"source": "hearing", "status": "fresh", "simulated": True},
            {"source": "hearing", "status": "unavailable", "simulated": True},
        ])

    def test_cli_requires_request_and_has_status_only(self):
        path = Path(__file__).with_name("scoped_perception_replay.py")
        self.assertEqual(subprocess.check_output([sys.executable, "-B", path]), b"")
        rows = subprocess.check_output([sys.executable, "-B", path, "--request"]).splitlines()
        self.assertEqual([json.loads(row) for row in rows], [
            {"sight": "fresh", "hearing": "fresh", "pairing": "ready", "simulated": True},
            {"sight": "missing", "hearing": "unavailable", "pairing": "not-ready",
             "simulated": True},
        ])


if __name__ == "__main__":
    unittest.main()
