"""Offline BP8: a reservation decline is not an approach-guidance request."""

import argparse
import json
from dataclasses import dataclass

from parking_approach_replay import (
    ParkingApproachReplay,
    ParkingReference,
    RouteSample,
    Trip,
)


@dataclass(frozen=True, eq=False)
class ParkingProposal:
    vehicle: str
    destination: str


class ParkingPlanHandoff:
    """One synthetic owner, proposal and accepted read-only guidance scope."""

    def __init__(self, owner, catalogue):
        if not self._label(owner):
            raise ValueError("an explicit fixture owner is required")
        self._owner = owner
        self._references = tuple(catalogue)
        self._proposal = self._trip = self._guide = None
        self._clock = self._acquired_at = -1
        self._epoch = 0
        self._declined = False

    @staticmethod
    def _label(value):
        return type(value) is str and 0 < len(value) <= 128 and bool(value.strip())

    def _advance(self, now):
        if type(now) is not int or now < 0 or now < self._clock:
            return False
        self._clock = now
        return True

    def _matches(self, owner, proposal):
        return owner == self._owner and proposal is not None and proposal is self._proposal

    def offer(self, owner, vehicle, destination, now):
        if (owner != self._owner or not self._label(vehicle)
                or not self._label(destination) or not self._advance(now)):
            return None
        self._epoch += 1
        self._proposal = ParkingProposal(vehicle, destination)
        self._declined = False
        self._trip = self._guide = None
        return self._proposal

    def decline_reservation(self, owner, proposal, now):
        if (not self._matches(owner, proposal) or self._declined
                or not self._advance(now)):
            return False
        self._declined = True
        return True

    def accept_guidance(self, owner, proposal, now):
        if (not self._matches(owner, proposal) or not self._declined
                or self._guide is not None or not self._advance(now)):
            return False
        # ParkingApproachReplay takes an already accepted scope. Its historical
        # declined_at field is the evidence floor: this stricter host starts
        # that floor at explicit acceptance, not at the preceding refusal.
        self._trip = Trip(owner, proposal.destination, self._epoch, now)
        self._acquired_at = now
        self._guide = ParkingApproachReplay(self._trip, self._references)
        return True

    def observe(self, owner, proposal, acquired_at, now, distance_m,
                uncertainty_m, permitted, approaching):
        if (not self._matches(owner, proposal) or self._guide is None
                or type(acquired_at) is not int or type(now) is not int
                or not self._acquired_at < acquired_at <= now
                or not self._advance(now)):
            return False
        self._acquired_at = acquired_at
        self._guide.observe(RouteSample(
            self._trip, acquired_at, distance_m, uncertainty_m, permitted, approaching,
        ), now)
        return True  # The envelope was consumed, not necessarily usable.

    def preview(self, owner, proposal, now):
        if (not self._matches(owner, proposal) or self._guide is None
                or not self._advance(now)):
            return None
        return self._guide.preview(self._trip, now)


def demo(decline=False, accept=False):
    owner = "demo-owner"
    host = ParkingPlanHandoff(owner, (
        ParkingReference("demo-park", "North curb", "metered-curb", False),
    ))
    proposal = host.offer(owner, "demo-car", "demo-park", 100)
    if decline:
        host.decline_reservation(owner, proposal, 101)
    if accept:
        host.accept_guidance(owner, proposal, 102)
    host.observe(owner, proposal, 103, 103, 460, 20, True, True)
    return host.preview(owner, proposal, 104)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decline", action="store_true")
    parser.add_argument("--accept-guidance", action="store_true")
    args = parser.parse_args()
    print(json.dumps(demo(args.decline, args.accept_guidance), sort_keys=True))
