"""Offline BP7 café remember preview: never reveals contacts or authorizes I/O."""

import argparse
import json

from cafe_text_replay import CafeReplay


class CafeRememberReplay:
    """Two explicit choices in one host-injected café conversation."""

    def __init__(self):
        self._now = -1
        self._encounters = {}

    def _tick(self, now):
        if type(now) is not int or now < 0 or now < self._now:
            raise ValueError('clock must be monotonic')
        self._now = now
        self._encounters = {
            key: entry
            for key, entry in self._encounters.items()
            if now < entry['expires'] and all(
                cafe.holds_fixture_membership(member)
                for cafe, member in entry['participants']
            )
        }

    def begin_fixture(self, first, first_member, second, second_member, *, now, lifetime):
        """Host stipulates a specific prior exchange; no inference from room activity."""
        if type(lifetime) is not int or not 1 <= lifetime <= 60:
            raise ValueError('invalid fixture lifetime')
        self._tick(now)
        if (
            type(first) is not CafeReplay or type(second) is not CafeReplay
            or first is second
            or not first.holds_fixture_membership(first_member)
            or not second.holds_fixture_membership(second_member)
            or not first_member.venue or first_member.venue != second_member.venue
        ):
            raise ValueError('two current fixture participants in one venue required')
        if len(self._encounters) >= 16:
            raise ValueError('fixture encounter capacity reached')
        encounter = object()
        self._encounters[encounter] = {
            'participants': ((first, first_member), (second, second_member)),
            'expires': now + lifetime,
            'choices': {},
            'pending': {},
        }
        return encounter

    def _lookup(self, encounter, cafe, member):
        entry = self._encounters.get(encounter) if type(encounter) is object else None
        if entry is None:
            return None
        for side, (expected_cafe, expected_member) in enumerate(entry['participants']):
            if cafe is expected_cafe and member is expected_member:
                return entry, side
        return None

    def decide(self, encounter, cafe, member, *, remember, sequence, now):
        if type(remember) is not bool or type(sequence) is not int or sequence < 1:
            raise ValueError('explicit fixture decision and positive sequence required')
        self._tick(now)
        result = self._lookup(encounter, cafe, member)
        if result is None:
            return False
        entry, side = result
        choices = entry['choices']
        prior = choices.get(side)
        if prior is not None:
            if sequence < prior[0]:
                return False
            # At the same sequence, only a withdrawal can replace approval.
            # This resolves contradictory observations without trusting arrival order.
            if sequence == prior[0] and not (prior[1] and not remember):
                return False
        choices[side] = (sequence, remember)
        entry['pending'].clear()
        return True

    def prepare_preview(self, encounter, cafe, member, *, now):
        """Stage an explicit local open without revealing consent state."""
        self._tick(now)
        result = self._lookup(encounter, cafe, member)
        if result is None:
            return None
        entry, side = result
        request = object()
        entry['pending'][side] = request
        return request

    def open_preview(self, encounter, cafe, member, request, *, now):
        """Consume only the latest explicit open in this exact choice scope."""
        self._tick(now)
        result = self._lookup(encounter, cafe, member)
        if result is not None and type(request) is object:
            entry, side = result
            if entry['pending'].get(side) is request:
                del entry['pending'][side]
                return self._preview_choices(entry['choices'])
        return {'state': 'unavailable', 'action': None}

    @staticmethod
    def _preview_choices(choices):
        both = len(choices) == 2 and all(decision for _, decision in choices.values())
        return {'state': 'mutual_preview' if both else 'deferred', 'action': None}

    def preview(self, encounter, cafe, member, *, now):
        self._tick(now)
        result = self._lookup(encounter, cafe, member)
        if result is None:
            return {'state': 'unavailable', 'action': None}
        entry, _ = result
        return self._preview_choices(entry['choices'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--explicit-open', action='store_true',
                        help='replay delayed and fresh explicit local preview opens')
    mode.add_argument('--choice-conflict', action='store_true',
                      help='replay an equal-sequence withdrawal and explicit recovery')
    args = parser.parse_args()
    first, second = CafeReplay(), CafeReplay()
    first_member = first.enter_fixture('fixture-cafe')
    second_member = second.enter_fixture('fixture-cafe')
    replay = CafeRememberReplay()
    encounter = replay.begin_fixture(first, first_member, second, second_member, now=0, lifetime=20)
    before = replay.preview(encounter, first, first_member, now=0)
    replay.decide(encounter, first, first_member, remember=True, sequence=1, now=1)
    unilateral = replay.preview(encounter, first, first_member, now=1)
    if args.explicit_open:
        delayed = replay.prepare_preview(encounter, first, first_member, now=1)
    replay.decide(encounter, second, second_member, remember=True, sequence=1, now=2)
    if args.explicit_open:
        stale = replay.open_preview(encounter, first, first_member, delayed, now=2)
        fresh = replay.prepare_preview(encounter, first, first_member, now=2)
        opened = replay.open_preview(encounter, first, first_member, fresh, now=2)
        retry = replay.open_preview(encounter, first, first_member, fresh, now=2)
        print(json.dumps({'stale_open': stale, 'fresh_open': opened, 'retry': retry},
                         indent=2))
        raise SystemExit(0)
    if args.choice_conflict:
        delayed = replay.prepare_preview(encounter, first, first_member, now=2)
        replay.decide(encounter, second, second_member, remember=False, sequence=1, now=3)
        stale = replay.open_preview(encounter, first, first_member, delayed, now=3)
        fresh = replay.prepare_preview(encounter, first, first_member, now=3)
        opened = replay.open_preview(encounter, first, first_member, fresh, now=3)
        replay.decide(encounter, second, second_member, remember=True, sequence=2, now=4)
        fresh = replay.prepare_preview(encounter, first, first_member, now=4)
        restored = replay.open_preview(encounter, first, first_member, fresh, now=4)
        print(json.dumps({'delayed_open': stale, 'fresh_open': opened,
                          'after_new_choice': restored}, indent=2))
        raise SystemExit(0)
    reciprocal = replay.preview(encounter, first, first_member, now=2)
    second.leave()
    after_leave = replay.preview(encounter, first, first_member, now=3)
    print(json.dumps({
        'before': before, 'unilateral': unilateral,
        'reciprocal': reciprocal, 'after_leave': after_leave,
    }, indent=2))
