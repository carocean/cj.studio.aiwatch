import unittest

from assistive_window_replay import AssistiveWindowReplay, Receiver, Window


class AssistiveWindowTests(unittest.TestCase):
    def test_watch_first_and_padding_does_not_grant_writing(self):
        replay = AssistiveWindowReplay()
        self.assertIsNone(replay.select("PAD", explicit=False))
        self.assertIsNone(replay.select("phone", explicit=True))
        self.assertIsNone(replay.prepare(None, "fixture", mode="display", explicit=True))
        pad = replay.select("PAD", explicit=True)
        display = replay.prepare(pad, "fixture", mode="display", explicit=True)
        self.assertIs(replay.resolve(pad, display), display)
        self.assertFalse(display.allows_writing)
        self.assertIsNone(replay.prepare(pad, "fixture", mode="write", explicit=False))
        self.assertIs(replay.resolve(pad, display), display)
        writing = replay.prepare(pad, "fixture", mode="write", explicit=True)
        self.assertTrue(writing.allows_writing)
        self.assertIsNone(replay.resolve(pad, display))

    def test_selection_and_disconnect_invalidate_previous_windows(self):
        replay = AssistiveWindowReplay()
        pad = replay.select("PAD", explicit=True)
        old = replay.prepare(pad, "fixture", mode="write", explicit=True)
        pc = replay.select("PC", explicit=True)
        self.assertIsNone(replay.resolve(pc, old))
        self.assertIsNone(replay.resolve(pad, old))
        self.assertFalse(replay.disconnect(pad))
        current = replay.prepare(pc, "fixture", mode="display", explicit=True)
        self.assertIsNone(replay.resolve(Receiver("PC"), current))
        self.assertIsNone(replay.resolve(pc, Window(pc, "fixture", False)))
        self.assertIs(replay.resolve(pc, current), current)
        self.assertTrue(replay.disconnect(pc))
        self.assertIsNone(replay.resolve(pc, current))
        self.assertIsNone(replay.prepare(pc, "fixture", mode="display", explicit=True))
        self.assertIsNot(replay.select("PC", explicit=True), pc)

    def test_explicit_dismissal_keeps_selection_but_never_revives_window(self):
        from assistive_window_renderer import render_display

        replay = AssistiveWindowReplay()
        pad = replay.select("PAD", explicit=True)
        pc = replay.select("PC", explicit=True)
        current = replay.prepare(pc, "fixture", mode="display", explicit=True)

        self.assertFalse(replay.dismiss(pad, current, explicit=True))
        self.assertFalse(replay.dismiss(pc, current, explicit=False))
        self.assertFalse(replay.dismiss(pc, Window(pc, "fixture", False), explicit=True))
        self.assertIsNotNone(render_display(replay, pc, current, summary="Synthetic"))
        self.assertTrue(replay.dismiss(pc, current, explicit=True))
        self.assertIsNone(render_display(replay, pc, current, summary="Synthetic"))
        self.assertFalse(replay.dismiss(pc, current, explicit=True))

        replacement = replay.prepare(pc, "replacement", mode="display", explicit=True)
        self.assertFalse(replay.dismiss(pc, current, explicit=True))
        self.assertIsNotNone(render_display(replay, pc, replacement, summary="Synthetic"))
        self.assertTrue(replay.disconnect(pc))
        self.assertFalse(replay.dismiss(pc, replacement, explicit=True))
