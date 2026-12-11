"""Check the explicit BP10 local metadata selection result."""

import unittest
from dataclasses import replace

from ecology_discovery_replay import (
    Capability, CatalogObservation, Domain, PreviewChoice, discover, preview_choice,
)


class EcologySelectionTest(unittest.TestCase):
    def setUp(self):
        self.scope = frozenset({Domain.GEOGRAPHY})
        self.observation = CatalogObservation(
            7, frozenset({'fixture-atlas', 'fixture-compass', 'fixture-market'}))
        self.choice = PreviewChoice(
            self.observation, Domain.GEOGRAPHY, Capability.PREVIEW, 'fixture-compass')
        self.unavailable = {'state': 'unavailable', 'selection': None, 'action': None}

    def show(self, **changes):
        return preview_choice(**{
            'choice': self.choice, 'current': self.observation,
            'explicit': True, 'visible_domains': self.scope, **changes})

    def test_exact_selection_is_inert_and_does_not_choose_first_match(self):
        result = discover(requested_domain=Domain.GEOGRAPHY,
                          capability=Capability.PREVIEW, explicit=True,
                          visible_domains=self.scope, observation=self.observation)
        self.assertEqual([row['fixtureId'] for row in result['providers']],
                         ['fixture-atlas', 'fixture-compass'])
        self.assertEqual(self.show(), {
            'state': 'preview',
            'selection': {'fixtureId': 'fixture-compass', 'domain': 'geography',
                          'capability': 'preview'},
            'action': None,
        })

    def test_new_revision_retires_selection_even_when_exact_rows_are_unchanged(self):
        current = replace(self.observation, revision=8)
        self.assertEqual(self.show(current=current), self.unavailable)
        self.assertEqual(self.show(current=current,
                                   choice=replace(self.choice, observation=current)),
                         self.show())

    def test_catalog_removal_is_unavailable_and_new_selection_does_not_fall_back(self):
        current = CatalogObservation(8, frozenset({'fixture-atlas'}))
        self.assertEqual(self.show(current=current), self.unavailable)
        self.assertEqual(self.show(current=current,
                                   choice=replace(self.choice, observation=current)),
                         self.unavailable)
        self.assertEqual(self.show(current=replace(current, revision=7)),
                         self.unavailable)

    def test_scope_revocation_and_unrelated_metadata_are_indistinguishable(self):
        for change in (
            {'visible_domains': frozenset()},
            {'choice': replace(self.choice, fixture_id='fixture-market')},
            {'choice': replace(self.choice, capability=Capability.SEARCH)},
            {'choice': replace(self.choice, fixture_id='https://example.invalid')},
            {'explicit': 1},
            {'current': replace(self.observation, revision=True)},
            {'current': replace(self.observation, available_ids=frozenset({'unknown'}))},
        ):
            with self.subTest(change=change):
                self.assertEqual(self.show(**change), self.unavailable)

    def test_projection_is_fresh_and_returned_data_cannot_grant_anything(self):
        output = self.show()
        output['selection']['fixtureId'] = 'fixture-market'
        output['action'] = 'invoke'
        self.assertEqual(self.show()['selection']['fixtureId'], 'fixture-compass')
        self.assertIsNone(self.show()['action'])


if __name__ == '__main__':
    unittest.main()
