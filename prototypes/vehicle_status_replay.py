"""BP8 offline replay: explicit status read for a selected moving creature."""

import argparse
from dataclasses import dataclass
import json


@dataclass(frozen=True, eq=False)
class Selection:
    vehicle: str
    tick: int


class VehicleStatusReplay:
    """Local fixture only. Does not accept or emit vehicle commands."""

    def __init__(self):
        self._selection = self._sample = None
        self._clock = self._newest = -1

    def _advance(self, tick):
        if type(tick) is not int or tick < 0 or tick < self._clock:
            return False
        self._clock = tick
        return True

    def select(self, vehicle, tick):
        if not isinstance(vehicle, str) or not vehicle.strip() or not self._advance(tick):
            return None
        self._selection = Selection(vehicle, tick)
        self._newest = tick
        self._sample = None
        return self._selection

    def observe(self, selection, observed, now, reachable, status):
        if selection is None or selection is not self._selection or not self._advance(now):
            return False
        if (type(observed) is not int
                or not selection.tick < observed <= now
                or observed < self._newest):
            return False
        usable = (reachable is True and type(status) is str
                  and status in ("warming", "idle", "stopped"))
        if observed == self._newest:
            if self._sample is None or (usable and self._sample[1] == status):
                return False
            # Capture order cannot resolve a conflict within one tick.
            # Retire this reading; only a newer capture can show status again.
            self._sample = None
            return True
        self._newest = observed
        self._sample = (observed, status) if usable and now - observed <= 5 else None
        return True

    def read(self, selection, now):
        if selection is None or selection is not self._selection or not self._advance(now):
            return None
        sample = self._sample
        status = sample[1] if sample is not None and now - sample[0] <= 5 else "unavailable"
        return {"vehicle": selection.vehicle, "status": status, "simulated": True}

    def close(self, selection):
        if selection is None or selection is not self._selection:
            return False
        self._selection = self._sample = None
        return True

def demo():
    replay = VehicleStatusReplay()
    selection = replay.select("fixture-car", 100)
    readouts = []
    for acquired, now, reachable, status in (
        (101, 101, True, "warming"),
        (101, 102, False, "warming"),
        (101, 103, True, "warming"),
        (102, 103, True, "idle"),
    ):
        replay.observe(selection, acquired, now, reachable, status)
        readouts.append(replay.read(selection, now))
    return {"readouts": readouts, "action": None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=["observation-conflict"])
    parser.parse_args()
    print(json.dumps(demo(), sort_keys=True))
