# Café mutual remember preview (v0.3.0)

[AIWatch BP page 7](../TRANSCRIPT.md#page-07) describes a conversation followed by
“I asked the AI creature to remember her, and she also remembered me.” This
replay tests that separate, explicit choice in the café. It does not implement
the later contact or activity prompts described in the story, and it is not
the [separate BP6 encounter review](encounter-review-replay.md).

## Run

From the repository root (Python 3.9+, no external dependencies):

```sh
python3 -B prototypes/cafe_remember_replay.py
python3 -B -m unittest discover -s prototypes -p 'test_cafe_remember_replay.py' -v
```

The host fixture supplies two distinct current memberships in the same venue
and explicitly stages one conversation; entering, reading, or sending text
does not stage a conversation or cast a choice. The decisions belong to that
one encounter and its exact membership instances. Multiple conversations
between the same two memberships do not share choices. Equal-looking fixture
tokens are not interchangeable.

No choice, a one-sided choice, and a withdrawn choice yield the same participant
view: `deferred`. Two explicit current choices yield `mutual_preview`. A
withdrawal cannot be undone by an approval at the same or an older sequence.
Leaving, even if followed by reentry at the same venue, retires the old
encounter. Expiry applies at the exact deadline, not one tick later. Dismissing
the room view is not the same as leaving. The replay retains at most 16 active
encounters.

Every output has `action: null`, exposes no identity or contact data and
changes no [quiet-reading or composing state](cafe-quiet-reading.md). There
is no private reading grant, notification, contact, persistence, network,
microphone, default permission, real UI or participant authentication.
Tokens and clock ticks are local test inputs, not production credentials
or evidence of consent across devices.

## Explicit open across a delayed local presentation (v0.3.0)

```sh
python3 -B prototypes/cafe_remember_replay.py --explicit-open
```

The fixture can prepare an opaque one-use request for an explicit local open.
Preparing does not disclose either participant's decision. The request belongs
to the exact participant and encounter; a new request from that participant
replaces the previous one. Any accepted newer decision from either side retires
pending opens, even if the new decision repeats the earlier choice. Exact duplicate
decisions, leaving and expiry retain the base replay's documented semantics.
A delayed open returns `unavailable` rather than showing a later mutual choice;
a fresh open can show the current preview, and it cannot be repeated. This is
an additional offline path, not a contact grant or a change to the immediate
`preview()` fixture. No state leaves the process.

## Contradictory choices at the same sequence (v0.3.0)

```sh
python3 -B prototypes/cafe_remember_replay.py --choice-conflict
```

When the same participant supplies both an approval and a withdrawal at one
sequence, withdrawal wins regardless of their arrival order. A withdrawal
that replaces a recorded approval retires pending opens from both sides.
The CLI prints `unavailable` for the old open, `deferred` for a fresh open
while withdrawn, and `mutual_preview` only for a fresh open after that
participant explicitly approves at a strictly newer sequence. Every entry
has `action: null`; this is an in-process synthetic observation, not
cross-device consent or an exchange of contact data.
