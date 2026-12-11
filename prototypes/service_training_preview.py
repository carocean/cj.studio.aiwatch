"""BP4 fixture-only preview of a proposed creature service, never a trainer."""

import argparse
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class FixtureLesson:
    creature: str
    revision: int
    examples: tuple[str, ...]

    def __post_init__(self):
        if (
            type(self.creature) is not str
            or self.creature not in ('fixture-bistro', 'fixture-stall')
            or type(self.revision) is not int
            or self.revision < 1
            or type(self.examples) is not tuple
            or not 1 <= len(self.examples) <= 2
            or any(type(example) is not str or example not in ('show-menu', 'show-dish')
                   for example in self.examples)
            or len(set(self.examples)) != len(self.examples)
        ):
            raise ValueError('invalid fixture lesson')


class ServiceTrainingPreview:
    """One editable scope; a new draft or closing retires the prior handle."""

    def __init__(self):
        self.close()

    def prepare(self, lesson):
        if type(lesson) is not FixtureLesson:
            raise ValueError('fixture lesson required')
        self.close()
        self._current = (object(), lesson)
        return self._current[0], {'state': 'draft_ready', 'action': None}

    def close(self):
        self._current = None
        self._pending_review = None
        self._review_recorded = False

    def _matches(self, handle, creature, revision):
        return not (
            self._current is None
            or handle is not self._current[0]
            or type(creature) is not str
            or creature != self._current[1].creature
            or type(revision) is not int
            or revision != self._current[1].revision
        )

    def dismiss(self, handle, *, creature, revision, requested):
        # Retire only the current scope, never any replacement.
        if requested is not True or not self._matches(handle, creature, revision):
            return False
        self.close()
        return True

    def preview(self, handle, *, creature, revision, requested):
        if requested is not True or not self._matches(handle, creature, revision):
            return {'state': 'unavailable', 'action': None}
        lesson = self._current[1]
        return {
            'state': 'synthetic_service_preview',
            'creature': lesson.creature,
            'revision': lesson.revision,
            'service': 'restaurant-ordering',
            'example_responses': {
                name: 'fixture-menu' if name == 'show-menu' else 'fixture-dish'
                for name in lesson.examples
            },
            'action': None,
        }


    def open_review(self, handle, *, creature, revision, requested):
        """Show this exact fixture draft for supervision, returning a one-use handle."""
        view = self.preview(handle, creature=creature, revision=revision, requested=requested)
        if self._review_recorded or view['state'] == 'unavailable':
            return None, {'state': 'unavailable', 'action': None}
        token = object()
        self._pending_review = (token, handle)
        return token, {**view, 'state': 'synthetic_review_ready'}

    def _matches_review(self, token, creature, revision, requested):
        pending = self._pending_review
        return (requested is True and pending is not None and token is pending[0]
                and self._matches(pending[1], creature, revision))

    def decline_review(self, token, *, creature, revision, requested):
        """Retire only the open review without disposing or deciding the draft."""
        if not self._matches_review(token, creature, revision, requested):
            return {'state': 'unavailable', 'action': None}
        self._pending_review = None
        return {'state': 'synthetic_review_declined', 'action': None}

    def record_review(self, token, *, creature, revision, requested, decision):
        """Record an inert review disposition, not approval to install or train."""
        if (not self._matches_review(token, creature, revision, requested)
                or type(decision) is not str
                or decision not in ('reviewed', 'needs-revision')):
            return {'state': 'unavailable', 'action': None}
        self._pending_review = None
        self._review_recorded = True
        return {
            'state': 'synthetic_review_recorded',
            'creature': creature,
            'revision': revision,
            'decision': decision,
            'action': None,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--preview', action='store_true',
                        help='explicitly inspect this synthetic lesson')
    mode.add_argument('--preview-then-dismiss', action='store_true',
                      help='inspect, dismiss, then check the retired synthetic lesson')
    mode.add_argument('--review', choices=('reviewed', 'needs-revision'),
                      help='record an explicit disposition for this synthetic lesson')
    mode.add_argument('--decline-review', action='store_true',
                      help='decline a synthetic review without deciding the draft')
    args = parser.parse_args()
    replay = ServiceTrainingPreview()
    lesson = FixtureLesson('fixture-bistro', 1, ('show-menu', 'show-dish'))
    token, cue = replay.prepare(lesson)
    request = {'creature': lesson.creature, 'revision': lesson.revision, 'requested': True}
    view = replay.preview(token, **request) if args.preview or args.preview_then_dismiss else cue
    if args.preview_then_dismiss:
        dismissed = replay.dismiss(token, **request)
        view = {'before': view, 'dismissed': dismissed, 'after': replay.preview(token, **request)}
    if args.review:
        review, preview = replay.open_review(token, **request)
        record = replay.record_review(review, **request, decision=args.review)
        repeat = replay.record_review(review, **request, decision=args.review)
        view = {'preview': preview, 'record': record, 'repeat': repeat}
    if args.decline_review:
        review, before = replay.open_review(token, **request)
        decline = replay.decline_review(review, **request)
        late = replay.record_review(review, **request, decision='reviewed')
        draft = replay.preview(token, **request)
        view = {
            'before': {'state': before['state'], 'action': None},
            'decline': decline,
            'late_record': late,
            'draft': {'state': draft['state'], 'action': None},
        }
    print(json.dumps(view, sort_keys=True))


if __name__ == '__main__':
    main()
