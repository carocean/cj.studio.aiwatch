"""Offline in-memory BP7 report presentation, not a notification service."""
import argparse
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
import json
from typing import Callable, Optional
from zoneinfo import ZoneInfo

from factory_daily_report import FACTORY_ZONE, Event, Report, demo, summarize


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
            self._pending = None
        return type(day) is date and day == current_day

    def offer(self, *, factory: str, day: date, report: Report) -> Optional[str]:
        if (factory != self._scope[1] or not self._accept_day(day) or
                not self._subscribed or
                self._offered):
            return None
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
    args = parser.parse_args()
    snapshot = demo()
    owner, factory, day = "demo-owner", "demo-factory", date.fromisoformat(snapshot["day"])
    report = Report(snapshot["visits"], snapshot["article_attention"], snapshot["preorders"])
    now = datetime.fromisoformat(snapshot["as_of_utc"])
    replay = DailyCueReplay(owner, factory, lambda: now)
    replay.set_subscription(owner=owner, allowed=True)
    print(json.dumps({"event": replay.offer(factory=factory, day=day, report=report)}))
    if args.rollover:
        prior_day = day
        # The first snapshot is 22:00 factory-local; advance to 00:01.
        now += timedelta(hours=2, minutes=1)
        day = now.astimezone(ZoneInfo(FACTORY_ZONE)).date()
        stale = replay.speak(owner=owner, factory=factory, day=prior_day)
        if stale is not None:
            raise RuntimeError("stale_report_disclosed")
        report = summarize([
            Event(factory, "prior-session", "visit", now - timedelta(minutes=2)),
            Event(factory, "today-session", "visit", now - timedelta(seconds=30)),
            Event(factory, "at-cutoff", "preorder", now),
        ], factory=factory, day=day, article_edition="edition-b", as_of=now)
        print(json.dumps({"event": replay.offer(factory=factory, day=day, report=report)}))
    if args.speak:
        selected = replay.speak(owner=owner, factory=factory, day=day)
        if selected is not None:
            print(json.dumps({"event": "report_read", **asdict(selected)}, sort_keys=True))


if __name__ == "__main__":
    main()
