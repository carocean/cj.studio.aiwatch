# BP8 parking guidance on approach (v0.3.0)

In the [BP8 car dialogue](../TRANSCRIPT.md#page-08), the person declines a
paid reservation and accepts guidance when approaching the park. The
replay starts at that accepted guidance handoff. It neither guarantees
the no-wait outcome nor interprets the reservation decision as a ban on
metered parking. Starting the car, navigation, and parking transactions
are outside this replay.

Run from the repository root with Python 3.9+ and no dependencies:

```sh
python3 -B prototypes/parking_approach_replay.py
python3 -B prototypes/parking_approach_replay.py --approaching
python3 -B -m unittest discover -s prototypes -p test_parking_approach_replay.py
```

The distant trip returns `null`. The approaching replay lists local
catalogue references, including a metered curb, without listing an
advance-booking-only facility or a different destination. Every listed
space's availability and the wait are unknown. Check signs and local
conditions; no route, fee quote or actual vacancy is inferred.

The fixture requires the exact owner, destination and trip epoch. A
permitted observation explicitly indicating approach must be acquired
after the decline, arrive in order, and be no older than five seconds.
An estimate counts only when its upper uncertainty bound is within 500
metres. Unknown direction, unusable quality, loss of permission or leaving
the approach range suppresses the preview; a newer observation may recover
it. Ending the trip is terminal. Values and thresholds are synthetic,
not driving or geolocation recommendations. This uses no GPS, external
inventory, reservation, payment, vehicle control, or network service.

### Separate decisions before the approach handoff (v0.3.0)

The offline host preserves the BP8 exchange: declining a paid reservation
does not accept approach guidance. The exact current synthetic owner's
vehicle-and-destination proposal must first decline the reservation and
then explicitly accept guidance. Only a fresh permitted observation
acquired after that acceptance can appear in the existing read-only
preview. Selecting a replacement vehicle or destination starts a new
proposal; the prior proposal cannot contribute samples even for the same
destination. Duplicate decisions preserve the existing accepted scope
rather than recreating it. The host makes no reservations, starts no car,
does not infer permission, and accesses no GPS, parking inventory, or map.

```sh
python3 -B prototypes/parking_plan_handoff.py --decline
python3 -B prototypes/parking_plan_handoff.py --decline --accept-guidance
python3 -B -m unittest discover -s prototypes -p test_parking_plan_handoff.py
```

The first command returns `null`; the second displays only a synthetic
curb reference with unknown availability and wait.

### Vehicle status observations are read-only (v0.3.0)

The separate vehicle-status replay requires an exact selected fixture and a
fresh capture. A conflicting reachable status or loss of reachability at the
same capture tick makes the display unavailable. An identical duplicate
does not extend freshness, and no report from that conflicted tick can
restore a status. Only a strictly newer usable observation can do that.

```sh
python3 -B prototypes/vehicle_status_replay.py observation-conflict
python3 -B -m unittest discover -s prototypes -p test_vehicle_status_replay.py
```

The script shows warming, unavailable, unavailable, then idle, with no action.
It does not start a vehicle, affect the parking guidance scope, or connect a
real vehicle or provider.
