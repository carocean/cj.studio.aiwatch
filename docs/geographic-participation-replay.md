# BP9 synthetic fixed and moving participation (v0.3.0)

[Original BP9](../BP.md#page-09) distinguishes fixed AI creatures (for example,
buildings) from moving creatures (for example, buses), and places both in a
geographically sensed network. This replay asks when the same observer can
locally classify a fixed anchor and a moving participant. It uses invented
one-dimensional metre positions and integer clock ticks; it is not GPS or
augmented reality, and has no account, service call, notification, or action.

A moving observation is usable only for the half-open interval of five ticks
after capture. Delivery does not refresh it. A duplicate, out-of-order, or
future capture is rejected without advancing the replay clock or replacing its
accepted sample. The fixed location remains a fixture anchor, independently
classified against the observer. Sum both position uncertainties: the upper
distance bound must be within the inclusive 100-metre cutoff for `nearby`; the
lower bound must be strictly above it for `outside`. An interval crossing the
cutoff is `uncertain`, while an unavailable moving location is `unknown`.
Neither is treated as confirmed presence or departure. The thresholds and
interval rule are prototype choices; BP9 does not specify them.

```sh
python3 -B prototypes/geographic_participation_replay.py pass-by
python3 -B prototypes/geographic_participation_replay.py stale
python3 -B prototypes/geographic_participation_replay.py boundary
python3 -B prototypes/geographic_participation_replay.py shared-crossing
python3 -B -m unittest discover -s prototypes -p 'test_geographic_participation_replay.py'
```

The shared crossing replays a café, a bus and a taxi against the same observer.
A fresh taxi observation does not refresh or replace an old bus observation.
Only previously registered synthetic IDs take part. A batch containing a
wrong participant or a stale capture is rejected before replacing anything
or advancing the replay clock. This is a local snapshot, not a discovery
protocol, subscription, map, live location feed, or authorization to act.

### Observer outage

```sh
python3 -B prototypes/geographic_participation_replay.py observer-outage
```

A network step can take a timestamped observer observation, or omit the
observer and retain the last accepted observation. The observer has the
same five-tick half-open freshness bound as a moving participant. When
the observer becomes unavailable, both the fixed café and the moving bus
are unknown, even if the new bus observation is fresh. A fresh observer
sample restores eligibility without requiring the already-fresh bus to
send again. A delayed observer sample is aged from its capture time.
Future or non-increasing timestamped observer samples reject the entire
frame without advancing the clock or replacing participant inputs. A
participant validation failure likewise does not replace the observer.

Existing callers may still pass a bare `Position` as a trusted sample
captured at that step; asynchronous inputs must carry their capture time.
These are local observation rules, not a claim that the BP dictates a
five-tick interval, a location permission model, or a transport protocol.
