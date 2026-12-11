"""Synthetic BP10 discovery isolation and no-invocation tests."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from ecology_discovery_replay import Capability, CatalogObservation, Domain, discover


class EcologyDiscoveryTest(unittest.TestCase):
    def setUp(self):
        self.query = dict(requested_domain=Domain.GEOGRAPHY,
                          capability=Capability.PREVIEW,
                          explicit=True,
                          visible_domains=frozenset(Domain))

    def run_query(self, **changes):
        return discover(**{**self.query, **changes})

    def test_returns_all_exact_matches_without_picking_a_provider(self):
        self.assertEqual(self.run_query(), {
            'state': 'preview',
            'providers': [
                {'fixtureId': 'fixture-atlas', 'domain': 'geography',
                 'capability': 'preview'},
                {'fixtureId': 'fixture-compass', 'domain': 'geography',
                 'capability': 'preview'},
            ],
            'action': None,
        })

    def test_same_named_capability_does_not_cross_domains(self):
        result = self.run_query(requested_domain=Domain.COMMERCE)
        self.assertEqual([row['fixtureId'] for row in result['providers']],
                         ['fixture-market'])
        self.assertIsNone(result['action'])

    def test_no_match_does_not_fall_back_to_other_capability_or_domain(self):
        self.assertEqual(self.run_query(requested_domain=Domain.INDUSTRY),
                         {'state': 'no_match', 'providers': [], 'action': None})

    def test_missing_or_revoked_scope_hides_previous_results(self):
        self.assertEqual(self.run_query()['state'], 'preview')
        hidden = {'state': 'unavailable', 'providers': [], 'action': None}
        self.assertEqual(self.run_query(visible_domains=frozenset()), hidden)
        self.assertEqual(self.run_query(visible_domains=frozenset({Domain.COMMERCE})), hidden)

    def test_explicit_request_required_and_no_truthy_or_wildcard_scope(self):
        hidden = {'state': 'unavailable', 'providers': [], 'action': None}
        for changes in ({'explicit': False}, {'explicit': 1}, {'explicit': 'yes'},
                        {'requested_domain': '*'}, {'capability': 'preview'},
                        {'visible_domains': frozenset({Domain.GEOGRAPHY, '*'})}):
            with self.subTest(changes=changes):
                self.assertEqual(self.run_query(**changes), hidden)

    def test_result_mutation_cannot_rewrite_catalog(self):
        response = self.run_query()
        response['providers'][0]['fixtureId'] = 'changed'
        response['providers'].clear()
        self.assertEqual(self.run_query()['providers'][0]['fixtureId'], 'fixture-atlas')

    def test_partial_catalog_never_confirms_absence(self):
        observed = frozenset({'fixture-market'})
        self.assertEqual(self.run_query(observation=CatalogObservation(1, observed, False)),
                         {'state': 'unknown', 'providers': [], 'action': None})
        self.assertEqual(self.run_query(observation=CatalogObservation(1, observed)),
                         {'state': 'no_match', 'providers': [], 'action': None})
        self.assertEqual(self.run_query(observation=CatalogObservation(1, observed, False),
                                        visible_domains=frozenset())['state'], 'unavailable')

    def test_partial_cli_reports_known_matches_and_unknown_absence(self):
        script = Path(__file__).with_name('ecology_discovery_replay.py')
        command = [sys.executable, str(script), 'geography', 'preview',
                   '--scope', 'geography', '--request', '--partial-catalog']
        self.assertEqual(json.loads(subprocess.check_output(command, text=True)),
                         {'state': 'unknown', 'providers': [], 'action': None})
        known = json.loads(subprocess.check_output(
            command + ['--observed-fixture', 'fixture-atlas'], text=True))
        self.assertEqual(known, {'state': 'partial_preview', 'providers': [
            {'fixtureId': 'fixture-atlas', 'domain': 'geography', 'capability': 'preview'},
        ], 'action': None})

    def test_cli_is_default_off_and_has_no_executable_output(self):
        script = Path(__file__).with_name('ecology_discovery_replay.py')
        cmd = [sys.executable, str(script), 'geography', 'preview', '--scope', 'geography']
        initial = json.loads(subprocess.check_output(cmd, text=True))
        self.assertEqual(initial, {'state': 'unavailable', 'providers': [], 'action': None})
        preview = json.loads(subprocess.check_output(cmd + ['--request'], text=True))
        self.assertEqual(preview, self.run_query(visible_domains=frozenset({Domain.GEOGRAPHY})))


if __name__ == '__main__':
    unittest.main()
