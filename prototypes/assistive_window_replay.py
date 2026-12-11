"""BP3 synthetic selected PAD/PC interaction-window replay, with no transport."""

from dataclasses import dataclass


@dataclass(frozen=True, eq=False)
class Receiver:
    kind: str


@dataclass(frozen=True, eq=False)
class Window:
    receiver: Receiver
    scene: str
    allows_writing: bool


class AssistiveWindowReplay:
    def __init__(self):
        self._receiver = None
        self._window = None

    def select(self, kind, *, explicit):
        """A request names the receiver; no default or silent failover."""
        if explicit is not True or kind not in ("PAD", "PC"):
            return None
        self._receiver = Receiver(kind)
        self._window = None
        return self._receiver

    def disconnect(self, receiver):
        if receiver is not None and receiver is self._receiver:
            self._receiver = self._window = None
            return True
        return False

    def prepare(self, receiver, scene, *, mode, explicit):
        """Generate metadata only, never a connection, render, or write."""
        if (receiver is None or receiver is not self._receiver
                or explicit is not True or type(scene) is not str
                or not scene.strip() or len(scene) > 64
                or mode not in ("display", "write")):
            return None
        self._window = Window(receiver, scene, mode == "write")
        return self._window

    def dismiss(self, receiver, window, *, explicit):
        """Withdraw the current window without changing the receiver selection."""
        if explicit is not True or self.resolve(receiver, window) is None:
            return False
        self._window = None
        return True

    def resolve(self, receiver, window):
        if (receiver is not None and receiver is self._receiver
                and window is not None and window is self._window):
            return window
        return None
