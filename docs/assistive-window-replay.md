# Explicit PAD/PC assistive window (v0.3.0)

[BP page 3](../TRANSCRIPT.md#page-03) keeps the watch as the normal surface
and explicitly names tablet and computer when large-screen display or
writing is wanted. This offline replay models only selection and window
authorization and a local display-only fragment, not discovery, pairing,
transport, device rendering, or writing.
The split between display and write requests is a fixture policy, not
a device protocol specified by the BP.

An explicit choice of PAD or PC creates a receiver identity. Explicit display
preparation carries no writing authority. A separately requested write
window replaces the previous window. Another receiver, a reconstructed
record, disconnect, or reselection cannot revive an old window. No fallback
to another screen is implied. All inputs are synthetic.

```sh
python3 -m unittest discover -s prototypes -p 'test_assistive_window_replay.py'
```

## Local display preview

`render_display(replay, receiver, window, summary=...)` returns a local HTML
fragment for the current receiver and exact display window. Tablet and computer
fragments use distinct layout hooks; the scene and summary are escaped as text.
Missing, replaced, disconnected, or write-mode windows return no fragment. The
renderer does not create forms or connections. Returned text is a point-in-time
snapshot, not a live display; call again to render current state rather than
caching a preview across window transitions. No real browser or device is tested.

```sh
python3 -m unittest discover -s prototypes -p 'test_assistive_window_renderer.py'
```

An explicit dismissal of the current window keeps the selected receiver but
withdraws the preview. A stale dismissal has no effect on a replacement.
This window lifecycle is a replay policy, not a device protocol specified by
the BP.
