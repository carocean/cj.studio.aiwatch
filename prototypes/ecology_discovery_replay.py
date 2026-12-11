"""Offline BP10 catalog discovery; metadata only, never a provider call."""

import argparse
import json
from dataclasses import dataclass
from enum import Enum


class Domain(Enum):
    GEOGRAPHY = 'geography'
    COMMERCE = 'commerce'
    SOCIAL = 'social'
    INDUSTRY = 'industry'


class Capability(Enum):
    PREVIEW = 'preview'
    SEARCH = 'search'


@dataclass(frozen=True)
class Entry:
    domain: Domain
    capability: Capability
    provider: str


_CATALOG = (
    Entry(Domain.GEOGRAPHY, Capability.PREVIEW, 'fixture-atlas'),
    Entry(Domain.GEOGRAPHY, Capability.PREVIEW, 'fixture-compass'),
    Entry(Domain.GEOGRAPHY, Capability.SEARCH, 'fixture-directory'),
    Entry(Domain.COMMERCE, Capability.PREVIEW, 'fixture-market'),
    Entry(Domain.SOCIAL, Capability.SEARCH, 'fixture-community'),
    Entry(Domain.INDUSTRY, Capability.SEARCH, 'fixture-workshop'),
)


@dataclass(frozen=True)
class CatalogObservation:
    """Synthetic host observation, never an authorization or persisted grant."""

    revision: int
    available_ids: frozenset
    complete: bool = True


@dataclass(frozen=True)
class PreviewChoice:
    observation: CatalogObservation
    domain: Domain
    capability: Capability
    fixture_id: str


def _valid_observation(observation):
    return (
        type(observation) is CatalogObservation
        and type(observation.revision) is int
        and 0 < observation.revision <= 9007199254740991
        and type(observation.complete) is bool
        and type(observation.available_ids) is frozenset
        and all(type(fixture_id) is str for fixture_id in observation.available_ids)
        and observation.available_ids <= {entry.provider for entry in _CATALOG}
    )


def preview_choice(*, choice, current, explicit, visible_domains):
    """Recheck the current observation and visibility; do not execute a choice."""
    unavailable = {'state': 'unavailable', 'selection': None, 'action': None}
    if explicit is not True or type(choice) is not PreviewChoice:
        return unavailable
    if not _valid_observation(current) or not _valid_observation(choice.observation):
        return unavailable
    if choice.observation != current or type(choice.fixture_id) is not str:
        return unavailable
    visible = discover(requested_domain=choice.domain, capability=choice.capability,
                       explicit=True, visible_domains=visible_domains, observation=current)
    for row in visible['providers']:
        if row['fixtureId'] == choice.fixture_id:
            return {'state': 'preview', 'selection': row, 'action': None}
    return unavailable


def discover(*, requested_domain, capability, explicit, visible_domains,
             observation=None):
    """Return only fixtures matching one explicit domain and capability.

    The caller supplies the offline host's allowed discovery domains for this
    evaluation. Nothing is retained, granted, selected, invoked, or inferred.
    """
    empty = {'state': 'unavailable', 'providers': [], 'action': None}
    if explicit is not True or not isinstance(requested_domain, Domain):
        return empty
    if not isinstance(capability, Capability) or type(visible_domains) is not frozenset:
        return empty
    if not all(isinstance(domain, Domain) for domain in visible_domains):
        return empty
    if observation is not None and not _valid_observation(observation):
        return empty
    if requested_domain not in visible_domains:
        return empty
    matches = [
        {'fixtureId': entry.provider, 'domain': entry.domain.value,
         'capability': entry.capability.value}
        for entry in _CATALOG
        if entry.domain is requested_domain and entry.capability is capability
        and (observation is None or entry.provider in observation.available_ids)
    ]
    if observation is not None and not observation.complete:
        state = 'partial_preview' if matches else 'unknown'
    else:
        state = 'preview' if matches else 'no_match'
    return {'state': state, 'providers': matches, 'action': None}


@dataclass(frozen=True)
class HostCatalogObservation:
    """Atomic fixture snapshot: sequenced catalog plus local visibility."""
    sequence: int
    catalog: CatalogObservation
    visible_domains: frozenset


class LocalCatalogHost:
    """Single in-memory fixture owner; no authority, shared store, or I/O."""

    def __init__(self):
        self._current = None

    def observe(self, snapshot):
        if (type(snapshot) is not HostCatalogObservation
                or type(snapshot.sequence) is not int
                or not 0 < snapshot.sequence <= 9007199254740991
                or not _valid_observation(snapshot.catalog)
                or type(snapshot.visible_domains) is not frozenset
                or not all(type(domain) is Domain for domain in snapshot.visible_domains)):
            return False
        current = self._current
        if current is not None:
            if snapshot.sequence <= current.sequence:
                return False
            if snapshot.catalog.revision < current.catalog.revision:
                return False
            if (snapshot.catalog.revision == current.catalog.revision
                    and snapshot.catalog != current.catalog):
                return False
        self._current = snapshot
        return True

    def discover(self, *, requested_domain, capability, explicit):
        current = self._current
        result = discover(
            requested_domain=requested_domain, capability=capability, explicit=explicit,
            observation=None if current is None else current.catalog,
            visible_domains=frozenset() if current is None else current.visible_domains,
        )
        # Return an ephemeral correlation value only for actually visible rows.
        result['sequence'] = current.sequence if result['providers'] else None
        return result

    def preview(self, *, displayed_sequence, choice, explicit):
        current = self._current
        if (current is None or type(displayed_sequence) is not int
                or displayed_sequence != current.sequence):
            return {'state': 'unavailable', 'selection': None, 'action': None}
        return preview_choice(choice=choice, current=current.catalog, explicit=explicit,
                              visible_domains=current.visible_domains)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('domain', choices=[domain.value for domain in Domain])
    parser.add_argument('capability', choices=[cap.value for cap in Capability])
    parser.add_argument('--request', action='store_true',
                        help='simulate an explicit user discovery request')
    parser.add_argument('--scope', choices=[domain.value for domain in Domain],
                        action='append', default=[],
                        help='supply a permitted domain from the synthetic host')
    parser.add_argument('--partial-catalog', action='store_true',
                        help='simulate incomplete catalog coverage')
    parser.add_argument('--observed-fixture', choices=[entry.provider for entry in _CATALOG],
                        action='append', default=[],
                        help='fixture verified present in an incomplete catalog')
    args = parser.parse_args()
    if args.observed_fixture and not args.partial_catalog:
        parser.error('--observed-fixture requires --partial-catalog')
    observation = (CatalogObservation(1, frozenset(args.observed_fixture), complete=False)
                   if args.partial_catalog else None)
    print(json.dumps(discover(requested_domain=Domain(args.domain),
                             capability=Capability(args.capability),
                             explicit=args.request,
                             visible_domains=frozenset(map(Domain, args.scope)),
                             observation=observation)))


if __name__ == '__main__':
    main()
