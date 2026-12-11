"""Replay BP9 fixed and moving geographic participation using local fixtures."""

import argparse
from dataclasses import dataclass
import json


@dataclass(frozen=True)
class Position:
    """Synthetic position on a one-dimensional metre axis."""

    center: int
    uncertainty: int

    def __post_init__(self):
        if type(self.center) is not int or type(self.uncertainty) is not int or self.uncertainty < 0:
            raise ValueError('invalid fixture position')


@dataclass(frozen=True)
class MovingObservation:
    captured_at: int
    position: Position

    def __post_init__(self):
        if type(self.captured_at) is not int or self.captured_at < 0 or type(self.position) is not Position:
            raise ValueError('invalid moving observation')


class NeighborhoodReplay:
    """Read-only local eligibility; no location source, provider, or action."""

    def __init__(self, fixed_anchor):
        if type(fixed_anchor) is not Position:
            raise ValueError('invalid fixed anchor')
        self._fixed = fixed_anchor
        self._moving = None
        self._now = 0

    def step(self, *, now, observer, observation=None):
        if type(now) is not int or now < self._now or type(observer) is not Position:
            raise ValueError('invalid or backward fixture clock')
        if observation is not None:
            if (type(observation) is not MovingObservation or observation.captured_at > now
                    or (self._moving is not None
                        and observation.captured_at <= self._moving.captured_at)):
                raise ValueError('future or non-increasing moving observation')
            self._moving = observation
        self._now = now
        moving = self._moving
        return {
            'fixed': _classify(observer, self._fixed),
            'moving': (
                _classify(observer, moving.position)
                if moving is not None and now - moving.captured_at < 5 else 'unknown'
            ),
            'action': None,
        }


def _classify(observer, creature):
    distance = abs(observer.center - creature.center)
    error = observer.uncertainty + creature.uncertainty
    if distance + error <= 100:
        return 'nearby'
    if distance - error > 100:
        return 'outside'
    return 'uncertain'


class ParticipationNetworkReplay:
    """Replay independent observations for selected, synthetic AI creature IDs."""

    def __init__(self, *, fixed, moving):
        self._fixed = dict(fixed)
        self._moving = dict.fromkeys(moving)
        self._observer = None
        self._now = 0
        if (any(type(anchor) is not Position for anchor in self._fixed.values())
                or self._fixed.keys() & self._moving.keys()
                or any(type(key) is not str or not key for key in (*self._fixed, *self._moving))):
            raise ValueError('invalid fixture registration')

    def step(self, *, now, observer=None, arrivals=()):
        if type(now) is not int or now < self._now:
            raise ValueError('invalid or backward fixture clock')
        # A bare Position is a trusted synchronous snapshot, retained for the
        # original fixtures. Asynchronous callers must preserve capture time.
        selected_observer = self._observer
        if type(observer) is Position:
            selected_observer = MovingObservation(now, observer)
        elif observer is not None:
            if (type(observer) is not MovingObservation or observer.captured_at > now
                    or (self._observer is not None
                        and observer.captured_at <= self._observer.captured_at)):
                raise ValueError('future or non-increasing observer observation')
            selected_observer = observer
        incoming = {}
        for participant, observation in arrivals:
            if participant not in self._moving or participant in incoming:
                raise ValueError('unknown or repeated moving participant')
            prior = self._moving[participant]
            if (type(observation) is not MovingObservation or observation.captured_at > now
                    or (prior is not None and observation.captured_at <= prior.captured_at)):
                raise ValueError('future or non-increasing moving observation')
            incoming[participant] = observation
        self._observer = selected_observer
        self._moving.update(incoming)
        self._now = now
        if selected_observer is None or now - selected_observer.captured_at >= 5:
            participants = dict.fromkeys((*self._fixed, *self._moving), 'unknown')
        else:
            origin = selected_observer.position
            participants = {
                **{key: _classify(origin, anchor) for key, anchor in self._fixed.items()},
                **{key: (_classify(origin, observation.position)
                         if observation is not None and now - observation.captured_at < 5
                         else 'unknown') for key, observation in self._moving.items()},
            }
        return {'participants': participants, 'action': None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenario', choices=['pass-by', 'stale', 'boundary', 'shared-crossing', 'observer-outage'])
    scenario = parser.parse_args().scenario
    if scenario == 'observer-outage':
        replay = ParticipationNetworkReplay(fixed={'cafe': Position(10, 0)}, moving=['bus'])
        observer, bus = Position(0, 0), Position(50, 0)
        frames = [
            replay.step(now=0, observer=MovingObservation(0, observer),
                        arrivals=[('bus', MovingObservation(0, bus))]),
            replay.step(now=5, arrivals=[('bus', MovingObservation(5, bus))]),
            replay.step(now=6, observer=MovingObservation(6, observer)),
        ]
        print(json.dumps(frames, sort_keys=True))
        return
    if scenario == 'shared-crossing':
        replay = ParticipationNetworkReplay(fixed={'cafe': Position(10, 0)}, moving=['bus', 'taxi'])
        observer = Position(0, 0)
        frames = [
            replay.step(now=0, observer=observer, arrivals=[('bus', MovingObservation(0, Position(60, 0)))]),
            replay.step(now=5, observer=observer, arrivals=[('taxi', MovingObservation(5, Position(30, 0)))]),
        ]
        print(json.dumps(frames, sort_keys=True))
        return
    replay = NeighborhoodReplay(Position(10, 0))
    observer = Position(0, 0)
    frames = [replay.step(now=0, observer=observer, observation=MovingObservation(0, Position(50, 0)))]
    if scenario == 'pass-by':
        frames.append(replay.step(now=1, observer=observer, observation=MovingObservation(1, Position(150, 0))))
    elif scenario == 'stale':
        frames.append(replay.step(now=5, observer=observer))
    else:
        frames.append(replay.step(now=1, observer=observer, observation=MovingObservation(1, Position(100, 5))))
    print(json.dumps(frames, sort_keys=True))


if __name__ == '__main__':
    main()
