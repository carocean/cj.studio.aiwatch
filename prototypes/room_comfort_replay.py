"""Offline BP8 room-comfort replay, with no appliance control."""
import argparse
from dataclasses import dataclass
import json
from typing import Optional


@dataclass(frozen=True)
class RoomReading:
    room: str
    temperature_c: int


class RoomComfortReplay:
    """Replay one explicitly supplied cue, observation and cooling preference."""

    def __init__(self, owner: str, room: str, preferred_c: int):
        self._scope = (owner, room)
        self._preferred_c = preferred_c
        self._reading: Optional[RoomReading] = None
        self._cue_issued = False

    def offer_notice(self, reading: RoomReading) -> Optional[dict]:
        """The fixture supplies the notice decision, not a temperature policy."""
        if reading.room != self._scope[1] or self._cue_issued:
            return None
        self._cue_issued = True
        self._reading = reading
        return {"event": "room_notice_available"}

    def speak(self, *, owner: str, room: str) -> Optional[dict]:
        if (owner, room) != self._scope or self._reading is None:
            return None
        reading = self._reading
        self._reading = None
        return {"event": "room_temperature_read",
                "temperature_c": reading.temperature_c}

    def dismiss_notice(self, *, owner: str, room: str) -> Optional[dict]:
        """Explicitly retire the pending cue without exposing its reading."""
        if (owner, room) != self._scope or self._reading is None:
            return None
        self._reading = None
        return {"event": "room_notice_dismissed"}

    def preview_cooling(self, *, owner: str, room: str) -> Optional[dict]:
        """A separate explicit request returns an inert description."""
        if (owner, room) != self._scope:
            return None
        return {"event": "cooling_preview",
                "preferred_temperature_c": self._preferred_c,
                "appliance_action_executed": False}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dismiss", action="store_true",
                        help="dismiss the pending notice before any read")
    parser.add_argument("--speak", action="store_true",
                        help="replay the explicit request to hear the room reading")
    parser.add_argument("--preview-cooling", action="store_true",
                        help="replay a separate request for an inert cooling preview")
    args = parser.parse_args()

    scope = {"owner": "demo-owner", "room": "demo-room"}
    replay = RoomComfortReplay(**scope, preferred_c=22)
    events = [replay.offer_notice(RoomReading("demo-room", temperature_c=31))]
    if args.dismiss:
        events.append(replay.dismiss_notice(**scope))
    if args.speak:
        reading = replay.speak(**scope)
        if reading is not None:
            events.append(reading)
    if args.preview_cooling:
        events.append(replay.preview_cooling(**scope))
    for event in events:
        print(json.dumps(event, sort_keys=True))


if __name__ == "__main__":
    main()
