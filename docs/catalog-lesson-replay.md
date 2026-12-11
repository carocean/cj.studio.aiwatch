# BP10 catalog to BP4 lesson inspection (v0.3.0)

The [offline BP10 catalog](ecology-discovery-replay.md) and the
[offline BP4 lesson](service-training-preview.md) meet at one deliberately
authored fixture pairing: the commerce-preview row `fixture-market` points
to the existing synthetic `fixture-bistro` menu-and-dish lesson. It is not a
claim that either entity exists, that catalog membership implies trust, or
that a real provider offers or may install the ability.

The replay requires both selection of the displayed row and a separate
request to inspect the lesson. On that request it rechecks the current host
sequence, catalog observation, visibility, domain, capability and row ID.
A mismatched or unpaired row, revoked visibility or an old selection
returns no lesson. When regranted, a fresh selection is required. The BP4
local draft is closed before returning the inert snapshot. No training,
publication, install, subscription, ordering, payment, network, or
persistent state is performed. The existing BP4 and BP10 entry points and
their fixtures work independently and are unchanged.

Reproduce from the repository root using Python 3:

```sh
python3 -B prototypes/catalog_lesson_replay.py --select
python3 -B prototypes/catalog_lesson_replay.py --select --inspect-lesson
python3 -B prototypes/catalog_lesson_replay.py --select --inspect-lesson --withdraw-before-inspection
python3 -B -m unittest discover -s prototypes -p 'test_catalog_lesson_replay.py' -v
```

Only the second example returns the lesson. All results include
`action: null`. CLI flags supply explicitly simulated intentions and state,
not authentication or any access to an external service.
