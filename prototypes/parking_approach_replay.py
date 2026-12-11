"""Offline BP8 fixture: declining a paid reservation does not block guidance."""

import argparse
import json
from dataclasses import dataclass


MAX_AGE_SECONDS = 5
APPROACH_METRES = 500


@dataclass(frozen=True)
class Trip:
    owner: str
    destination: str
    epoch: int
    declined_at: int


@dataclass(frozen=True)
class RouteSample:
    trip: Trip
    acquired_at: int
    distance_m: int
    uncertainty_m: int
    permission: bool
    approaching: bool


@dataclass(frozen=True)
class ParkingReference:
    destination: str
    label: str
    kind: str
    reservation_required: bool


class ParkingApproachReplay:
    """One explicit accepted approach-guidance scope; no service adapter."""

    def __init__(self, trip, catalogue):
        self._trip = trip
        self._catalogue = tuple(catalogue)
        self._newest = trip.declined_at
        self._clock = trip.declined_at
        self._sample = None
        self._retired = False

    @staticmethod
    def _nonnegative_int(value):
        return type(value) is int and value >= 0

    def _advance(self, now):
        if not self._nonnegative_int(now) or now < self._clock:
            return False
        self._clock = now
        return True

    def observe(self, sample, now):
        """Consume an in-order envelope for the same trip; ignore retired traffic."""
        if self._retired or sample.trip != self._trip or not self._advance(now):
            return
        if (not self._nonnegative_int(sample.acquired_at)
                or not self._newest < sample.acquired_at <= now):
            return
        self._newest = sample.acquired_at
        # A newer loss of permission or unusable fix invalidates prior guidance.
        self._sample = None
        if (sample.permission is True and sample.approaching is True
                and self._nonnegative_int(sample.distance_m)
                and self._nonnegative_int(sample.uncertainty_m)
                and now - sample.acquired_at <= MAX_AGE_SECONDS):
            self._sample = sample

    def finish(self, trip):
        if trip == self._trip:
            self._retired = True
            self._sample = None

    def preview(self, trip, now):
        """Return read-only local references, not parking availability or directions."""
        if self._retired or trip != self._trip or not self._advance(now):
            return None
        fix = self._sample
        if fix is None or now - fix.acquired_at > MAX_AGE_SECONDS:
            return None
        if fix.distance_m + fix.uncertainty_m > APPROACH_METRES:
            return None
        references = [
            {"label": p.label, "kind": p.kind, "availability": "unknown"}
            for p in self._catalogue
            if p.destination == trip.destination and p.reservation_required is False
        ]
        return {
            "guidance": "check-posted-signs-and-local-conditions",
            "references": references,
            "reservation": "declined",
            "wait": "unknown",
        }


def demo(approach=False):
    trip = Trip("demo-owner", "demo-park", 1, 100)
    replay = ParkingApproachReplay(trip, [
        ParkingReference("demo-park", "North curb", "metered-curb", False),
        ParkingReference("demo-park", "South entrance", "public-lot", False),
        ParkingReference("demo-park", "Advance booking lot", "lot", True),
        ParkingReference("other-park", "Other curb", "curb", False),
    ])
    replay.observe(RouteSample(trip, 101, 450 if approach else 1400, 30, True, True), 101)
    return replay.preview(trip, 102)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approaching", action="store_true")
    print(json.dumps(demo(parser.parse_args().approaching), sort_keys=True))
