"""Synthetic BP6 consent boundary; no matching, disclosure, contact, or calls."""

import argparse
import json
from enum import Enum


class Side(Enum):
    FIRST = 'fixture-first'
    SECOND = 'fixture-second'


class EncounterReview:
    """Expose only shared review readiness, and only within one active round."""

    def __init__(self):
        self._now = -1
        self._round = 0
        self._expires = -1
        self._private_choices = set()

    def _tick(self, now):
        if type(now) is not int or now < self._now or now < 0:
            raise ValueError('clock must be monotonic')
        self._now = now
        if now >= self._expires:
            self._private_choices.clear()

    def begin(self, *, now, lifetime):
        if type(lifetime) is not int or not 1 <= lifetime <= 60:
            raise ValueError('invalid fixture lifetime')
        self._tick(now)
        self._round += 1
        self._expires = now + lifetime
        self._private_choices.clear()
        return self._round

    def choose(self, side, *, round_id, remember, now):
        if not isinstance(side, Side) or type(remember) is not bool:
            raise ValueError('explicit fixture participant decision required')
        self._tick(now)
        if not self._active(round_id):
            return False
        if remember:
            self._private_choices.add(side)
        else:
            self._private_choices.discard(side)
        return True

    def _active(self, round_id):
        return type(round_id) is int and self._round != 0 and (
            round_id == self._round and self._now < self._expires
        )

    def review(self, *, round_id, now):
        self._tick(now)
        if not self._active(round_id):
            return {'state': 'unavailable', 'action': None}
        state = 'ready_for_review' if self._private_choices == set(Side) else 'deferred'
        return {'state': state, 'action': None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reciprocal', action='store_true')
    parser.add_argument('--expired', action='store_true')
    args = parser.parse_args()
    replay = EncounterReview()
    current = replay.begin(now=0, lifetime=20)
    replay.choose(Side.FIRST, round_id=current, remember=True, now=1)
    if args.reciprocal:
        replay.choose(Side.SECOND, round_id=current, remember=True, now=2)
    print(json.dumps(replay.review(round_id=current, now=20 if args.expired else 3)))


if __name__ == '__main__':
    main()
