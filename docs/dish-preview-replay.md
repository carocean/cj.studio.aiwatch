# BP6 dish preview on watch and phone · v0.2.0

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
