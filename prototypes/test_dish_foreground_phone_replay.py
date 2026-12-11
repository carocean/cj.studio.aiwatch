"""Tests of selected foreground receiver vs transport receipt (offline only)."""

import json
from pathlib import Path
import subprocess
import sys
import unittest
from dataclasses import replace

from dish_preview_replay import DishPreviewReplay
from test_dish_preview_replay import NOODLES, SCOPE, SOUP


class ForegroundPhoneTest(unittest.TestCase):
    def setUp(self):
        self.replay = DishPreviewReplay(**SCOPE)
        for dish in (SOUP, NOODLES):
            self.replay.update_menu(restaurant=SCOPE["restaurant"], dish=dish)
        self.watch = self.replay.show_on_watch(**SCOPE, dish_id="soup", revision=1)
        self.phone = self.select()

    def select(self, receiver="phone-A", explicit=True):
        return self.replay.select_foreground_phone(**SCOPE, receiver=receiver, explicit=explicit)

    def prepare(self, **options):
        return self.replay.prepare_display(**SCOPE, **{
            "session": self.phone, "view": self.watch["view"], "explicit": True, **options})

    def call(self, operation, offer, **options):
        return getattr(self.replay, operation)(**{
            **SCOPE, "session": self.phone, "offer": offer, **options})

    def role(self, sequence, role="service-display", foreground=True, **overrides):
        return self.replay.observe_phone_role(**{
            **SCOPE, "session": self.phone, "sequence": sequence,
            "foreground": foreground, "role": role, **overrides,
        })

    def test_current_input_role_cannot_inherit_an_acknowledged_display_offer(self):
        old = self.prepare()
        self.assertTrue(self.call("acknowledge_transport", old))
        self.assertTrue(self.role(2, "text-input"))
        self.assertIsNone(self.prepare())
        self.assertIsNone(self.call("render_foreground", old))
        self.assertFalse(self.role(1))
        self.assertFalse(self.role(2))
        self.assertIsNone(self.prepare())
        self.assertTrue(self.role(3))
        self.assertIsNone(self.call("render_foreground", old))
        fresh = self.prepare()
        self.assertTrue(self.call("acknowledge_transport", fresh))
        self.assertEqual(self.call("render_foreground", fresh)["dish_id"], "soup")

    def test_background_receiver_does_not_render_or_accept_stale_role(self):
        old = self.phone
        self.phone = self.select()
        offer = self.prepare()
        self.assertFalse(self.role(10, "text-input", session=old))
        self.assertFalse(self.role(True, "text-input"))
        self.assertFalse(self.role(1, "screen-mirror"))
        self.assertTrue(self.call("acknowledge_transport", offer))
        self.assertTrue(self.role(1, foreground=False))
        self.assertIsNone(self.call("render_foreground", offer))
        self.assertIsNone(self.prepare())
        self.assertTrue(self.role(2))
        self.assertIsNone(self.prepare(explicit=False))
        self.assertIsNone(self.call("render_foreground", offer))

    def test_ack_is_not_render_and_explicit_foreground_card_is_one_shot(self):
        offer = self.prepare()
        self.assertFalse(hasattr(offer, "ingredients"))
        self.assertIsNone(self.call("render_foreground", offer))
        self.assertIs(self.call("acknowledge_transport", offer), True)
        self.assertIs(self.call("acknowledge_transport", offer), True)
        legacy = self.replay.preview_on_phone(**SCOPE, view=self.watch["view"])
        self.assertEqual(self.call("render_foreground", offer),
                         {**legacy, "event": "foreground_phone_dish_preview"})
        self.assertIsNone(self.call("render_foreground", offer))

    def test_only_explicit_current_choice_can_prepare(self):
        self.assertIsNone(self.select(explicit=1))
        self.assertIsNone(self.prepare(explicit=False))
        for change in ({"view": True}, {"lifetime": False}, {"lifetime": 61},
                       {"session": replace(self.phone)}):
            self.assertIsNone(self.prepare(**change))

    def test_retiring_and_reconnecting_same_receiver_does_not_retarget(self):
        offer = self.prepare()
        self.assertTrue(self.call("acknowledge_transport", offer))
        self.assertTrue(self.replay.retire_phone(**SCOPE, session=self.phone))
        self.assertIsNone(self.call("render_foreground", offer))
        old = self.phone
        self.phone = self.select()
        self.assertNotEqual(old.generation, self.phone.generation)
        self.assertFalse(self.call("acknowledge_transport", offer))
        self.assertIsNone(self.call("render_foreground", offer, session=old))
        current = self.prepare()
        self.assertFalse(self.call("acknowledge_transport", current, session=old))
        self.assertTrue(self.call("acknowledge_transport", current))
        self.assertEqual(self.call("render_foreground", current)["dish_id"], "soup")

    def test_offer_replacement_and_cancellation_invalidate_late_events(self):
        old = self.prepare()
        self.assertTrue(self.call("acknowledge_transport", old))
        new = self.prepare()
        self.assertFalse(self.call("acknowledge_transport", old))
        self.assertIsNone(self.call("render_foreground", old))
        self.assertIsNone(self.call("render_foreground", new))
        self.assertTrue(self.call("acknowledge_transport", new))
        self.assertTrue(self.call("cancel_display", new))
        self.assertIsNone(self.call("render_foreground", new))

    def test_expiry_boundary_rechecks_delayed_ack_and_render(self):
        offer = self.prepare(lifetime=3)
        self.replay.advance(2)
        self.assertTrue(self.call("acknowledge_transport", offer))
        self.replay.advance(1)
        self.assertIsNone(self.call("render_foreground", offer))
        self.assertFalse(self.call("acknowledge_transport", offer))
        with self.assertRaises(ValueError):
            self.replay.advance(-1)

    def test_equal_sequence_foreground_conflict_retires_offer_until_newer_proof(self):
        self.assertTrue(self.role(2))
        old = self.prepare()
        self.assertTrue(self.call("acknowledge_transport", old))
        self.assertFalse(self.role(2, foreground=False))
        self.assertIsNone(self.call("render_foreground", old))
        self.assertFalse(self.role(2))
        self.assertIsNone(self.prepare())
        self.assertFalse(self.role(1))
        self.assertTrue(self.role(3))
        self.assertIsNone(self.call("render_foreground", old))
        fresh = self.prepare()
        self.assertTrue(self.call("acknowledge_transport", fresh))
        self.assertEqual(self.call("render_foreground", fresh)["dish_id"], "soup")

    def test_foreground_reconnect_cli_only_renders_fresh_explicit_read(self):
        cli = Path(__file__).with_name("dish_preview_replay.py")
        out = subprocess.check_output(
            [sys.executable, "-B", str(cli), "--show", "--foreground-reconnect"],
            text=True,
        )
        events = [json.loads(line) for line in out.splitlines()]
        self.assertEqual([e["event"] for e in events], [
            "watch_dish_preview", "foreground_receiver_replay",
            "foreground_phone_dish_preview",
        ])
        self.assertEqual(events[1], {
            "event": "foreground_receiver_replay",
            "old_offer_rendered": False, "resumed_without_request": False,
        })
        self.assertEqual(events[-1]["dish_id"], "demo-soup")
        self.assertEqual(set(events[-1]), {
            "event", "dish_id", "revision", "title", "image_ref",
            "ingredients", "monthly_sales", "rating_tenths", "price_fen",
        })

    def test_watch_change_after_transport_cannot_render_another_dish(self):
        offer = self.prepare()
        self.assertTrue(self.call("acknowledge_transport", offer))
        self.replay.show_on_watch(**SCOPE, dish_id="noodles", revision=1)
        self.assertIsNone(self.call("render_foreground", offer))

    def test_new_edition_after_transport_and_wrong_venue_cannot_render(self):
        offer = self.prepare()
        self.assertFalse(self.call("acknowledge_transport", offer, restaurant="another"))
        self.assertTrue(self.call("acknowledge_transport", offer))
        self.assertIsNone(self.call("render_foreground", offer, restaurant="another"))
        self.assertIsNone(self.call("render_foreground", replace(offer)))
        self.replay.update_menu(restaurant=SCOPE["restaurant"], dish=replace(SOUP, revision=2))
        self.assertIsNone(self.call("render_foreground", offer))


if __name__ == "__main__":
    unittest.main()
