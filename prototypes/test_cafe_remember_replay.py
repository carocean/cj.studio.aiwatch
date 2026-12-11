from dataclasses import replace
import unittest
import json
from pathlib import Path
import subprocess
import sys

from cafe_remember_replay import CafeRememberReplay
from cafe_text_replay import CafeReplay, Message


class CafeRememberTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c = CafeReplay(), CafeReplay(), CafeReplay()
        self.am, self.bm, self.cm = (
            self.a.enter_fixture('cafe-a'),
            self.b.enter_fixture('cafe-a'),
            self.c.enter_fixture('cafe-b'),
        )
        self.r = CafeRememberReplay()
        self.e = self.r.begin_fixture(self.a, self.am, self.b, self.bm, now=0, lifetime=10)

    def preview(self, now=0):
        return self.r.preview(self.e, self.a, self.am, now=now)

    def pair(self):
        for cafe, member in [(self.a, self.am), (self.b, self.bm)]:
            self.assertTrue(self.r.decide(self.e, cafe, member, remember=True, sequence=1, now=0))

    def test_reading_and_writing_do_not_count_as_remembering(self):
        before = self.preview()
        self.assertEqual(before, {'state': 'deferred', 'action': None})
        self.a.read(self.am)
        self.a.receive_fixture(self.am, Message('cafe-a', 'greeting', 'hello', 'fixture'))
        self.a.compose(self.am)
        self.assertTrue(self.a.send_explicitly(self.am, 'reply', 'hi'))
        self.assertEqual(self.preview(), before)
        self.r.decide(self.e, self.a, self.am, remember=True, sequence=1, now=0)
        self.assertEqual(self.preview(), before)
        self.assertEqual(self.r.preview(self.e, self.b, self.bm, now=0), before)

    def test_mutual_preview_does_not_grant_room_actions_or_contact(self):
        before_a, before_b = self.a.view(), self.b.view()
        self.pair()
        out = {'state': 'mutual_preview', 'action': None}
        self.assertEqual(self.preview(), out)
        self.assertEqual(self.r.preview(self.e, self.b, self.bm, now=0), out)
        self.assertEqual(self.a.view(), before_a)
        self.assertEqual(self.b.view(), before_b)
        self.assertFalse(self.a.send_explicitly(self.am, 'message', 'hello'))
        self.assertFalse(self.b.compose(self.bm))

    def test_same_pair_distinct_encounters_cannot_supply_each_others_choice(self):
        next_e = self.r.begin_fixture(self.a, self.am, self.b, self.bm, now=0, lifetime=10)
        self.r.decide(self.e, self.a, self.am, remember=True, sequence=1, now=0)
        self.r.decide(next_e, self.b, self.bm, remember=True, sequence=1, now=0)
        self.assertEqual(self.preview()['state'], 'deferred')
        self.assertEqual(self.r.preview(next_e, self.a, self.am, now=0)['state'], 'deferred')
        self.r.decide(self.e, self.b, self.bm, remember=True, sequence=1, now=0)
        self.assertEqual(self.preview()['state'], 'mutual_preview')
        self.assertEqual(self.r.preview(next_e, self.a, self.am, now=0)['state'], 'deferred')

    def test_wrong_venue_and_equal_looking_membership_never_get_preview(self):
        with self.assertRaises(ValueError):
            self.r.begin_fixture(self.a, self.am, self.c, self.cm, now=0, lifetime=10)
        forged = replace(self.am)
        stranger = CafeReplay()
        stranger_member = stranger.enter_fixture('cafe-a')
        self.assertEqual(stranger_member, self.am)
        self.pair()
        for cafe, member in [(self.c, self.cm), (self.a, forged), (stranger, stranger_member), (self.b, self.am)]:
            self.assertEqual(self.r.preview(self.e, cafe, member, now=0), {'state': 'unavailable', 'action': None})
            self.assertFalse(self.r.decide(self.e, cafe, member, remember=False, sequence=2, now=0))
        self.assertEqual(self.preview()['state'], 'mutual_preview')

    def test_dismiss_is_not_leave_but_same_venue_reentry_retires_pair(self):
        self.pair()
        self.b.dismiss()
        self.assertEqual(self.preview()['state'], 'mutual_preview')
        self.b.leave()
        new_member = self.b.enter_fixture('cafe-a')
        self.assertFalse(self.r.decide(self.e, self.b, new_member, remember=True, sequence=2, now=1))
        self.assertEqual(self.preview(1)['state'], 'unavailable')
        fresh = self.r.begin_fixture(self.a, self.am, self.b, new_member, now=1, lifetime=10)
        self.assertEqual(self.r.preview(fresh, self.a, self.am, now=1)['state'], 'deferred')

    def test_withdrawal_rejects_delayed_duplicate_and_expiry_is_inclusive(self):
        self.pair()
        self.assertTrue(self.r.decide(self.e, self.b, self.bm, remember=False, sequence=3, now=1))
        for old_sequence in (1, 2, 3):
            self.assertFalse(self.r.decide(self.e, self.b, self.bm, remember=True, sequence=old_sequence, now=1))
            self.assertEqual(self.preview(1)['state'], 'deferred')
        self.assertTrue(self.r.decide(self.e, self.b, self.bm, remember=True, sequence=4, now=9))
        self.assertEqual(self.preview(9)['state'], 'mutual_preview')
        self.assertEqual(self.preview(10)['state'], 'unavailable')
        self.assertFalse(self.r.decide(self.e, self.b, self.bm, remember=True, sequence=5, now=10))

    def test_delayed_open_does_not_reveal_a_later_mutual_choice(self):
        prepare, open_ = self.r.prepare_preview, self.r.open_preview
        waiting = prepare(self.e, self.a, self.am, now=0)
        self.assertIsNotNone(waiting)
        self.pair()
        unavailable = {'state': 'unavailable', 'action': None}
        self.assertEqual(open_(self.e, self.a, self.am, waiting, now=1), unavailable)
        fresh = prepare(self.e, self.a, self.am, now=1)
        self.assertEqual(open_(self.e, self.a, self.am, fresh, now=1),
                         {'state': 'mutual_preview', 'action': None})
        self.assertEqual(open_(self.e, self.a, self.am, fresh, now=1), unavailable)

    def test_open_requires_current_exact_side_encounter_and_request(self):
        self.pair()
        prepare, open_ = self.r.prepare_preview, self.r.open_preview
        old = prepare(self.e, self.a, self.am, now=0)
        current = prepare(self.e, self.a, self.am, now=0)
        other = self.r.begin_fixture(self.a, self.am, self.b, self.bm, now=0, lifetime=10)
        unavailable = {'state': 'unavailable', 'action': None}
        for encounter, cafe, member, token in [
            (self.e, self.a, self.am, old),
            (other, self.a, self.am, current),
            (self.e, self.b, self.bm, current),
            (self.e, self.a, replace(self.am), current),
        ]:
            self.assertEqual(open_(encounter, cafe, member, token, now=0), unavailable)
        # A duplicate decision did not change the scope.
        self.assertFalse(self.r.decide(self.e, self.b, self.bm, remember=True,
                                       sequence=1, now=0))
        self.assertEqual(open_(self.e, self.a, self.am, current, now=0)['state'],
                         'mutual_preview')
        withdrawn = prepare(self.e, self.a, self.am, now=1)
        self.r.decide(self.e, self.b, self.bm, remember=False, sequence=2, now=1)
        self.r.decide(self.e, self.b, self.bm, remember=True, sequence=3, now=1)
        self.assertEqual(open_(self.e, self.a, self.am, withdrawn, now=1), unavailable)
        expired = prepare(self.e, self.a, self.am, now=9)
        self.assertEqual(open_(self.e, self.a, self.am, expired, now=10), unavailable)

    def test_conflicting_equal_sequence_withdraws_and_retires_both_opens(self):
        self.pair()
        first = self.r.prepare_preview(self.e, self.a, self.am, now=1)
        second = self.r.prepare_preview(self.e, self.b, self.bm, now=1)
        accepted = self.r.decide(self.e, self.b, self.bm, remember=False,
                                 sequence=1, now=1)
        self.assertEqual(self.preview(1), {'state': 'deferred', 'action': None})
        self.assertTrue(accepted)
        unavailable = {'state': 'unavailable', 'action': None}
        for cafe, member, pending in [(self.a, self.am, first), (self.b, self.bm, second)]:
            self.assertEqual(self.r.open_preview(self.e, cafe, member, pending, now=1),
                             unavailable)
        fresh = self.r.prepare_preview(self.e, self.a, self.am, now=1)
        for remember in (False, True, False):
            self.assertFalse(self.r.decide(self.e, self.b, self.bm, remember=remember,
                                           sequence=1, now=1))
        self.assertEqual(self.r.open_preview(self.e, self.a, self.am, fresh, now=1),
                         {'state': 'deferred', 'action': None})
        self.assertTrue(self.r.decide(self.e, self.b, self.bm, remember=True,
                                      sequence=2, now=2))
        self.assertEqual(self.preview(2), {'state': 'mutual_preview', 'action': None})

    def test_approval_cannot_override_equal_sequence_withdrawal(self):
        self.r.decide(self.e, self.a, self.am, remember=True, sequence=1, now=0)
        self.r.decide(self.e, self.b, self.bm, remember=False, sequence=1, now=0)
        self.assertFalse(self.r.decide(self.e, self.b, self.bm, remember=True,
                                       sequence=1, now=0))
        self.assertEqual(self.preview(), {'state': 'deferred', 'action': None})

    def test_conflicting_choice_cli(self):
        script = Path(__file__).with_name('cafe_remember_replay.py')
        output = subprocess.check_output(
            [sys.executable, '-B', str(script), '--choice-conflict'], text=True)
        self.assertEqual(json.loads(output), {
            'delayed_open': {'state': 'unavailable', 'action': None},
            'fresh_open': {'state': 'deferred', 'action': None},
            'after_new_choice': {'state': 'mutual_preview', 'action': None},
        })

    def test_capacity_drops_retired_entries_without_reusing_handles(self):
        for _ in range(15):
            self.r.begin_fixture(self.a, self.am, self.b, self.bm, now=0, lifetime=1)
        with self.assertRaisesRegex(ValueError, 'capacity'):
            self.r.begin_fixture(self.a, self.am, self.b, self.bm, now=0, lifetime=1)
        fresh = self.r.begin_fixture(self.a, self.am, self.b, self.bm, now=10, lifetime=1)
        self.assertIsNot(fresh, self.e)
        self.assertEqual(self.preview(10)['state'], 'unavailable')

    def test_invalid_input_not_a_decision_and_old_clock_rejected(self):
        for remember, seq in [(1, 1), (True, True), (True, 0), ('yes', 1)]:
            with self.assertRaises(ValueError):
                self.r.decide(self.e, self.a, self.am, remember=remember, sequence=seq, now=0)
        self.assertEqual(self.preview(2)['state'], 'deferred')
        with self.assertRaises(ValueError):
            self.preview(1)


if __name__ == '__main__':
    unittest.main()
