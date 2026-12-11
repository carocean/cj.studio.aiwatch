# BP4 local service lesson preview (v0.3.0)

[BP4](../TRANSCRIPT.md#page-04) describes AI services as abilities of AI
creatures and envisages individuals or organizations creating them through
training, using a restaurant stand-in and ordering as an example.

This replay tests a narrower design decision: preparing lesson examples for
one synthetic creature presents a neutral cue; an explicit preview shows
understood menu and dish examples without adding a live service. The current
draft has an opaque local handle. Replacing or closing the draft retires it,
even if a later draft uses the same creature and revision. The example IDs
and responses are fixed fixtures, not inferred from demonstrations.

From the repository root:

```sh
python3 -B prototypes/service_training_preview.py
python3 -B prototypes/service_training_preview.py --preview
python3 -B prototypes/service_training_preview.py --preview-then-dismiss
python3 -B -m unittest discover -s prototypes -p 'test_service_training_preview.py' -v
```

The default command shows only `draft_ready`. The explicit command returns
the fixture example responses with `action: null`. Neither path trains a
model, installs or publishes a capability, places an order, reads a merchant
record, persists data, or contacts an external service.

The dismissal replay shows a preview, explicitly dismisses its current draft,
and checks that a subsequent read returns `unavailable` with no example
responses. A delayed dismissal carrying an old handle cannot dismiss a
replacement, even when the creature and revision are identical. A dismissal
also requires an exact creature and integer revision and an explicit request.
The internal host reset still closes the whole current draft as before.

## Supervised review (v0.3.0)

Inspecting a lesson is not the same as recording a review. The offline
replay can explicitly open a supervision view for the exact current draft
handle, creature and revision. This returns the same fixed examples and a
separate, one-use in-memory review handle. A valid review records either
`reviewed` or `needs-revision`; neither means permission to train, install,
invoke, or publish. Every output has `action: null`. There is no durable
record, evaluator or review of a real merchant or model.

Reopening a pending review retires its old handle. Closing, dismissing, or
replacing the draft retires any pending review even if the new draft has the
same creature and revision. Invalid decisions and wrong-scope requests do
not use up the current review; a successful decision prevents another review
for that draft. The lesson preview remains readable until the draft closes.

```sh
python3 -B prototypes/service_training_preview.py --review reviewed
python3 -B prototypes/service_training_preview.py --review needs-revision
```

Each command emits the review view, the fixed-scope disposition and the
result of deliberately submitting the same handle again (`unavailable`).

### Declining an open review (v0.3.0)

Declining is separate from recording a disposition or dismissing the draft.
Only the exact, current review token with an explicit request can be
declined. The draft and its read-only examples remain available. Delayed
decisions on the declined token are refused; the operator can explicitly
open a fresh review. The fixture does not persist decisions or train models.

```sh
python3 -B prototypes/service_training_preview.py --decline-review
```

The replay emits only the before/after status, the rejected late decision,
and the retained draft status, all with `action: null`.
