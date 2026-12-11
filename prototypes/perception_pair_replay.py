"""BP3/BP5: pair explicitly supplied synthetic sight and hearing cue metadata."""

from dataclasses import dataclass


@dataclass(frozen=True, eq=False)
class Session:
    creature: str
    opened: int


@dataclass(frozen=True)
class Cue:
    source: str
    sequence: int
    captured: int
    label: str


@dataclass(frozen=True)
class Pair:
    creature: str
    sight: Cue
    hearing: Cue
    skew: int
    simulated: bool = True


@dataclass(frozen=True)
class Availability:
    """One synthetic, content-free status projection."""
    sight: str
    hearing: str
    pairing: str
    simulated: bool = True


# Deliberately no paths, pixel/audio data, device identifiers, or arbitrary labels.
_LABELS = {
    "fixture-sight": frozenset(("bright-shape", "moving-shape")),
    "fixture-hearing": frozenset(("short-tone", "steady-tone")),
}
_MAX_AGE = 5
_MAX_SKEW = 2


class PerceptionPairReplay:
    """One explicit, synthetic session and at most one current cue per source."""

    def __init__(self):
        self._session = None
        self._clock = -1
        self._latest = {}

    def _current_time(self, tick):
        return type(tick) is int and tick >= 0 and tick >= self._clock

    def open(self, creature, tick):
        if type(creature) is not str or not creature.strip() or not self._current_time(tick):
            return None
        self._clock = tick
        self._session = Session(creature, tick)
        self._latest.clear()
        return self._session

    def add(self, session, cue, received):
        if (session is None or session is not self._session or
                not self._current_time(received) or type(cue) is not Cue):
            return False
        if (type(cue.source) is not str or cue.source not in _LABELS or
                type(cue.label) is not str or cue.label not in _LABELS[cue.source] or
                type(cue.sequence) is not int or cue.sequence < 0 or
                type(cue.captured) is not int or
                not session.opened <= cue.captured <= received):
            return False
        prior = self._latest.get(cue.source)
        if prior is not None and (cue.sequence <= prior.sequence or cue.captured < prior.captured):
            return False
        self._clock = received
        # Track the newest observation even when already too old to appear:
        # a late older delivery must not resurrect an earlier source state.
        self._latest[cue.source] = cue
        return True

    def availability(self, session, tick):
        """Read source availability without exposing either cue or label."""
        if session is None or session is not self._session or not self._current_time(tick):
            return None
        self._clock = tick
        sight = self._latest.get("fixture-sight")
        hearing = self._latest.get("fixture-hearing")

        def status(cue):
            if cue is None:
                return "missing"
            return "fresh" if tick - cue.captured <= _MAX_AGE else "expired"

        visual, audible = status(sight), status(hearing)
        pairing = "not-ready"
        if visual == audible == "fresh":
            pairing = ("ready" if abs(sight.captured - hearing.captured) <= _MAX_SKEW
                       else "out-of-window")
        return Availability(visual, audible, pairing)

    def read(self, session, tick):
        availability = self.availability(session, tick)
        if availability is None or availability.pairing != "ready":
            return None
        sight = self._latest["fixture-sight"]
        hearing = self._latest["fixture-hearing"]
        return Pair(session.creature, sight, hearing, abs(sight.captured - hearing.captured))

    def close(self, session):
        if session is None or session is not self._session:
            return False
        self._session = None
        self._latest.clear()
        return True


def main():
    """Print a deliberately explicit, local fixture without synthetic payloads."""
    from dataclasses import asdict
    import json

    replay = PerceptionPairReplay()
    session = replay.open("fixture", 0)
    replay.add(session, Cue("fixture-sight", 0, 2, "bright-shape"), 2)
    for tick in (2, 5, 6, 11):
        if tick == 5:
            replay.add(session, Cue("fixture-hearing", 0, tick, "short-tone"), tick)
        if tick == 6:
            replay.add(session, Cue("fixture-sight", 1, tick, "moving-shape"), tick)
        print(json.dumps({"tick": tick, **asdict(replay.availability(session, tick))}))


if __name__ == "__main__":
    main()
