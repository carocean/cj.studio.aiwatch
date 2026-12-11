"""BP4/BP5: content-free fixture availability behind one creature scope."""

from dataclasses import asdict, dataclass
import json

from perception_pair_replay import Cue, PerceptionPairReplay


_FIXTURE_CREATURES = ("fixture-guide", "fixture-companion")


@dataclass(frozen=True, eq=False)
class Scope:
    sequence: int
    creature: str
    sight: bool
    hearing: bool


@dataclass(frozen=True)
class Readout:
    sight: str
    hearing: str
    pairing: str
    simulated: bool = True


@dataclass(frozen=True)
class SourceReadout:
    source: str
    status: str
    simulated: bool = True


class ScopedPerceptionReplay:
    """An in-memory host fixture, not authentication or sensor permission."""

    def __init__(self):
        self._pair = PerceptionPairReplay()
        self._scope = self._session = None
        self._sequence = -1

    def observe(self, sequence, creature, *, sight, hearing):
        if (type(sequence) is not int or sequence <= self._sequence or
                type(creature) is not str or creature not in _FIXTURE_CREATURES or
                type(sight) is not bool or type(hearing) is not bool):
            return None
        if self._session is not None:
            self._pair.close(self._session)
        self._session = None
        self._sequence = sequence
        self._scope = Scope(sequence, creature, sight, hearing)
        return self._scope

    def request(self, scope, tick):
        """Open a new local readout only on an explicit, current request."""
        if (scope is None or scope is not self._scope or
                not (scope.sight or scope.hearing)):
            return None
        session = self._pair.open(scope.creature, tick)
        if session is not None:
            self._session = session
        return session

    def _current(self, scope, session):
        return (scope is not None and scope is self._scope and
                session is not None and session is self._session)

    def add(self, scope, session, cue, tick):
        if (not self._current(scope, session) or type(cue) is not Cue or
                type(cue.source) is not str):
            return False
        if ((cue.source == "fixture-sight" and scope.sight) or
                (cue.source == "fixture-hearing" and scope.hearing)):
            return self._pair.add(session, cue, tick)
        return False

    def read(self, scope, session, tick):
        if not self._current(scope, session):
            return None
        status = self._pair.availability(session, tick)
        if status is None:
            return None
        return Readout(status.sight if scope.sight else "unavailable",
                       status.hearing if scope.hearing else "unavailable",
                       status.pairing)

    def read_source(self, scope, session, tick, source):
        """Explicitly project one channel, with no other channel or pair status."""
        if type(source) is not str or source not in ("sight", "hearing"):
            return None
        status = self.read(scope, session, tick)
        if status is None:
            return None
        return SourceReadout(source, status.sight if source == "sight" else status.hearing)

    def close(self, scope, session):
        if not self._current(scope, session):
            return False
        self._session = None
        return self._pair.close(session)


def main():
    """Run one fixed lifecycle after an explicit sight/hearing demo request."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", action="store_true", help="run the local fixture")
    parser.add_argument("--focus", choices=("sight", "hearing"),
                        help="show only the chosen synthetic status")
    args = parser.parse_args()
    if not args.request:
        return
    replay = ScopedPerceptionReplay()
    scope = replay.observe(0, "fixture-guide", sight=True, hearing=True)
    session = replay.request(scope, 0)
    sight = Cue("fixture-sight", 0, 1, "bright-shape")
    hearing = Cue("fixture-hearing", 0, 2, "short-tone")
    replay.add(scope, session, sight, 1)
    replay.add(scope, session, hearing, 2)
    def print_readout(current_scope, current_session):
        if args.focus is None:
            status = replay.read(current_scope, current_session, 2)
        else:
            status = replay.read_source(current_scope, current_session, 2, args.focus)
        print(json.dumps(asdict(status)))

    print_readout(scope, session)
    limited = replay.observe(1, "fixture-guide", sight=True, hearing=False)
    selected = replay.request(limited, 2)
    print_readout(limited, selected)


if __name__ == "__main__":
    main()
