# Synthetic sight and hearing cue pairing (v0.3.0)

[BP page 3](../BP.md#page-03) describes concurrent hearing and vision;
[page 5](../BP.md#page-05) illustrates separate visual and hearing channels.
The BP does not specify a timing protocol. This replay supplies an engineering
fixture, not a hardware sensor or sensing implementation.

An explicit local session selects one synthetic creature. Each source accepts only
its own fixture labels and keeps its newest cue, with capture tick and sequence.
An explicit read returns both labelled cues only when each is at most five ticks
old and they differ by at most two ticks. These inclusive, simulated thresholds
are fixture choices, not device timing recommendations. An unmatched newest cue
does not fall back to old history. The shared clock is monotonic, capture cannot
precede the session or follow receipt, and reopening or closing clears both
sources. The returned pair is metadata, not an interpreted event or a command.

Run:

```sh
python3 -B -m unittest discover -s prototypes -p test_perception_pair_replay.py -v
```

No camera, microphone, files, network, automatic inference, recording, or data
delivery is invoked. Other sensor channels in the BP remain outside this replay.


## Local availability readout

Call `availability(session, tick)` with the exact active session; the result
contains only the synthetic flag, separate sight/hearing states (`missing`,
`fresh`, or `expired`), and pairing (`not-ready`, `out-of-window`, or
`ready`). Two fresh but misaligned sources are not a pair. The readout never
prints cue labels, identities or payloads, and does not subscribe to updates.
Both views use the same timing rules. For the explicit synthetic console demo
(no arguments, devices, file input or network):

```sh
python3 -B prototypes/perception_pair_replay.py
python3 -B -m unittest discover -s prototypes -p test_perception_availability.py -v
```

## Creature-scoped host fixture

[BP page 4](../BP.md#page-04) describes the AI creature boundary model (AIBM);
[page 5](../BP.md#page-05) illustrates separately sourced sight and hearing. The
boundary rules here are engineering choices, not a claim that the BP specified
an authorization protocol. The standalone host fixture accepts a current
simulated creature and separate sight/hearing grants. Selection is not consent:
only an explicit request opens the readout for that exact scope. A later host
observation (including withdrawal and regrant for the same creature) retires the
readout and discards its cues rather than transferring them to a new session.
An unavailable channel is distinct from an enabled but missing cue.

From the repository root:

```sh
python3 -B prototypes/scoped_perception_replay.py --request
python3 -B -m unittest discover -s prototypes -p 'test_scoped_perception_replay.py' -v
```

The CLI is silent without the request. It prints a ready pair of synthetic
availability statuses, followed by the reset readout after hearing is revoked.
It does not print labels, creature identities, raw media, or commands. The
original unscoped CLI is unchanged. No capture, device authorization, automatic
action, account, persistence, or network is involved.

### Focus on one channel

An explicit `read_source(scope, session, tick, source)` asks the current
readout for exactly `sight` or `hearing`. It returns only the requested
source name, its status and the simulated flag, never the other channel's
status, pair readiness or cue details. It obeys the same current-scope and
freshness checks as the full readout. Invalid source names are rejected before
the fixture clock is advanced. Focusing the display does not enable a source,
turn the other source off, or persist a preference.

```sh
python3 -B prototypes/scoped_perception_replay.py --request --focus hearing
```

This prints a fresh hearing status, followed by unavailable after the fixture
host withdraws hearing and a new readout is explicitly requested. `--focus`
without `--request` remains silent, and the unfiltered CLI keeps its existing
output. This is a local, synthetic presentation choice, not a voice command
or device control.
