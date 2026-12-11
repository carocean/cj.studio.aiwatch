"""AIWatch BP7: synthetic factory reporting only; no collection or delivery."""
from dataclasses import dataclass
from datetime import date, datetime, timezone
import json
from typing import Iterable, Optional
from zoneinfo import ZoneInfo


FACTORY_ZONE = "America/Los_Angeles"


@dataclass(frozen=True)
class Event:
    factory: str
    event_id: str
    kind: str
    observed_at: datetime
    edition: Optional[str] = None


@dataclass(frozen=True)
class Report:
    visits: int
    article_attention: int
    preorders: int


def summarize(events: Iterable[Event], *, factory: str,
              day: date, article_edition: str, as_of: datetime) -> Report:
    """Report one factory-local date, excluding input IDs from the result.

    Each event is already classified by the offline fixture. An event ID is
    unique within its factory across the supplied history, not a person ID.
    """
    if not factory or not article_edition or type(day) is not date:
        raise ValueError("invalid_report_scope")

    if as_of.utcoffset() is None:
        raise ValueError("missing_cutoff_time_zone")
    cutoff = as_of.astimezone(timezone.utc)
    zone = ZoneInfo(FACTORY_ZONE)
    seen = {}
    counts = {"visit": 0, "article_attention": 0, "preorder": 0}
    for event in events:
        if event.factory != factory:
            continue
        if not event.event_id or event.kind not in counts:
            raise ValueError("invalid_fixture_event")
        if event.observed_at.utcoffset() is None:
            raise ValueError("missing_time_zone")
        if event.kind == "article_attention":
            if not event.edition:
                raise ValueError("missing_article_edition")
        elif event.edition is not None:
            raise ValueError("unexpected_article_edition")

        # Canonicalize the instant so repeated wall-clock labels at a DST fold
        # cannot conceal conflicting uses of an event ID.
        utc = event.observed_at.astimezone(timezone.utc)
        identity = (event.kind, utc, event.edition)
        previous = seen.get(event.event_id)
        if previous is not None:
            if previous != identity:
                raise ValueError("conflicting_event_id")
            continue
        seen[event.event_id] = identity
        if utc >= cutoff or utc.astimezone(zone).date() != day:
            continue
        if event.kind == "article_attention" and event.edition != article_edition:
            continue
        counts[event.kind] += 1
    return Report(counts["visit"], counts["article_attention"], counts["preorder"])


def demo_events() -> tuple[Event, ...]:
    factory = "demo-factory"
    first = datetime(2026, 11, 1, 8, 30, tzinfo=timezone.utc)
    later = datetime(2026, 11, 1, 9, 30, tzinfo=timezone.utc)
    visits = Event(factory, "visit-a", "visit", first)
    return (
        visits, visits, Event(factory, "visit-b", "visit", later),
        Event(factory, "attention-a", "article_attention", later, "edition-a"),
        Event(factory, "attention-b", "article_attention", later, "edition-b"),
        Event(factory, "preorder-a", "preorder", later),
    )


def demo() -> dict:
    day = date(2026, 11, 1)
    as_of = datetime(2026, 11, 2, 6, tzinfo=timezone.utc)
    counts = summarize(demo_events(), factory="demo-factory", day=day,
                       article_edition="edition-a", as_of=as_of)
    return {
        "schema": "synthetic-factory-daily-report.v1",
        "day": day.isoformat(), "time_zone": FACTORY_ZONE, "as_of_utc": as_of.isoformat(),
        "visits": counts.visits, "article_attention": counts.article_attention,
        "preorders": counts.preorders,
    }


if __name__ == "__main__":
    print(json.dumps(demo(), sort_keys=True))
