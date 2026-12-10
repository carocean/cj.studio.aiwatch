"""Offline BP6 watch-to-phone dish preview; no real display or order."""
import argparse
from dataclasses import dataclass
import json
from typing import Optional


@dataclass(frozen=True)
class DishEdition:
    dish_id: str
    revision: int
    title: str
    image_ref: str
    ingredients: tuple[str, ...]
    monthly_sales: int
    rating_tenths: int
    price_fen: int


class DishPreviewReplay:
    """One fixture owner, one restaurant menu, and one active watch view."""

    def __init__(self, *, owner: str, restaurant: str):
        self._scope = (owner, restaurant)
        self._menu: dict[str, DishEdition] = {}
        self._view: Optional[tuple[int, DishEdition, int]] = None
        self._next_view = 1

    def update_menu(self, *, restaurant: str, dish: DishEdition) -> bool:
        """Install only newer fixture editions for this restaurant."""
        if restaurant != self._scope[1]:
            return False
        previous = self._menu.get(dish.dish_id)
        if previous is not None and dish.revision <= previous.revision:
            return False
        self._menu[dish.dish_id] = dish
        if self._view is not None and self._view[1].dish_id == dish.dish_id:
            self._view = None
        return True

    def _render_watch(self) -> dict:
        view, dish, zoom = self._view
        return {"event": "watch_dish_preview", "view": view, "title": dish.title,
                "image_ref": dish.image_ref, "zoom": zoom}

    def show_on_watch(self, *, owner: str, restaurant: str,
                      dish_id: str, revision: int) -> Optional[dict]:
        if (owner, restaurant) != self._scope:
            return None
        dish = self._menu.get(dish_id)
        if dish is None or dish.revision != revision:
            return None
        self._view = (self._next_view, dish, 1)
        self._next_view += 1
        return self._render_watch()

    def zoom_on_watch(self, *, owner: str, restaurant: str,
                      view: int, zoom: int) -> Optional[dict]:
        if ((owner, restaurant) != self._scope or self._view is None
                or self._view[0] != view or type(zoom) is not int
                or not 1 <= zoom <= 3):
            return None
        self._view = (view, self._view[1], zoom)
        return self._render_watch()

    def preview_on_phone(self, *, owner: str, restaurant: str,
                         view: int) -> Optional[dict]:
        """Return display data only in response to the owner's explicit request."""
        if ((owner, restaurant) != self._scope or self._view is None
                or self._view[0] != view):
            return None
        dish = self._view[1]
        return {"event": "phone_dish_preview", "dish_id": dish.dish_id,
                "revision": dish.revision, "title": dish.title,
                "image_ref": dish.image_ref, "ingredients": list(dish.ingredients),
                "monthly_sales": dish.monthly_sales,
                "rating_tenths": dish.rating_tenths, "price_fen": dish.price_fen}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--zoom", type=int, choices=range(1, 4))
    parser.add_argument("--phone", action="store_true")
    args = parser.parse_args()
    if not args.show and (args.zoom is not None or args.phone):
        parser.error("--zoom and --phone need an explicit --show")
    scope = {"owner": "demo-owner", "restaurant": "demo-restaurant"}
    replay = DishPreviewReplay(**scope)
    replay.update_menu(restaurant=scope["restaurant"], dish=DishEdition(
        "demo-soup", 1, "Gruffalo Shit", "fixture:demo-soup",
        ("meatballs", "broth"), 48, 34, 5600))
    events = []
    if args.show:
        watch = replay.show_on_watch(**scope, dish_id="demo-soup", revision=1)
        events.append(watch)
        if args.zoom is not None:
            events.append(replay.zoom_on_watch(**scope, view=watch["view"], zoom=args.zoom))
        if args.phone:
            events.append(replay.preview_on_phone(**scope, view=watch["view"]))
    for event in events:
        print(json.dumps(event, sort_keys=True))


if __name__ == "__main__":
    main()
