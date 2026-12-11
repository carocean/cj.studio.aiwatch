import unittest

from cafe_text_replay import CafeReplay, Membership, Message


class CafeTests(unittest.TestCase):
    def setUp(self):
        self.replay = CafeReplay()
        self.member = self.replay.enter_fixture("cafe-a")
        self.greeting = Message("cafe-a", "m1", "你好", "guest")

    def test_read_does_not_enable_composing_or_send(self):
        self.assertEqual(self.replay.view()["surface"], "avatar")
        self.assertFalse(self.replay.compose(self.member))
        self.assertTrue(self.replay.read(self.member))
        self.assertTrue(self.replay.receive_fixture(self.member, self.greeting))
        self.assertFalse(self.replay.send_explicitly(self.member, "m2", "你好"))
        view = self.replay.view()
        self.assertFalse(view["composer"])
        self.assertEqual(len(view["lines"]), 1)
        self.assertEqual(view["local_send_events"], 0)

    def test_explicit_write_and_send_keep_same_conversation(self):
        self.replay.read(self.member)
        self.replay.receive_fixture(self.member, self.greeting)
        self.assertTrue(self.replay.compose(self.member))
        self.assertTrue(self.replay.view()["composer"])
        self.assertEqual(self.replay.view()["local_send_events"], 0)
        self.assertFalse(self.replay.send_explicitly(self.member, "m2", " "))
        self.assertTrue(self.replay.send_explicitly(self.member, "m2", "你好"))
        self.assertFalse(self.replay.send_explicitly(self.member, "m2", "你好"))
        view = self.replay.view()
        self.assertEqual([item["event_id"] for item in view["lines"]], ["m1", "m2"])
        self.assertEqual(view["local_send_events"], 1)

    def test_dismiss_reopen_keeps_order_but_not_composer(self):
        self.replay.read(self.member)
        self.replay.receive_fixture(self.member, self.greeting)
        self.replay.compose(self.member)
        self.replay.dismiss()
        self.assertEqual(self.replay.view()["lines"], [])
        self.assertTrue(self.replay.receive_fixture(
            self.member, Message("cafe-a", "m2", "回来了吗？", "guest"),
        ))
        self.assertTrue(self.replay.read(self.member))
        self.assertEqual([v["event_id"] for v in self.replay.view()["lines"]], ["m1", "m2"])
        self.assertFalse(self.replay.view()["composer"])

    def test_duplicate_or_different_venue_does_not_render(self):
        self.replay.read(self.member)
        self.assertTrue(self.replay.receive_fixture(self.member, self.greeting))
        self.assertFalse(self.replay.receive_fixture(self.member, self.greeting))
        self.assertFalse(self.replay.receive_fixture(
            self.member, Message("cafe-b", "m2", "错店", "guest"),
        ))
        self.assertEqual(len(self.replay.view()["lines"]), 1)

    def test_foreign_same_venue_epoch_cannot_open_or_change_surface(self):
        other = CafeReplay()
        foreign = other.enter_fixture("cafe-a")
        self.assertEqual(foreign, self.member)
        self.assertIsNot(foreign, self.member)

        self.assertFalse(self.replay.read(foreign))
        self.assertEqual(self.replay.view()["surface"], "avatar")
        self.assertTrue(self.replay.read(self.member))
        self.assertFalse(self.replay.compose(foreign))
        self.assertFalse(self.replay.view()["composer"])
        self.assertTrue(self.replay.compose(self.member))
        self.assertFalse(self.replay.read(foreign))
        self.assertTrue(self.replay.view()["composer"])

    def test_equal_looking_token_neither_injects_nor_sends(self):
        copy = Membership(self.member.venue, self.member.epoch)
        self.assertEqual(copy, self.member)
        self.assertTrue(self.replay.read(self.member))
        self.assertFalse(self.replay.receive_fixture(copy, self.greeting))
        self.assertEqual(self.replay.view()["lines"], [])
        self.assertTrue(self.replay.receive_fixture(self.member, self.greeting))
        self.assertTrue(self.replay.compose(self.member))
        self.assertFalse(self.replay.send_explicitly(copy, "m2", "wrong scope"))
        self.assertEqual(self.replay.view()["local_send_events"], 0)
        self.assertTrue(self.replay.send_explicitly(self.member, "m2", "fixture"))
        self.assertEqual(self.replay.view()["local_send_events"], 1)
        self.assertEqual(
            [line["text"] for line in self.replay.view()["lines"]],
            ["你好", "fixture"],
        )

    def test_left_venue_cannot_reopen_or_apply_late_event(self):
        self.replay.read(self.member)
        self.replay.receive_fixture(self.member, self.greeting)
        self.replay.leave()
        self.assertFalse(self.replay.read(self.member))
        self.assertFalse(self.replay.receive_fixture(self.member, self.greeting))
        fresh = self.replay.enter_fixture("cafe-a")
        self.assertTrue(self.replay.read(fresh))
        self.assertFalse(self.replay.receive_fixture(self.member, self.greeting))
        self.assertEqual(self.replay.view()["lines"], [])


if __name__ == "__main__":
    unittest.main()
