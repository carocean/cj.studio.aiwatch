# BP6 dish preview on watch and phone · v0.3.0

The [restaurant vignette](../TRANSCRIPT.md#page-06) shows a diner asking for a
dish image on the watch, asking to zoom it, and separately asking to see the
details on the phone. This offline replay exercises that read-only sequence
for engineers evaluating how interaction state moves across form factors.

| Explicit request | Output |
| --- | --- |
| Show a specific dish edition | Watch title and image reference, with a view identifier. |
| Zoom the current watch view | The same title and image at the requested scale (1–3). |
| Show that view on the phone | The same dish edition, with synthetic ingredients, monthly sales, rating and price. |

The watch and phone outputs are JSON records, not pixels or device messages.
Menu updates for the selected dish invalidate the active view rather than
quietly substituting a revised menu edition; other dishes' updates do not.
Selecting another dish also retires the old view. A stale view, wrong owner,
or wrong restaurant returns no phone preview. The diner can explicitly reopen
the new dish edition. The caller supplies the owner and restaurant fixture;
this is a scope check, not real authentication.

From the repository root, with Python 3.9 or newer:

```sh
python prototypes/dish_preview_replay.py --show --zoom 2
python prototypes/dish_preview_replay.py --show --zoom 2 --phone
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s prototypes -v
```

The first invocation produces two `watch_dish_preview` records, the second
adds one `phone_dish_preview` record. Running with no flags produces no preview;
`--phone` alone is rejected. Numeric fixture fields encode rating in tenths
of a point and price in yuan hundredths (fen). Sales, rating and ingredients are
invented test data, not claims about an actual restaurant. The zoom level is a
display parameter, not image decoding. No recognition, ranking, ordering,
payment, rating submission, notification, network, or device delivery is
implemented or exercised.

### Selected foreground receiver (v0.3.0)

[BP3](../BP.md#page-03) describes showing a service on an auxiliary display;
[BP6](../BP.md#page-06) asks for more detail about the watch-selected dish on
the phone. This separate offline boundary extends the dish replay without
changing its original stateless projection or CLI. The host fixture selects
one foreground phone session explicitly. Preparing an offer binds the venue,
watch view, exact dish edition and that receiver session. Transport
acknowledgement alone produces no display data. A separate one-shot foreground
render returns the identical rich, read-only card, never an order or an input.

A newer offer retires the prior one. Retiring or reselecting the same phone
requires a fresh explicit offer; backgrounding is simulated by retiring the
foreground session. A new watch selection, relevant menu edition, cancellation
or reaching the expiry tick makes late events inert. Watch zoom does not change
the selected dish edition. Ticks are supplied by the local fixture, not an
external clock. No pairing, network transport, native presentation, authentication,
background trigger, persisted device state, or payment is implemented.

```sh
python3 -m unittest discover -s prototypes -p 'test_dish*_replay.py'
```

### Foreground device role changes (v0.3.0)

BP3 distinguishes requesting a phone for input from requesting a larger
display for the current service. The fixture can now observe a selected
receiver moving into the background or changing from `service-display` to
`text-input`; neither state can prepare a display. An accepted observation
must belong to the exact receiver session and have a strictly increasing
positive integer sequence. An unavailable observation discards prepared
and acknowledged offers rather than deferring them. A fresh foreground
display observation permits a new explicit request only. It cannot resume
the old card or grant input, ordering, device pairing, mirroring, or
background display. The observation source in this replay is trusted local
test code, not a device channel.

### Contradictory foreground observations (v0.3.0)

Original blueprint p. 3 distinguishes requested input from a service display.
The internal foreground dish replay illustrates the specific p. 6 dish scene,
not the distinct p. 7 request to enter text in the café. It does not present a
window on a locked or standby phone.

If two observations at the same sequence disagree about foreground display
eligibility, the fixture withholds the card and retires the old offer. The
duplicate is not accepted as an update. Only strictly newer usable information
can make the receiver eligible again; the user must still request a fresh
offer. Run `python3 prototypes/dish_preview_replay.py --show --foreground-reconnect`
to see the old offer withheld, no automatic render after reconnect, and one
read-only rich card after a new request, acknowledgement and render. The older
stateless `--phone` path is unchanged. No native link or text entry is exercised.
