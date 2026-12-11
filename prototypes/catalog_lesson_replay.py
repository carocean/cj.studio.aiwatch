"""Local BP10-to-BP4 fixture composition; never invoke or install a service."""

import argparse
import json

from ecology_discovery_replay import (
    Capability, CatalogObservation, Domain, HostCatalogObservation, LocalCatalogHost,
    PreviewChoice,
)
from service_training_preview import FixtureLesson, ServiceTrainingPreview


_MARKET_LESSON = FixtureLesson('fixture-bistro', 1, ('show-menu', 'show-dish'))
_MARKET_ROW = {'fixtureId': 'fixture-market', 'domain': 'commerce', 'capability': 'preview'}


def inspect_lesson(host, *, displayed_sequence, choice, selected, inspection_requested):
    """Inspect one pre-paired lesson after rechecking its synthetic catalog row."""
    unavailable = {'state': 'unavailable', 'lesson': None, 'action': None}
    if inspection_requested is not True or type(host) is not LocalCatalogHost:
        return unavailable
    result = host.preview(displayed_sequence=displayed_sequence, choice=choice,
                          explicit=selected)
    if result['selection'] != _MARKET_ROW:
        return unavailable

    # The pairing is fixture data, not inferred from provider names or authority.
    lesson = _MARKET_LESSON
    preview = ServiceTrainingPreview()
    handle, _ = preview.prepare(lesson)
    try:
        view = preview.preview(handle, creature=lesson.creature,
                               revision=lesson.revision, requested=True)
        return {'state': 'synthetic_lesson', 'lesson': view, 'action': None}
    finally:
        preview.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--select', action='store_true', help='select the displayed fixture row')
    parser.add_argument('--inspect-lesson', action='store_true', help='inspect its paired lesson')
    parser.add_argument('--withdraw-before-inspection', action='store_true',
                        help='simulate loss of local catalog visibility')
    args = parser.parse_args()

    host = LocalCatalogHost()
    catalog = CatalogObservation(1, frozenset({'fixture-market'}))
    host.observe(HostCatalogObservation(1, catalog, frozenset({Domain.COMMERCE})))
    display = host.discover(requested_domain=Domain.COMMERCE, capability=Capability.PREVIEW,
                            explicit=True)
    choice = PreviewChoice(catalog, Domain.COMMERCE, Capability.PREVIEW, 'fixture-market')
    if args.withdraw_before_inspection:
        host.observe(HostCatalogObservation(2, catalog, frozenset()))
    print(json.dumps(inspect_lesson(host, displayed_sequence=display['sequence'],
                                   choice=choice, selected=args.select,
                                   inspection_requested=args.inspect_lesson), sort_keys=True))


if __name__ == '__main__':
    main()
