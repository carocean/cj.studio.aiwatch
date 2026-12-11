"""Offline BP6 rating proposal: review or dismiss, never submit."""
import argparse
from dataclasses import dataclass
import json
from typing import Optional


@dataclass(frozen=True)
class RatingOffer:
    score: int
    out_of: int = 5


class RatingReplay:
    """One current held offer for the fixture owner's restaurant encounter."""

    def __init__(self, *, owner: str, restaurant: str):
        self._scope = (owner, restaurant)
        self._held: Optional[RatingOffer] = None

    def propose(self, *, owner: str, restaurant: str,
                score: int) -> Optional[RatingOffer]:
        if ((owner, restaurant) != self._scope
                or type(score) is not int or not 1 <= score <= 5):
            return None
        self._held = RatingOffer(score)
        return self._held

    def preview(self, *, owner: str, restaurant: str,
                offer: RatingOffer) -> Optional[dict]:
        if ((owner, restaurant) != self._scope or offer is None
                or offer is not self._held):
            return None
        return {"event": "restaurant_rating_held", "restaurant": restaurant,
                "score": offer.score, "out_of": offer.out_of}

    def dismiss(self, *, owner: str, restaurant: str, offer: RatingOffer) -> bool:
        if ((owner, restaurant) != self._scope or offer is None
                or offer is not self._held):
            return False
        self._held = None
        return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offer", action="store_true", help="show the fixture's proposed 2/5")
    parser.add_argument("--dismiss", action="store_true", help="replay the diner's non-approval")
    args = parser.parse_args()
    if args.dismiss and not args.offer:
        parser.error("--dismiss requires --offer")
    if not args.offer:
        return
    scope = {"owner": "demo-diner", "restaurant": "demo-restaurant"}
    replay = RatingReplay(**scope)
    offer = replay.propose(**scope, score=2)
    print(json.dumps(replay.preview(**scope, offer=offer), sort_keys=True))
    if args.dismiss and replay.dismiss(**scope, offer=offer):
        print(json.dumps({"event": "restaurant_rating_dismissed"}, sort_keys=True))


if __name__ == "__main__":
    main()
