"""BP6 synthetic, read-only receipt; no ordering or payment capability."""

import argparse
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class FixtureReceipt:
    receipt_id: str
    edition: int
    dish_fen: int
    tea_fen: int
    total_fen: int

    def __post_init__(self):
        if (
            type(self.receipt_id) is not str
            or not self.receipt_id.startswith('fixture-')
            or not self.receipt_id[8:].isascii()
            or not self.receipt_id[8:].isalnum()
            or len(self.receipt_id) > 40
            or type(self.edition) is not int
            or not 1 <= self.edition <= 1000
            or any(type(n) is not int or not 1 <= n <= 1000000
                   for n in (self.dish_fen, self.tea_fen, self.total_fen))
            or self.dish_fen + self.tea_fen != self.total_fen
        ):
            raise ValueError('invalid synthetic receipt')


class RestaurantReceiptReplay:
    """Project fixture data only after a separate, exact local request."""

    def __init__(self):
        self._active = None

    def show_cue(self, receipt):
        if type(receipt) is not FixtureReceipt:
            raise ValueError('synthetic receipt required')
        self._active = (object(), receipt)
        return self._active[0], {'state': 'receipt_available', 'action': None}

    def dismiss(self):
        self._active = None

    def _resolve(self, token, receipt_id, edition, requested):
        if (
            requested is not True
            or self._active is None
            or token is not self._active[0]
            or type(receipt_id) is not str
            or receipt_id != self._active[1].receipt_id
            or type(edition) is not int
            or edition != self._active[1].edition
        ):
            return None
        return self._active[1]

    def read(self, token, *, receipt_id, edition, requested):
        receipt = self._resolve(token, receipt_id, edition, requested)
        if receipt is None:
            return {'state': 'unavailable', 'action': None}
        return {
            'state': 'synthetic_receipt', 'action': None, 'currency': 'CNY',
            'receipt_id': receipt.receipt_id, 'edition': receipt.edition,
            'lines': [
                {'kind': 'dish', 'amount_minor': receipt.dish_fen},
                {'kind': 'tea', 'amount_minor': receipt.tea_fen},
            ], 'total_minor': receipt.total_fen,
        }


    def read_line(self, token, *, receipt_id, edition, requested, line):
        if type(line) is not str or line not in ('dish', 'tea'):
            return {'state': 'unavailable', 'action': None}
        receipt = self._resolve(token, receipt_id, edition, requested)
        if receipt is None:
            return {'state': 'unavailable', 'action': None}
        amount = receipt.dish_fen if line == 'dish' else receipt.tea_fen
        return {
            'state': 'synthetic_receipt_line', 'action': None, 'currency': 'CNY',
            'line': {'kind': line, 'amount_minor': amount},
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--read', action='store_true',
                       help='explicitly open the current synthetic receipt')
    modes.add_argument('--read-line', choices=('dish', 'tea'),
                       help='explicitly open just one current synthetic line')
    args = parser.parse_args()
    replay = RestaurantReceiptReplay()
    receipt = FixtureReceipt('fixture-meal', 1, 5600, 200, 5800)
    token, cue = replay.show_cue(receipt)
    selection = dict(receipt_id=receipt.receipt_id,
                     edition=receipt.edition, requested=True)
    if args.read_line is not None:
        view = replay.read_line(token, **selection, line=args.read_line)
    elif args.read:
        view = replay.read(token, **selection)
    else:
        view = cue
    print(json.dumps(view, sort_keys=True))


if __name__ == '__main__':
    main()
