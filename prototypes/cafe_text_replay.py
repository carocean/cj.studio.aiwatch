"""Offline state replay of AIWatch BP page 7, not a shared room service."""
from dataclasses import asdict, dataclass
import json


@dataclass(frozen=True)
class Membership:
    venue: str
    epoch: int


@dataclass(frozen=True)
class Message:
    venue: str
    event_id: str
    text: str
    author: str


class CafeReplay:
    def __init__(self):
        self._membership = None
        self._epoch = 0
        self._messages = {}
        self._sent_ids = set()
        self.mode = "avatar"

    def enter_fixture(self, venue):
        self._epoch += 1
        self._membership = Membership(venue, self._epoch)
        self._messages.clear()
        self._sent_ids.clear()
        self.mode = "avatar"
        return self._membership

    def leave(self):
        self._membership = None
        self._messages.clear()
        self._sent_ids.clear()
        self.mode = "avatar"

    def dismiss(self):
        self.mode = "avatar"

    def read(self, membership):
        if not self.holds_fixture_membership(membership):
            return False
        self.mode = "read"
        return True

    def compose(self, membership):
        if not self.holds_fixture_membership(membership) or self.mode != "read":
            return False
        self.mode = "write"
        return True

    def holds_fixture_membership(self, membership):
        """Exact current fixture token, not equal-looking venue/epoch fields."""
        return membership is not None and membership is self._membership

    def receive_fixture(self, membership, message):
        if (
            not self.holds_fixture_membership(membership)
            or message.venue != membership.venue
            or message.event_id in self._messages
        ):
            return False
        self._messages[message.event_id] = message
        return True

    def send_explicitly(self, membership, event_id, text):
        if not self.holds_fixture_membership(membership) or self.mode != "write" or not text.strip():
            return False
        message = Message(membership.venue, event_id, text, "self")
        if not self.receive_fixture(membership, message):
            return False
        self._sent_ids.add(event_id)
        return True

    def view(self):
        return {
            "surface": self.mode,
            "composer": self.mode == "write",
            "lines": (
                [] if self.mode == "avatar"
                else [asdict(v) for v in self._messages.values()]
            ),
            "local_send_events": len(self._sent_ids),
        }


if __name__ == "__main__":
    replay = CafeReplay()
    venue = replay.enter_fixture("cafe-a")
    original = replay.view()
    replay.read(venue)
    greeting = Message("cafe-a", "one", "今天有人来试椰奶拿铁吗？", "guest")
    replay.receive_fixture(venue, greeting)
    replay.receive_fixture(venue, greeting)
    reading = replay.view()
    replay.compose(venue)
    composing = replay.view()
    replay.send_explicitly(venue, "two", "我在。")
    sent = replay.view()
    replay.dismiss()
    replay.read(venue)
    print(json.dumps({
        "home": original, "reading": reading, "composing": composing,
        "sent": sent, "reopened": replay.view()
    }, ensure_ascii=False, indent=2))
