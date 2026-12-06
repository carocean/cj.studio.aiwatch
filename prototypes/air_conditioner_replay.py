"""Deterministic, offline acceptance fixture for AIWatch BP page 8."""
from dataclasses import asdict, dataclass
import json

# Replay seconds only. Not a sensing or platform recommendation.
REPLAY_VERSION = "0.1.0"
MAX_AGE = 3
MAX_GAP = 5
MIN_OUTSIDE = 4


@dataclass(frozen=True)
class Rule:
    appliance: str
    message: str


@dataclass(frozen=True)
class Observation:
    appliance: str
    observed_at: int
    received_at: int
    relation: str  # inside, outside, or unknown


class Replay:
    def __init__(self, proposed_rule: Rule):
        self.rule = proposed_rule
        self.active = False
        self.confirmed_at = None
        self.armed = False
        self.watermark = None
        self.last_fresh_at = None
        self.outside_since = None

    def confirm(self, confirmed_at: int):
        """Start a new confirmation window on the observation replay clock."""
        if self.confirmed_at is not None and confirmed_at <= self.confirmed_at:
            raise ValueError("confirmation time must advance")
        self.confirmed_at = confirmed_at
        self.active = True
        self._reset()

    def cancel(self):
        self.active = False
        self._reset()

    def _reset(self):
        self.armed = False
        self.last_fresh_at = None
        self.outside_since = None

    def observe(self, event: Observation):
        if not self.active or event.appliance != self.rule.appliance:
            return None
        # Queued observations must not arm or reset a newly confirmed rule.
        if event.observed_at <= self.confirmed_at:
            return None
        age = event.received_at - event.observed_at
        if age < 0:
            return None
        if self.watermark is not None and event.observed_at <= self.watermark:
            return None
        self.watermark = event.observed_at
        if age > MAX_AGE or event.relation not in ("inside", "outside"):
            self._reset()
            return None
        if self.last_fresh_at is not None and event.observed_at - self.last_fresh_at > MAX_GAP:
            self._reset()
        self.last_fresh_at = event.observed_at
        if event.relation == "inside":
            self.armed = True
            self.outside_since = None
        elif self.armed:
            if self.outside_since is None:
                self.outside_since = event.observed_at
            elif event.observed_at - self.outside_since >= MIN_OUTSIDE:
                self._reset()
                return {
                    "action": "request_spoken_reminder",
                    "appliance": self.rule.appliance,
                    "message": self.rule.message,
                    "observed_at": event.observed_at,
                }
        return None


if __name__ == "__main__":
    # A fixture substitutes the proposal; no language model or real appliance.
    rule = Rule("demo-ac", "离开空调感应范围了，记得关空调。")
    replay = Replay(rule)
    replay.confirm(-1)
    items = [
        Observation("demo-ac", 0, 0, "inside"),
        Observation("demo-ac", 1, 1, "outside"),
        Observation("demo-ac", 5, 5, "outside"),
        Observation("demo-ac", 5, 5, "outside"),
        Observation("demo-ac", 6, 6, "outside"),
    ]
    out = [{"observation": asdict(item), "request": replay.observe(item)} for item in items]
    print(json.dumps({
        "replay_version": REPLAY_VERSION,
        "confirmed_rule": {**asdict(rule), "trigger": "confirmed_departure", "frequency": "once_per_departure"},
        "replay": out,
    }, ensure_ascii=False, indent=2))
