import json
import subprocess
import sys
import unittest
from pathlib import Path

from service_training_preview import FixtureLesson, ServiceTrainingPreview


class ServiceTrainingPreviewTest(unittest.TestCase):
    def setUp(self):
        self.replay = ServiceTrainingPreview()
        self.lesson = FixtureLesson('fixture-bistro', 1, ('show-menu',))
        self.handle, self.cue = self.replay.prepare(self.lesson)

    def view(self, handle=None, **overrides):
        fields = {'creature': self.lesson.creature, 'revision': 1, 'requested': True}
        fields.update(overrides)
        return self.replay.preview(self.handle if handle is None else handle, **fields)

    def test_notice_and_exact_preview_do_not_invoke_anything(self):
        self.assertEqual(self.cue, {'state': 'draft_ready', 'action': None})
        self.assertEqual(self.view(), {
            'state': 'synthetic_service_preview', 'creature': 'fixture-bistro',
            'revision': 1, 'service': 'restaurant-ordering',
            'example_responses': {'show-menu': 'fixture-menu'}, 'action': None,
        })
        self.view()['example_responses']['show-menu'] = 'discarded'
        self.assertEqual(self.view()['example_responses'], {'show-menu': 'fixture-menu'})

    def test_reopen_does_not_revive_same_id_and_revision(self):
        fresh, _ = self.replay.prepare(self.lesson)
        self.assertEqual(self.view()['state'], 'unavailable')
        self.assertEqual(self.view(fresh)['state'], 'synthetic_service_preview')
        self.replay.close()
        self.assertEqual(self.view(fresh)['state'], 'unavailable')

    def test_other_creature_revision_and_implicit_request_are_rejected(self):
        for draft in (
            {'creature': 'fixture-stall'}, {'revision': 2}, {'revision': True},
            {'requested': False}, {'requested': 1},
        ):
            self.assertEqual(self.view(**draft), {'state': 'unavailable', 'action': None})
        self.assertEqual(self.view(object())['state'], 'unavailable')

    def test_delayed_dismiss_cannot_close_same_revision_replacement(self):
        fresh, _ = self.replay.prepare(self.lesson)
        fields = {'creature': self.lesson.creature, 'revision': 1, 'requested': True}
        self.assertFalse(self.replay.dismiss(self.handle, **fields))
        self.assertEqual(self.view(fresh)['state'], 'synthetic_service_preview')
        self.assertTrue(self.replay.dismiss(fresh, **fields))
        self.assertFalse(self.replay.dismiss(fresh, **fields))
        self.assertEqual(self.view(fresh), {'state': 'unavailable', 'action': None})

    def test_dismiss_requires_explicit_exact_fixture_scope(self):
        for override in ({'creature': 'fixture-stall'}, {'revision': 2}, {'revision': True},
                         {'requested': False}, {'requested': 1}):
            fields = {'creature': self.lesson.creature, 'revision': 1, 'requested': True}
            fields.update(override)
            self.assertFalse(self.replay.dismiss(self.handle, **fields))
            self.assertEqual(self.view()['state'], 'synthetic_service_preview')

    def review(self, handle=None, **overrides):
        scope = {'creature': 'fixture-bistro', 'revision': 1, 'requested': True}
        scope.update(overrides)
        return self.replay.open_review(self.handle if handle is None else handle, **scope)

    def decide(self, review, **overrides):
        scope = {'creature': 'fixture-bistro', 'revision': 1,
                 'requested': True, 'decision': 'reviewed'}
        scope.update(overrides)
        return self.replay.record_review(review, **scope)

    def test_review_is_explicit_and_one_use_and_never_acts(self):
        denied = {'state': 'unavailable', 'action': None}
        self.assertEqual(self.decide(self.handle), denied)
        self.assertEqual(self.review(requested=False), (None, denied))
        token, plan = self.review()
        self.assertEqual(plan, {**self.view(), 'state': 'synthetic_review_ready'})
        for invalid in ({'requested': 1}, {'revision': True}, {'revision': 2},
                        {'creature': 'fixture-stall'}, {'decision': 'publish'}):
            self.assertEqual(self.decide(token, **invalid), denied)
        self.assertEqual(self.decide(token), {
            'state': 'synthetic_review_recorded', 'creature': 'fixture-bistro',
            'revision': 1, 'decision': 'reviewed', 'action': None,
        })
        self.assertEqual(self.decide(token, decision='needs-revision'), denied)
        self.assertEqual(self.review(), (None, denied))
        self.assertEqual(self.view()['state'], 'synthetic_service_preview')

    def test_delayed_review_cannot_act_on_reopened_or_replaced_draft(self):
        first, _ = self.review()
        second, _ = self.review()
        denied = {'state': 'unavailable', 'action': None}
        self.assertEqual(self.decide(first), denied)
        replacement, _ = self.replay.prepare(self.lesson)
        self.assertEqual(self.decide(second), denied)
        third, _ = self.review(replacement)
        recorded = self.decide(third, decision='needs-revision')
        self.assertEqual(recorded['decision'], 'needs-revision')
        self.assertIsNone(recorded['action'])
        self.assertEqual(self.decide(second), denied)

    def test_dismiss_and_close_invalidate_pending_review(self):
        revoked = {'state': 'unavailable', 'action': None}
        first, _ = self.review()
        self.assertTrue(self.replay.dismiss(self.handle, creature='fixture-bistro',
                                            revision=1, requested=True))
        self.assertEqual(self.decide(first), revoked)
        fresh, _ = self.replay.prepare(self.lesson)
        token, _ = self.review(fresh)
        self.replay.close()
        self.assertEqual(self.decide(token), revoked)

    def test_review_cli_discloses_only_synthetic_record_for_exact_scope(self):
        command = [sys.executable, '-B', str(Path(__file__).with_name('service_training_preview.py'))]
        result = json.loads(subprocess.check_output(
            [*command, '--review', 'needs-revision']))
        self.assertEqual(result['preview']['example_responses'],
                         {'show-menu': 'fixture-menu', 'show-dish': 'fixture-dish'})
        self.assertEqual(result['record'], {
            'state': 'synthetic_review_recorded', 'creature': 'fixture-bistro',
            'revision': 1, 'decision': 'needs-revision', 'action': None,
        })
        self.assertEqual(result['repeat'], {'state': 'unavailable', 'action': None})

    def test_declining_only_retires_the_exact_pending_review(self):
        denied = {'state': 'unavailable', 'action': None}
        scope = {'creature': 'fixture-bistro', 'revision': 1, 'requested': True}
        first, _ = self.review()
        second, _ = self.review()
        self.assertEqual(self.replay.decline_review(first, **scope), denied)
        for override in ({'requested': 1}, {'revision': True}, {'revision': 2},
                         {'creature': 'fixture-stall'}):
            self.assertEqual(self.replay.decline_review(second, **(scope | override)), denied)
        self.assertEqual(self.replay.decline_review(second, **scope),
                         {'state': 'synthetic_review_declined', 'action': None})
        self.assertEqual(self.decide(second), denied)
        self.assertEqual(self.replay.decline_review(second, **scope), denied)
        self.assertEqual(self.view()['state'], 'synthetic_service_preview')
        third, _ = self.review()
        self.assertEqual(self.replay.decline_review(second, **scope), denied)
        self.assertEqual(self.decide(third)['state'], 'synthetic_review_recorded')

    def test_decline_cli_never_records_the_late_review(self):
        command = [sys.executable, '-B', str(Path(__file__).with_name('service_training_preview.py'))]
        result = json.loads(subprocess.check_output([*command, '--decline-review']))
        self.assertEqual(result, {
            'before': {'state': 'synthetic_review_ready', 'action': None},
            'decline': {'state': 'synthetic_review_declined', 'action': None},
            'late_record': {'state': 'unavailable', 'action': None},
            'draft': {'state': 'synthetic_service_preview', 'action': None},
        })

    def test_fixture_schema_and_cli(self):
        for examples in (('place-order',), ('show-menu', 'show-menu'), 'show-dish'):
            with self.assertRaises(ValueError):
                FixtureLesson('fixture-bistro', 1, examples)
        with self.assertRaises(ValueError):
            FixtureLesson('real-business', 1, ('show-menu',))
        command = [sys.executable, '-B', str(Path(__file__).with_name('service_training_preview.py'))]
        view = lambda *args: json.loads(subprocess.check_output([*command, *args]))
        self.assertEqual(view(), self.cue)
        self.assertEqual(view('--preview')['example_responses'],
                         {'show-menu': 'fixture-menu', 'show-dish': 'fixture-dish'})
        lifecycle = view('--preview-then-dismiss')
        self.assertEqual(lifecycle['before'], view('--preview'))
        self.assertIs(lifecycle['dismissed'], True)
        self.assertEqual(lifecycle['after'], {'state': 'unavailable', 'action': None})


if __name__ == '__main__':
    unittest.main()
