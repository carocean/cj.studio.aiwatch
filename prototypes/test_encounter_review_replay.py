import json
from pathlib import Path
import subprocess
import sys
import unittest

from encounter_review_replay import EncounterReview, Side


class EncounterReviewTests(unittest.TestCase):
    def setUp(self):
        self.review = EncounterReview()
        self.round = self.review.begin(now=0, lifetime=10)

    def choice(self, side, remember=True, round_id=None, now=1):
        return self.review.choose(side, round_id=self.round if round_id is None else round_id,
                                  remember=remember, now=now)

    def outcome(self, now=1, round_id=None):
        result = self.review.review(round_id=self.round if round_id is None else round_id,
                                    now=now)
        self.assertEqual(result, {'state': result['state'], 'action': None})
        return result['state']

    def test_no_and_one_sided_intent_share_identical_outcome(self):
        self.assertEqual(self.outcome(), 'deferred')
        self.assertTrue(self.choice(Side.FIRST))
        self.assertEqual(self.outcome(), 'deferred')
        self.choice(Side.FIRST)  # duplicate submission is not a second participant
        self.assertEqual(self.outcome(), 'deferred')
        self.choice(Side.FIRST, False)
        self.choice(Side.SECOND)
        self.assertEqual(self.outcome(), 'deferred')

    def test_mutual_ready_then_withdraw_still_no_action(self):
        self.choice(Side.SECOND)
        self.choice(Side.FIRST)
        self.assertEqual(self.outcome(), 'ready_for_review')
        self.choice(Side.SECOND, False)
        self.assertEqual(self.outcome(), 'deferred')
        self.choice(Side.SECOND, False)
        self.assertEqual(self.outcome(), 'deferred')

    def test_expiry_at_exact_boundary_and_no_backward_revive(self):
        self.choice(Side.FIRST)
        self.choice(Side.SECOND)
        self.assertEqual(self.outcome(9), 'ready_for_review')
        self.assertEqual(self.outcome(10), 'unavailable')
        self.assertFalse(self.choice(Side.SECOND, now=10))
        with self.assertRaises(ValueError):
            self.outcome(9)

    def test_new_round_never_inherits_choices_or_accepts_old_callback(self):
        self.choice(Side.FIRST)
        new = self.review.begin(now=2, lifetime=10)
        self.assertFalse(self.choice(Side.SECOND, round_id=self.round, now=3))
        self.assertEqual(self.outcome(3), 'unavailable')
        self.assertEqual(self.outcome(3, round_id=new), 'deferred')
        self.choice(Side.SECOND, round_id=new, now=3)
        self.assertEqual(self.outcome(3, round_id=new), 'deferred')

    def test_only_explicit_fixture_decision(self):
        for flags in ({'side':'peer','remember':True},{'side':Side.FIRST,'remember':'yes'},
                      {'side':Side.FIRST,'remember':1}):
            with self.assertRaises(ValueError):
                self.review.choose(round_id=self.round, now=1, **flags)
        self.assertFalse(self.choice(Side.FIRST, round_id=True))
        self.assertEqual(self.outcome(), 'deferred')

    def test_cli_outputs_no_other_data(self):
        script = Path(__file__).with_name('encounter_review_replay.py')
        for args,state in [([],'deferred'),(['--reciprocal'],'ready_for_review'),
                           (['--reciprocal','--expired'],'unavailable')]:
            output = subprocess.check_output([sys.executable,str(script),*args], text=True)
            self.assertEqual(json.loads(output), {'state':state, 'action':None})
