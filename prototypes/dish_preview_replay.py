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

@dataclass(frozen=True)
class PhoneSession:
    receiver: str
    generation: int


@dataclass(frozen=True)
class DisplayOffer:
    offer_id: int
    session: PhoneSession
    view: int
    dish_id: str
    edition: int
    expires_at: int




class DishPreviewReplay:
    """One fixture owner, one restaurant menu, and one active watch view."""

    def __init__(self, *, owner: str, restaurant: str):
        self._scope = (owner, restaurant)
        self._menu: dict[str, DishEdition] = {}
        self._view: Optional[tuple[int, DishEdition, int]] = None
        self._next_view = 1
        self._phone: Optional[PhoneSession] = None
        self._offer: Optional[DisplayOffer] = None
        self._acknowledged = False
        self._phone_observation = 0
        self._phone_can_display = False
        self._next_session = 1
        self._next_offer = 1
        self._tick = 0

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


    def select_foreground_phone(self, *, owner: str, restaurant: str,
                                receiver: str, explicit: bool) -> Optional[PhoneSession]:
        """Open a synthetic selected foreground session, with no real pairing."""
        if ((owner, restaurant) != self._scope or explicit is not True
                or type(receiver) is not str or not receiver or len(receiver) > 64):
            return None
        self._phone = PhoneSession(receiver, self._next_session)
        self._next_session += 1
        self._phone_observation = 0
        self._phone_can_display = True
        self._offer = None
        self._acknowledged = False
        return self._phone

    def observe_phone_role(self, *, owner: str, restaurant: str,
                           session: PhoneSession, sequence: int,
                           foreground: bool, role: str) -> bool:
        """Apply a trusted synthetic receiver observation; never select a receiver."""
        if ((owner, restaurant) != self._scope or session is None
                or session is not self._phone or type(sequence) is not int
                or sequence <= 0 or sequence < self._phone_observation
                or type(foreground) is not bool
                or type(role) is not str or role not in ("service-display", "text-input")):
            return False
        eligible = foreground and role == "service-display"
        if sequence == self._phone_observation:
            # A contradictory loss of eligibility cannot fall back to the
            # prior positive observation. Only a newer one can restore it.
            if not eligible:
                self._hold_phone_display()
            return False
        self._phone_observation = sequence
        self._phone_can_display = eligible
        if not eligible:
            self._hold_phone_display()
        return True

    def _hold_phone_display(self) -> None:
        self._phone_can_display = False
        self._offer = None
        self._acknowledged = False

    def retire_phone(self, *, owner: str, restaurant: str,
                     session: PhoneSession) -> bool:
        if ((owner, restaurant) != self._scope or session is not self._phone
                or session is None):
            return False
        self._phone = self._offer = None
        self._acknowledged = False
        return True

    def advance(self, ticks: int) -> None:
        """Advance trusted fixture time without accepting an external clock."""
        if type(ticks) is not int or ticks < 0:
            raise ValueError("expected nonnegative fixture ticks")
        self._tick += ticks

    def prepare_display(self, *, owner: str, restaurant: str,
                        session: PhoneSession, view: int, explicit: bool,
                        lifetime: int = 15) -> Optional[DisplayOffer]:
        if ((owner, restaurant) != self._scope or explicit is not True
                or session is None or session is not self._phone
                or not self._phone_can_display
                or type(view) is not int or self._view is None
                or view != self._view[0] or type(lifetime) is not int
                or not 1 <= lifetime <= 60):
            return None
        dish = self._view[1]
        self._offer = DisplayOffer(self._next_offer, session, view, dish.dish_id,
                                   dish.revision, self._tick + lifetime)
        self._next_offer += 1
        self._acknowledged = False
        return self._offer

    def _current_display(self, owner, restaurant, session, offer) -> bool:
        if ((owner, restaurant) != self._scope or session is None or offer is None
                or session is not self._phone or offer is not self._offer
                or offer.session is not session or self._tick >= offer.expires_at
                or self._view is None):
            return False
        view, dish, _zoom = self._view
        return (view, dish.dish_id, dish.revision) == (offer.view, offer.dish_id, offer.edition)

    def acknowledge_transport(self, *, owner: str, restaurant: str,
                              session: PhoneSession, offer: DisplayOffer) -> bool:
        """Record only fixture transport acknowledgement, never projection."""
        if not self._current_display(owner, restaurant, session, offer):
            return False
        self._acknowledged = True
        return True

    def cancel_display(self, *, owner: str, restaurant: str, session: PhoneSession,
                       offer: DisplayOffer) -> bool:
        if not self._current_display(owner, restaurant, session, offer):
            return False
        self._offer = None
        self._acknowledged = False
        return True

    def render_foreground(self, *, owner: str, restaurant: str,
                          session: PhoneSession, offer: DisplayOffer) -> Optional[dict]:
        """Emit one inert card only after a separate current foreground render."""
        if (not self._acknowledged
                or not self._current_display(owner, restaurant, session, offer)):
            return None
        self._offer = None
        self._acknowledged = False
        card = self.preview_on_phone(owner=owner, restaurant=restaurant, view=offer.view)
        return {**card, "event": "foreground_phone_dish_preview"}


def foreground_reconnect_events(replay: DishPreviewReplay, scope: dict, view: int):
    """Run a local availability conflict and reconnect with a fresh request."""
    session = replay.select_foreground_phone(**scope, receiver="fixture-phone", explicit=True)
    target = {**scope, "session": session}
    replay.observe_phone_role(**target, sequence=1, foreground=True, role="service-display")
    request = {**target, "view": view}
    old = replay.prepare_display(**request, explicit=True)
    replay.acknowledge_transport(**target, offer=old)
    replay.observe_phone_role(**target, sequence=1, foreground=False, role="service-display")
    old_render = replay.render_foreground(**target, offer=old)
    replay.observe_phone_role(**target, sequence=2, foreground=True, role="service-display")
    resumed = replay.render_foreground(**target, offer=old)
    yield {"event": "foreground_receiver_replay",
           "old_offer_rendered": old_render is not None,
           "resumed_without_request": resumed is not None}
    fresh = replay.prepare_display(**request, explicit=True)
    replay.acknowledge_transport(**target, offer=fresh)
    card = replay.render_foreground(**target, offer=fresh)
    if card is not None:
        yield card


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--zoom", type=int, choices=range(1, 4))
    phone = parser.add_mutually_exclusive_group()
    phone.add_argument("--phone", action="store_true")
    phone.add_argument("--foreground-reconnect", action="store_true")
    args = parser.parse_args()
    if not args.show and (args.zoom is not None or args.phone or args.foreground_reconnect):
        parser.error("--zoom, --phone and --foreground-reconnect need an explicit --show")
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
        if args.foreground_reconnect:
            events.extend(foreground_reconnect_events(replay, scope, watch["view"]))
    for event in events:
        print(json.dumps(event, sort_keys=True))


if __name__ == "__main__":
    main()
