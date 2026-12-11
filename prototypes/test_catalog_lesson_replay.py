import json
from pathlib import Path
import subprocess
import sys
import unittest

from catalog_lesson_replay import inspect_lesson
from ecology_discovery_replay import (
    Capability, CatalogObservation, Domain, HostCatalogObservation, LocalCatalogHost,
    PreviewChoice,
)


class CatalogLessonReplayTests(unittest.TestCase):
    def setUp(self):
        self.host = LocalCatalogHost()
        self.catalog = CatalogObservation(1, frozenset({'fixture-market', 'fixture-atlas'}))
        self.scope = frozenset({Domain.COMMERCE, Domain.GEOGRAPHY})
        self.assertTrue(self.host.observe(HostCatalogObservation(1, self.catalog, self.scope)))
        self.choice = PreviewChoice(self.catalog, Domain.COMMERCE, Capability.PREVIEW,
                                    'fixture-market')

    def inspect(self, **changes):
        return inspect_lesson(self.host, **{
            'displayed_sequence': 1, 'choice': self.choice,
            'selected': True, 'inspection_requested': True, **changes,
        })

    def assert_unavailable(self, result):
        self.assertEqual(result, {'state': 'unavailable', 'lesson': None, 'action': None})

    def test_two_explicit_intents_and_exact_pair(self):
        for flags in ({'selected': False}, {'inspection_requested': False},
                      {'selected': 1}, {'inspection_requested': 1}):
            with self.subTest(flags=flags):
                self.assert_unavailable(self.inspect(**flags))
        result = self.inspect()
        self.assertEqual(result['state'], 'synthetic_lesson')
        self.assertIsNone(result['action'])
        self.assertIsNone(result['lesson']['action'])
        self.assertEqual(result['lesson']['creature'], 'fixture-bistro')
        self.assertEqual(result['lesson']['example_responses'],
                         {'show-menu': 'fixture-menu', 'show-dish': 'fixture-dish'})
        result['lesson']['example_responses']['show-menu'] = 'mutated'
        self.assertEqual(self.inspect()['lesson']['example_responses']['show-menu'], 'fixture-menu')

    def test_unpaired_or_mislabeled_rows_do_not_fall_back(self):
        atlas = PreviewChoice(self.catalog, Domain.GEOGRAPHY, Capability.PREVIEW, 'fixture-atlas')
        wrong = PreviewChoice(self.catalog, Domain.GEOGRAPHY, Capability.PREVIEW, 'fixture-market')
        for choice in (atlas, wrong):
            self.assert_unavailable(self.inspect(choice=choice))

    def test_scope_sequence_and_catalog_row_are_rechecked(self):
        self.host.observe(HostCatalogObservation(2, self.catalog, frozenset()))
        self.assert_unavailable(self.inspect())
        self.assert_unavailable(self.inspect(displayed_sequence=2))
        self.host.observe(HostCatalogObservation(3, self.catalog, self.scope))
        self.assert_unavailable(self.inspect())
        self.assertEqual(self.inspect(displayed_sequence=3)['state'], 'synthetic_lesson')
        removed = CatalogObservation(2, frozenset({'fixture-atlas'}))
        self.host.observe(HostCatalogObservation(4, removed, self.scope))
        self.assert_unavailable(self.inspect(displayed_sequence=4))
        missing = PreviewChoice(removed, Domain.COMMERCE, Capability.PREVIEW, 'fixture-market')
        self.assert_unavailable(self.inspect(displayed_sequence=4, choice=missing))

    def test_cli_is_explicit_and_withdrawal_cannot_leak_the_lesson(self):
        path = Path(__file__).with_name('catalog_lesson_replay.py')
        def cli(*flags):
            return json.loads(subprocess.check_output([sys.executable, '-B', str(path), *flags],
                                                       text=True))
        for flags in ((), ('--select',), ('--inspect-lesson',),
                      ('--select', '--inspect-lesson', '--withdraw-before-inspection')):
            self.assert_unavailable(cli(*flags))
        self.assertEqual(cli('--select', '--inspect-lesson'), self.inspect())
