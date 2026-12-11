"""Render a selected BP3 display window as an inert local HTML fragment."""

from html import escape


def render_display(replay, receiver, window, *, summary):
    """Return HTML only for the exact current display window, never a form."""
    current = replay.resolve(receiver, window)
    if current is None or current.allows_writing:
        return None
    if type(summary) is not str or len(summary) > 240 or not summary.strip():
        return None
    # Keep mode and all markup locally fixed; scene and summary are text.
    kind = "tablet" if current.receiver.kind == "PAD" else "computer"
    return (
        f'<article class="assistive-window assistive-window-{kind}">'
        f'<h1>{escape(current.scene)}</h1>'
        f'<p>{escape(summary)}</p>'
        '</article>'
    )
