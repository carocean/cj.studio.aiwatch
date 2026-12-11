"""Offline reordered delivery and explicit decision boundaries for BP10."""

import unittest
from dataclasses import replace

from ecology_discovery_replay import (
    Capability, CatalogObservation, Domain, HostCatalogObservation,
    LocalCatalogHost, PreviewChoice,
)


class EcologyHostTest(unittest.TestCase):
    def setUp(self):
        self.host = LocalCatalogHost()
        self.scope = frozenset({Domain.GEOGRAPHY})
        self.catalog = CatalogObservation(7, frozenset({'fixture-atlas', 'fixture-compass'}))
        self.old = HostCatalogObservation(11, self.catalog, self.scope)
        self.choice = PreviewChoice(
            self.catalog, Domain.GEOGRAPHY, Capability.PREVIEW, 'fixture-compass')
        self.empty = {'state': 'unavailable', 'selection': None, 'action': None}

    def discover(self, *, explicit=True):
        return self.host.discover(requested_domain=Domain.GEOGRAPHY,
                                  capability=Capability.PREVIEW, explicit=explicit)

    def preview(self, sequence=11, *, choice=None, explicit=True):
        return self.host.preview(displayed_sequence=sequence,
                                 choice=self.choice if choice is None else choice,
                                 explicit=explicit)

    def test_unbound_or_unrequested_never_reports_host_observation(self):
        self.assertIsNone(self.discover()['sequence'])
        self.assertEqual(self.preview(), self.empty)
        self.assertTrue(self.host.observe(self.old))
        self.assertIsNone(self.discover(explicit=False)['sequence'])
        self.assertEqual(self.preview(explicit=False), self.empty)
        self.assertEqual(self.discover()['sequence'], 11)
        self.assertEqual(self.preview()['selection']['fixtureId'], 'fixture-compass')
        self.assertIsNone(self.preview()['action'])

    def test_delayed_or_conflicting_delivery_cannot_restore_revoked_scope(self):
        self.assertTrue(self.host.observe(self.old))
        revoked = replace(self.old, sequence=12, visible_domains=frozenset())
        self.assertTrue(self.host.observe(revoked))
        self.assertFalse(self.host.observe(self.old))
        self.assertFalse(self.host.observe(replace(self.old, sequence=12)))
        self.assertFalse(self.host.observe(revoked))  # duplicate is idempotent
        self.assertEqual(self.discover()['providers'], [])
        self.assertEqual(self.preview(), self.empty)
        self.assertEqual(self.preview(12), self.empty)

    def test_new_host_envelope_does_not_rewind_catalog_or_change_same_revision(self):
        self.assertTrue(self.host.observe(self.old))
        updated = CatalogObservation(8, frozenset({'fixture-atlas'}))
        current = HostCatalogObservation(12, updated, self.scope)
        self.assertTrue(self.host.observe(current))
        self.assertFalse(self.host.observe(replace(self.old, sequence=13)))
        self.assertFalse(self.host.observe(replace(
            self.old, sequence=14, catalog=replace(self.catalog, revision=8))))
        self.assertEqual(self.discover()['sequence'], 12)
        self.assertEqual([x['fixtureId'] for x in self.discover()['providers']],
                         ['fixture-atlas'])
        self.assertEqual(self.preview(12, choice=replace(self.choice, observation=updated)),
                         self.empty)

    def test_regrant_with_same_catalog_still_retires_old_display(self):
        self.assertTrue(self.host.observe(self.old))
        self.assertTrue(self.host.observe(replace(
            self.old, sequence=12, visible_domains=frozenset())))
        self.assertTrue(self.host.observe(replace(self.old, sequence=13)))
        self.assertEqual(self.preview(), self.empty)
        self.assertEqual(self.discover()['sequence'], 13)
        self.assertEqual(self.preview(13)['selection']['fixtureId'], 'fixture-compass')

    def test_loss_of_catalog_coverage_retires_previous_choice(self):
        self.assertTrue(self.host.observe(self.old))
        empty_partial = CatalogObservation(8, frozenset(), False)
        self.assertTrue(self.host.observe(HostCatalogObservation(12, empty_partial, self.scope)))
        self.assertEqual(self.discover(), {
            'state': 'unknown', 'providers': [], 'action': None, 'sequence': None})
        self.assertEqual(self.preview(), self.empty)
        self.assertFalse(self.host.observe(HostCatalogObservation(
            13, replace(empty_partial, complete=True), self.scope)))
        self.assertFalse(self.host.observe(HostCatalogObservation(
            90, replace(empty_partial, revision=9, complete=1), self.scope)))
        partial = CatalogObservation(9, frozenset({'fixture-atlas'}), False)
        self.assertTrue(self.host.observe(HostCatalogObservation(13, partial, self.scope)))
        self.assertEqual(self.discover()['state'], 'partial_preview')
        self.assertEqual(self.preview(13, choice=replace(self.choice, observation=partial)),
                         self.empty)
        selected = self.preview(13, choice=replace(
            self.choice, observation=partial, fixture_id='fixture-atlas'))
        self.assertEqual(selected['selection']['fixtureId'], 'fixture-atlas')
        self.assertIsNone(selected['action'])

    def test_invalid_snapshot_does_not_advance_high_water_mark(self):
        self.assertTrue(self.host.observe(self.old))
        for value in [False, 9007199254740992, '12']:
            self.assertFalse(self.host.observe(replace(self.old, sequence=value)))
        self.assertFalse(self.host.observe(replace(
            self.old, sequence=90, visible_domains=frozenset({'geography'}))))
        self.assertTrue(self.host.observe(replace(self.old, sequence=12)))
        self.assertEqual(self.discover()['sequence'], 12)


if __name__ == '__main__':
    unittest.main()
