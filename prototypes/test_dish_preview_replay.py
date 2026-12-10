"""Offline regressions for the BP6 read-only dish screen handoff."""
from dataclasses import replace
from pathlib import Path
import json
import subprocess
import sys
import unittest

from dish_preview_replay import DishEdition, DishPreviewReplay


SCOPE = {"owner": "fixture-owner", "restaurant": "fixture-restaurant"}
SOUP = DishEdition("soup", 1, "Soup", "fixture:soup", ("broth",), 41, 34, 5600)
NOODLES = DishEdition("noodles", 1, "Noodles", "fixture:noodles", ("wheat",), 25, 42, 2800)


class DishPreviewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.replay = DishPreviewReplay(**SCOPE)
        for dish in (SOUP, NOODLES):
            self.replay.update_menu(restaurant=SCOPE["restaurant"], dish=dish)

    def show(self, dish=SOUP):
        return self.replay.show_on_watch(**SCOPE, dish_id=dish.dish_id,
                                         revision=dish.revision)

    def test_watch_and_zoom_are_visual_only_until_phone_request(self):
        self.assertIsNone(self.replay.preview_on_phone(**SCOPE, view=1))
        watch = self.show()
        zoomed = self.replay.zoom_on_watch(**SCOPE, view=watch["view"], zoom=2)
        self.assertEqual(zoomed, {"event": "watch_dish_preview", "view": watch["view"],
                                  "title": "Soup", "image_ref": "fixture:soup", "zoom": 2})
        phone = self.replay.preview_on_phone(**SCOPE, view=watch["view"])
        self.assertEqual(phone, {"event": "phone_dish_preview", "dish_id": "soup",
                                 "revision": 1, "title": "Soup", "image_ref": "fixture:soup",
                                 "ingredients": ["broth"], "monthly_sales": 41,
                                 "rating_tenths": 34, "price_fen": 5600})

    def test_late_previous_watch_request_does_not_retarget_new_dish(self):
        old = self.show()
        fresh = self.show(NOODLES)
        self.assertIsNone(self.replay.zoom_on_watch(**SCOPE, view=old["view"], zoom=2))
        self.assertIsNone(self.replay.preview_on_phone(**SCOPE, view=old["view"]))
        self.assertEqual(self.replay.preview_on_phone(**SCOPE, view=fresh["view"])["dish_id"],
                         "noodles")

    def test_new_edition_invalidates_only_its_active_watch_view(self):
        watch = self.show()
        self.assertTrue(self.replay.update_menu(restaurant=SCOPE["restaurant"],
                                                dish=replace(NOODLES, revision=2)))
        self.assertIsNotNone(self.replay.preview_on_phone(**SCOPE, view=watch["view"]))
        corrected = replace(SOUP, revision=2, ingredients=("mushrooms",))
        self.assertTrue(self.replay.update_menu(restaurant=SCOPE["restaurant"], dish=corrected))
        self.assertFalse(self.replay.update_menu(restaurant=SCOPE["restaurant"], dish=SOUP))
        self.assertIsNone(self.replay.preview_on_phone(**SCOPE, view=watch["view"]))
        self.assertIsNone(self.show())
        fresh = self.show(corrected)
        self.assertEqual(self.replay.preview_on_phone(**SCOPE, view=fresh["view"])["ingredients"],
                         ["mushrooms"])
        self.assertIsNone(self.replay.preview_on_phone(**SCOPE, view=watch["view"]))

    def test_scope_mismatch_cannot_show_update_zoom_or_request_phone(self):
        watch = self.show()
        for scope in ({**SCOPE, "owner": "other"}, {**SCOPE, "restaurant": "other"}):
            self.assertIsNone(self.replay.show_on_watch(**scope, dish_id="noodles", revision=1))
            self.assertIsNone(self.replay.zoom_on_watch(**scope, view=watch["view"], zoom=3))
            self.assertIsNone(self.replay.preview_on_phone(**scope, view=watch["view"]))
        self.assertFalse(self.replay.update_menu(restaurant="other", dish=replace(SOUP, revision=3)))
        self.assertEqual(self.replay.preview_on_phone(**SCOPE, view=watch["view"])["revision"], 1)

    def test_cli_only_emits_phone_preview_on_explicit_handoff(self):
        entry = Path(__file__).with_name("dish_preview_replay.py")
        for flags, expected in (([], []),
                                (["--show", "--zoom", "2"], ["watch_dish_preview"] * 2),
                                (["--show", "--phone"], ["watch_dish_preview",
                                                         "phone_dish_preview"])):
            result = subprocess.run([sys.executable, str(entry), *flags],
                                    capture_output=True, text=True, check=True)
            self.assertEqual([json.loads(x)["event"] for x in result.stdout.splitlines()], expected)
        rejected = subprocess.run([sys.executable, str(entry), "--phone"],
                                  capture_output=True, text=True)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual(rejected.stdout, "")


if __name__ == "__main__":
    unittest.main()
