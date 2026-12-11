import json
import subprocess
import sys
import unittest
from pathlib import Path

from restaurant_receipt_replay import FixtureReceipt, RestaurantReceiptReplay


class RestaurantReceiptReplayTests(unittest.TestCase):
    def cli(self, *args):
        runner = Path(__file__).with_name('restaurant_receipt_replay.py')
        return json.loads(subprocess.check_output([sys.executable, runner, *args]))

    def test_console_replays_cue_and_explicit_breakdown_separately(self):
        self.assertEqual(self.cli(), {'state': 'receipt_available', 'action': None})
        self.assertEqual(self.cli('--read'), {
            'state': 'synthetic_receipt', 'action': None, 'currency': 'CNY',
            'receipt_id': 'fixture-meal', 'edition': 1,
            'lines': [
                {'kind': 'dish', 'amount_minor': 5600},
                {'kind': 'tea', 'amount_minor': 200},
            ], 'total_minor': 5800,
        })

    def test_console_read_of_one_line_has_no_other_amount_or_receipt_metadata(self):
        self.assertEqual(self.cli('--read-line', 'tea'), {
            'state': 'synthetic_receipt_line', 'action': None,
            'currency': 'CNY', 'line': {'kind': 'tea', 'amount_minor': 200},
        })

    def test_exact_line_requires_a_current_explicit_cue_and_never_falls_back(self):
        r = RestaurantReceiptReplay()
        receipt = FixtureReceipt('fixture-meal', 1, 6800, 300, 7100)
        old, _ = r.show_cue(receipt)
        current, _ = r.show_cue(receipt)
        args = dict(receipt_id=receipt.receipt_id, edition=receipt.edition)
        unavailable = {'state': 'unavailable', 'action': None}
        for token, line, requested in [
            (old, 'dish', True), (current, 'tea', False),
            (current, True, True), (current, 'total', True),
        ]:
            self.assertEqual(r.read_line(token, line=line, requested=requested, **args),
                             unavailable)
        self.assertEqual(r.read_line(current, line='dish', requested=True, **args), {
            'state': 'synthetic_receipt_line', 'action': None,
            'currency': 'CNY', 'line': {'kind': 'dish', 'amount_minor': 6800},
        })
        r.dismiss()
        self.assertEqual(r.read_line(current, line='dish', requested=True, **args),
                         unavailable)

    def test_even_same_receipt_edition_does_not_resurrect_an_old_cue(self):
        replay = RestaurantReceiptReplay()
        receipt = FixtureReceipt('fixture-meal', 1, 5600, 200, 5800)
        old, _ = replay.show_cue(receipt)
        current, _ = replay.show_cue(receipt)
        args = dict(receipt_id=receipt.receipt_id, edition=receipt.edition)
        self.assertEqual(replay.read(old, **args, requested=True)['state'], 'unavailable')
        self.assertEqual(replay.read(current, **args, requested=False)['state'], 'unavailable')
        self.assertEqual(replay.read(current, **args, requested=1)['state'], 'unavailable')
        self.assertEqual(replay.read(current, **args, requested=True)['state'], 'synthetic_receipt')
        replay.dismiss()
        self.assertEqual(replay.read(current, **args, requested=True)['state'], 'unavailable')

    def test_wrong_edition_and_receipt_never_resolve_to_current(self):
        replay = RestaurantReceiptReplay()
        token, _ = replay.show_cue(FixtureReceipt('fixture-new', 2, 5600, 200, 5800))
        for receipt_id, edition in [('fixture-old', 2), ('fixture-new', 1), ('fixture-new', True)]:
            with self.subTest(receipt_id=receipt_id, edition=edition):
                self.assertEqual(replay.read(token, receipt_id=receipt_id, edition=edition,
                                             requested=True),
                                 {'state': 'unavailable', 'action': None})

    def test_inconsistent_or_non_integer_amounts_are_invalid(self):
        for dish, tea, total in [(5600, 200, 5600), (5600.0, 200, 5800),
                                 (5600, True, 5601), (5600, -200, 5400)]:
            with self.subTest(dish=dish, tea=tea, total=total):
                with self.assertRaises(ValueError):
                    FixtureReceipt('fixture-meal', 1, dish, tea, total)
