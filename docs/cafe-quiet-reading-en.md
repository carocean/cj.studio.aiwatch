# BP7 café quiet reading (v0.3.0)

In the [BP7 café scene](../TRANSCRIPT.md#page-07), a visitor can ask to
see the conversation without speaking. The offline replay starts at the
avatar, opens a read-only view on request, and exposes a composer only
after a separate explicit request in that view. Non-blank text creates
a synthetic local event only on a separate send action. Dismissing the
view keeps the same venue's accepted messages but does not restore the
composer when reopened. Leaving retires both the view and its membership.

The fixture host must retain the exact membership returned by that
replay instance's current `enter_fixture` call. Copying its venue and
epoch, or passing another replay's membership for the same venue and
epoch, cannot open a view, enable a composer, accept a message, or
produce a send event. Reentering the venue invalidates the previous
membership. The token is in-process fixture identity, not serialized
credentials or production authorization. Reading or writing does not
invoke the separate [mutual remember replay](cafe-remember-replay.md).

From the repository root with Python 3.9 or newer:

```sh
python3 -B prototypes/cafe_text_replay.py
python3 -B -m unittest discover -s prototypes -p 'test_cafe_text_replay.py' -v
```

This replay does not use a microphone, network service, real participants
or a device UI, and does not deliver or persist messages.
