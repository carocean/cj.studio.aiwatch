import json
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import subprocess
import sys
import unittest

from factory_daily_report import Event, summarize


def at(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def event(id_, kind, time="2026-11-02T07:00:00Z", factory="demo-factory", edition=None):
    return Event(factory, id_, kind, at(time), edition)


class FactoryReportTests(unittest.TestCase):
    def report(self, *events):
        return summarize(events, factory="demo-factory",
                         day=date(2026, 11, 1), article_edition="edition-a",
                         as_of=at("2026-11-02T09:00:00Z"))

    def test_counters_are_distinct_and_article_is_exact(self):
        counts = self.report(
            event("a", "visit"), event("b", "article_attention", edition="edition-a"),
            event("c", "article_attention", edition="edition-b"),
            event("d", "preorder"),
        )
        self.assertEqual((counts.visits, counts.article_attention, counts.preorders), (1, 1, 1))

    def test_both_fall_back_hours_and_half_open_local_day(self):
        # November 1, 2026 has 25 hours in America/Los_Angeles.
        counts = self.report(
            event("before", "visit", "2026-11-01T06:59:59Z"),
            event("first", "visit", "2026-11-01T07:00:00Z"),
            event("first-fold", "visit", "2026-11-01T08:30:00Z"),
            event("second-fold", "visit", "2026-11-01T09:30:00Z"),
            event("last", "visit", "2026-11-02T07:59:59Z"),
            event("after", "visit", "2026-11-02T08:00:00Z"),
        )
        self.assertEqual(counts.visits, 4)

    def test_exact_retry_and_peer_factory_do_not_increment(self):
        a = event("same", "visit")
        counts = self.report(a, a, event("same", "preorder", factory="demo-peer"))
        self.assertEqual((counts.visits, counts.preorders), (1, 0))

    def test_conflicting_event_reuse_fails_even_outside_report_day(self):
        a = event("same", "visit")
        b = event("same", "visit", "2026-11-02T08:00:00Z")
        for events in [(a, b), (b, a)]:
            with self.assertRaisesRegex(ValueError, "conflicting_event_id"):
                self.report(*events)

    def test_missing_edition_naive_time_and_unknown_kind_fail(self):
        for e in (
            event("no-edition", "article_attention"),
            event("unexpected-edition", "visit", edition="edition-a"),
            Event("demo-factory", "no-zone", "visit", datetime(2026, 11, 1)),
            event("unknown", "payment"),
        ):
            with self.assertRaises(ValueError):
                self.report(e)

    def test_as_of_excludes_not_yet_observed_same_day(self):
        scope = dict(factory="demo-factory", day=date(2026, 11, 1),
                     article_edition="edition-a")
        cutoff = at("2026-11-01T20:00:00Z")
        counts = summarize((
            event("past", "visit", "2026-11-01T19:59:59Z"),
            event("equal", "visit", "2026-11-01T20:00:00Z"),
            event("future", "preorder"),
        ), **scope, as_of=cutoff)
        self.assertEqual((counts.visits, counts.preorders), (1, 0))
        with self.assertRaisesRegex(ValueError, "missing_cutoff_time_zone"):
            summarize((), **scope, as_of=datetime(2026, 11, 1))

    def test_repeated_wall_labels_are_two_distinct_instants(self):
        zone = ZoneInfo("America/Los_Angeles")
        a = Event("demo-factory", "same", "visit", datetime(2026, 11, 1, 1, 30, tzinfo=zone))
        b = Event("demo-factory", "same", "visit", a.observed_at.replace(fold=1))
        with self.assertRaisesRegex(ValueError, "conflicting_event_id"):
            self.report(a, b)

    def test_empty_does_not_invent_metrics(self):
        counts = self.report()
        self.assertEqual((counts.visits, counts.article_attention, counts.preorders), (0, 0, 0))

    def test_cli_only_emits_synthetic_private_report(self):
        cli = Path(__file__).with_name("factory_daily_report.py")
        raw = subprocess.check_output([sys.executable, str(cli)], text=True)
        self.assertEqual(json.loads(raw), {
            "schema": "synthetic-factory-daily-report.v1",
            "day": "2026-11-01", "time_zone": "America/Los_Angeles",
            "as_of_utc": "2026-11-02T06:00:00+00:00",
            "visits": 2, "article_attention": 1, "preorders": 1,
        })


if __name__ == "__main__":
    unittest.main()
