from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import unittest
from zoneinfo import ZoneInfo

from factory_daily_report import Report
from factory_cue_replay import DailyCueReplay


DAY = date(2026, 11, 1)
SUMMARY = Report(2, 1, 1)


class TestFactoryCue(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 2, 7, 59, 59, tzinfo=timezone.utc)
        self.replay = DailyCueReplay("owner-a", "factory-a", lambda: self.now)

    def offer(self, **changes):
        args = dict(factory="factory-a", day=DAY, report=SUMMARY)
        args.update(changes)
        return self.replay.offer(**args)

    def test_opt_in_is_required_and_never_discloses_counts_in_cue(self):
        self.assertIsNone(self.offer())
        self.assertFalse(self.replay.set_subscription(owner="other", allowed=True))
        self.assertIsNone(self.offer())
        self.assertTrue(self.replay.set_subscription(owner="owner-a", allowed=True))
        self.assertEqual(self.offer(), "report_available")
        self.assertIsNone(self.offer())

    def test_only_explicit_speak_by_owner_consumes_pending(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        self.assertIsNone(self.replay.speak(owner="owner-a", factory="factory-a", day=DAY))
        self.offer()
        self.assertIsNone(self.replay.speak(owner="other", factory="factory-a", day=DAY))
        self.assertIsNone(self.replay.speak(owner="owner-a", factory="factory-b", day=DAY))
        self.assertEqual(self.replay.speak(owner="owner-a", factory="factory-a", day=DAY), SUMMARY)
        self.assertIsNone(self.replay.speak(owner="owner-a", factory="factory-a", day=DAY))
        self.assertIsNone(self.offer())

    def test_wrong_factory_and_day_do_not_use_the_cue(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        self.assertIsNone(self.offer(factory="factory-b"))
        self.assertIsNone(self.offer(day=date(2026, 10, 31)))
        self.assertEqual(self.offer(), "report_available")

    def test_revocation_and_regrant_do_not_resurface_old_report(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        self.assertEqual(self.offer(), "report_available")
        self.assertFalse(self.replay.set_subscription(owner="other", allowed=False))
        self.assertTrue(self.replay.set_subscription(owner="owner-a", allowed=False))
        self.assertIsNone(self.replay.speak(owner="owner-a", factory="factory-a", day=DAY))
        self.replay.set_subscription(owner="owner-a", allowed=True)
        self.assertIsNone(self.offer())
        self.assertIsNone(self.replay.speak(owner="owner-a", factory="factory-a", day=DAY))

    def test_midnight_expires_prior_authority_and_does_not_consume_new(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        self.assertEqual(self.offer(), "report_available")
        next_day = DAY + timedelta(days=1)
        self.now += timedelta(seconds=1)
        read = dict(owner="owner-a", factory="factory-a")
        self.assertIsNone(self.replay.speak(**read, day=DAY))
        self.assertIsNone(self.replay.speak(**read, day=next_day))
        new_report = Report(1, 0, 0)
        self.assertEqual(self.offer(day=next_day, report=new_report), "report_available")
        self.assertIsNone(self.replay.speak(**read, day=DAY))
        self.assertEqual(self.replay.speak(**read, day=next_day), new_report)
        self.assertIsNone(self.offer(day=next_day, report=new_report))

    def test_rollback_does_not_revive_old_authority_or_consume_current(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        self.assertEqual(self.offer(), "report_available")
        next_day = DAY + timedelta(days=1)
        self.now += timedelta(seconds=1)
        self.assertEqual(self.offer(day=next_day), "report_available")
        self.now -= timedelta(seconds=1)
        read = dict(owner="owner-a", factory="factory-a")
        self.assertIsNone(self.replay.speak(**read, day=DAY))
        self.assertIsNone(self.replay.speak(**read, day=next_day))
        self.assertIsNone(self.offer())
        self.now += timedelta(seconds=1)
        self.assertEqual(self.replay.speak(**read, day=next_day), SUMMARY)

    def test_clock_uses_factory_date_and_requires_timezone(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        # Same instant, but the travelling owner's wall calendar is already Monday.
        self.now = self.now.astimezone(timezone(timedelta(hours=9)))
        self.assertEqual(self.now.date(), DAY + timedelta(days=1))
        self.assertEqual(self.offer(), "report_available")
        self.now = self.now.replace(tzinfo=None)
        with self.assertRaisesRegex(ValueError, "missing_replay_clock_time_zone"):
            self.replay.speak(owner="owner-a", factory="factory-a", day=DAY)

    def test_repeated_dst_hour_keeps_one_cue_for_the_local_date(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        zone = ZoneInfo("America/Los_Angeles")
        self.now = datetime(2026, 11, 1, 1, 30, tzinfo=zone, fold=0)
        self.assertEqual(self.offer(), "report_available")
        self.now = self.now.replace(fold=1)
        self.assertIsNone(self.offer())
        self.assertEqual(self.replay.speak(
            owner="owner-a", factory="factory-a", day=DAY), SUMMARY)

    def test_cli_formats_a_cue_then_reads_only_after_explicit_request(self):
        script = Path(__file__).with_name("factory_cue_replay.py")
        def run(*args):
            return [json.loads(line) for line in subprocess.check_output(
                [sys.executable, str(script), *args], text=True).splitlines()]
        cue = {"event": "report_available"}
        self.assertEqual(run(), [cue])
        self.assertEqual(run("--speak"), [cue, {
            "event": "report_read", "visits": 2, "article_attention": 1, "preorders": 1
        }])
        self.assertEqual(run("--rollover"), [cue, cue])
        self.assertEqual(run("--rollover", "--speak"), [cue, cue, {
            "event": "report_read", "visits": 1, "article_attention": 0, "preorders": 0
        }])


if __name__ == "__main__":
    unittest.main()
