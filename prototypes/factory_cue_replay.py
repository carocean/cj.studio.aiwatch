"""Offline in-memory BP7 report presentation, not a notification service."""
import argparse
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
import json
from typing import Callable, Iterable, Optional
from zoneinfo import ZoneInfo

from factory_daily_report import FACTORY_ZONE, Event, Report, demo_events, summarize


class DailyCueReplay:
    """One simulated owner and factory, with an explicit fixture clock."""

    def __init__(self, owner: str, factory: str, clock: Callable[[], datetime]):
        self._scope = (owner, factory)
        self._clock = clock
        self._zone = ZoneInfo(FACTORY_ZONE)
        self._observed: Optional[datetime] = None
        self._day: Optional[date] = None
        self._subscribed = False
        self._offered = False
        self._article_observed = False
        self._edition: Optional[str] = None
        self._pending: Optional[Report] = None

    def set_subscription(self, *, owner: str, allowed: bool) -> bool:
        if owner != self._scope[0] or type(allowed) is not bool:
            return False
        self._subscribed = allowed
        if not allowed:
            self._pending = None
        return True

    def _accept_day(self, day: date) -> bool:
        now = self._clock()
        if not isinstance(now, datetime) or now.utcoffset() is None:
            raise ValueError("missing_replay_clock_time_zone")
        now = now.astimezone(timezone.utc)
        if self._observed is not None and now < self._observed:
            return False
        self._observed = now
        current_day = now.astimezone(self._zone).date()
        if current_day != self._day:
            self._day = current_day
            self._offered = False
            self._article_observed = False
            self._edition = None
            self._pending = None
        return type(day) is date and day == current_day

    def observe_article(self, *, factory: str, day: date,
                        edition: Optional[str]) -> bool:
        """Accept a current fixture article revision or explicit withdrawal."""
        if (factory != self._scope[1] or type(day) is not date or
                (edition is not None and
                 (not isinstance(edition, str) or not edition.strip())) or
                not self._accept_day(day)):
            return False
        if self._article_observed and edition != self._edition:
            self._pending = None
        self._article_observed = True
        self._edition = edition
        return True

    def offer(self, *, factory: str, day: date, article_edition: str,
              events: Iterable[Event]) -> Optional[str]:
        if (factory != self._scope[1] or not self._accept_day(day) or
                not self._subscribed or
                self._offered or
                (self._article_observed and article_edition != self._edition)):
            return None
        # Derive the readout under this replay's selected scope and clock. A
        # naked tally from another day, factory, or cutoff cannot be relabelled.
        report = summarize(events, factory=self._scope[1], day=day,
                           article_edition=article_edition, as_of=self._observed)
        self._article_observed = True
        self._edition = article_edition
        self._offered = True
        self._pending = report
        return "report_available"

    def speak(self, *, owner: str, factory: str, day: date) -> Optional[Report]:
        if ((owner, factory) != self._scope or not self._accept_day(day) or
                not self._subscribed):
            return None
        current = self._pending
        self._pending = None
        return current


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--speak", action="store_true",
                        help="simulate the owner explicitly asking for the report")
    parser.add_argument("--rollover", action="store_true",
                        help="replay a factory midnight with an unread prior cue")
    parser.add_argument("--article-replaced", action="store_true",
                        help="replace the article after the first cue")
    args = parser.parse_args()
    owner, factory = "demo-owner", "demo-factory"
    day = date(2026, 11, 1)
    now = datetime(2026, 11, 2, 6, tzinfo=timezone.utc)
    replay = DailyCueReplay(owner, factory, lambda: now)
    replay.set_subscription(owner=owner, allowed=True)
    print(json.dumps({"event": replay.offer(
        factory=factory, day=day, article_edition="edition-a", events=demo_events(),
    )}))
    if args.article_replaced:
        if not replay.observe_article(factory=factory, day=day, edition="edition-b"):
            raise RuntimeError("fixture_article_replacement_rejected")
    if args.rollover:
        prior_day = day
        # The first snapshot is 22:00 factory-local; advance to 00:01.
        now += timedelta(hours=2, minutes=1)
        day = now.astimezone(ZoneInfo(FACTORY_ZONE)).date()
        stale = replay.speak(owner=owner, factory=factory, day=prior_day)
        if stale is not None:
            raise RuntimeError("stale_report_disclosed")
        events = (
            Event(factory, "prior-session", "visit", now - timedelta(minutes=2)),
            Event(factory, "today-session", "visit", now - timedelta(seconds=30)),
            Event(factory, "at-cutoff", "preorder", now),
        )
        print(json.dumps({"event": replay.offer(
            factory=factory, day=day, article_edition="edition-b", events=events,
        )}))
    if args.speak:
        selected = replay.speak(owner=owner, factory=factory, day=day)
        if selected is not None:
            print(json.dumps({"event": "report_read", **asdict(selected)}, sort_keys=True))


if __name__ == "__main__":
    main()
