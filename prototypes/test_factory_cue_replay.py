from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import unittest
from zoneinfo import ZoneInfo

from factory_daily_report import Event, Report
from factory_cue_replay import DailyCueReplay


DAY = date(2026, 11, 1)
SUMMARY = Report(2, 1, 1)


class TestFactoryCue(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 2, 7, 59, 59, tzinfo=timezone.utc)
        self.replay = DailyCueReplay("owner-a", "factory-a", lambda: self.now)

    def offer(self, **changes):
        args = dict(factory="factory-a", day=DAY, article_edition="edition-a",
                    events=self.events())
        args.update(changes)
        return self.replay.offer(**args)

    def events(self):
        at = self.now - timedelta(microseconds=1)
        return (
            Event("factory-a", "a", "visit", at),
            Event("factory-a", "b", "visit", at),
            Event("factory-a", "c", "article_attention", at, "edition-a"),
            Event("factory-a", "d", "preorder", at),
        )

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
        self.now += timedelta(seconds=2)
        read = dict(owner="owner-a", factory="factory-a")
        self.assertIsNone(self.replay.speak(**read, day=DAY))
        self.assertIsNone(self.replay.speak(**read, day=next_day))
        new_report = Report(1, 0, 0)
        only_visit = self.events()[:1]
        self.assertEqual(self.offer(day=next_day, events=only_visit), "report_available")
        self.assertIsNone(self.replay.speak(**read, day=DAY))
        self.assertEqual(self.replay.speak(**read, day=next_day), new_report)
        self.assertIsNone(self.offer(day=next_day, events=only_visit))

    def test_rollback_does_not_revive_old_authority_or_consume_current(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        self.assertEqual(self.offer(), "report_available")
        next_day = DAY + timedelta(days=1)
        self.now += timedelta(seconds=2)
        self.assertEqual(self.offer(day=next_day), "report_available")
        self.now -= timedelta(seconds=2)
        read = dict(owner="owner-a", factory="factory-a")
        self.assertIsNone(self.replay.speak(**read, day=DAY))
        self.assertIsNone(self.replay.speak(**read, day=next_day))
        self.assertIsNone(self.offer())
        self.now += timedelta(seconds=2)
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

    def test_cue_derives_counts_from_one_scope_and_acceptance_instant(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        prior = self.now - timedelta(microseconds=1)
        events = (
            Event("factory-b", "foreign", "visit", prior),
            Event("factory-a", "yesterday", "visit", prior - timedelta(hours=26)),
            Event("factory-a", "same-instant", "preorder", self.now),
            Event("factory-a", "future", "preorder", self.now + timedelta(microseconds=1)),
            Event("factory-a", "other-edition", "article_attention", prior, "edition-b"),
            Event("factory-a", "wanted-edition", "article_attention", prior, "edition-a"),
        )
        self.assertEqual(self.offer(events=events), "report_available")
        self.now += timedelta(microseconds=2)
        self.assertEqual(self.replay.speak(
            owner="owner-a", factory="factory-a", day=DAY), Report(0, 1, 0))

    def test_article_replacement_and_restore_never_reveal_old_frozen_counts(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        self.assertEqual(self.offer(), "report_available")
        scope = dict(factory="factory-a", day=DAY)
        self.assertTrue(self.replay.observe_article(**scope, edition="edition-b"))
        self.assertTrue(self.replay.observe_article(**scope, edition="edition-a"))
        self.assertIsNone(self.replay.speak(owner="owner-a", **scope))
        self.assertIsNone(self.offer())

    def test_exact_current_selection_and_withdrawal_fail_closed(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        scope = dict(factory="factory-a", day=DAY)
        self.assertTrue(self.replay.observe_article(**scope, edition="edition-b"))
        self.assertIsNone(self.offer())
        self.assertEqual(self.offer(article_edition="edition-b"), "report_available")
        self.assertTrue(self.replay.observe_article(**scope, edition=None))
        self.assertIsNone(self.replay.speak(owner="owner-a", **scope))

    def test_repeated_or_out_of_scope_observation_cannot_retire_valid_report(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        self.assertEqual(self.offer(), "report_available")
        scope = dict(factory="factory-a", day=DAY)
        self.assertFalse(self.replay.observe_article(factory="factory-b", day=DAY, edition=None))
        self.assertFalse(self.replay.observe_article(factory="factory-a", day=DAY-timedelta(days=1), edition=None))
        self.assertTrue(self.replay.observe_article(**scope, edition="edition-a"))
        self.assertEqual(self.replay.speak(owner="owner-a", **scope), SUMMARY)

    def test_cli_revised_article_prints_only_old_content_free_cue(self):
        script = Path(__file__).with_name("factory_cue_replay.py")
        raw = subprocess.check_output(
            [sys.executable, str(script), "--article-replaced", "--speak"], text=True)
        self.assertEqual([json.loads(line) for line in raw.splitlines()],
                         [{"event": "report_available"}])

    def test_summary_values_do_not_establish_scope_or_burn_valid_retry(self):
        self.replay.set_subscription(owner="owner-a", allowed=True)
        with self.assertRaises(TypeError):
            self.replay.offer(factory="factory-a", day=DAY, report=SUMMARY)
        with self.assertRaisesRegex(ValueError, "missing_article_edition"):
            self.offer(events=[Event("factory-a", "broken", "article_attention", self.now)])
        self.assertEqual(self.offer(), "report_available")
        self.assertEqual(self.replay.speak(
            owner="owner-a", factory="factory-a", day=DAY), SUMMARY)


if __name__ == "__main__":
    unittest.main()
