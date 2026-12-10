# Room comfort: cue, read and cooling preview (v0.2.0)

In the first scene on [BP page 8](../BP.md#page-08), the watch vibrates while
the owner is writing. Only after the owner asks it to speak does it say that
the room is at 31°C. The owner then makes a separate request to turn on
the air conditioner. The scene names 22°C as the owner's preference.

This dependency-free Python 3 replay distinguishes those three steps:

```sh
python3 prototypes/room_comfort_replay.py
python3 prototypes/room_comfort_replay.py --speak
python3 prototypes/room_comfort_replay.py --speak --preview-cooling
python3 -m unittest discover -s prototypes -p 'test_room_comfort_replay.py' -v
```

- The cue contains no temperature. The fixture explicitly supplies the cue
  and 31°C observation; the code does not infer a universal heat threshold
  or the owner's concentration.
- Only the matching synthetic owner and room can read the observation. A
  repeated offer or read does not issue another cue or disclose again in
  this one-scene replay. This is a fixture rule, not a BP notification policy.
- Reading 31°C does not request cooling. A separate explicit request can
  show an inert 22°C preference preview; the preview does not expose the
  current reading or consume the read. The field
  `appliance_action_executed` is always false.

The physical state transition in the BP is **not** implemented. The replay
does not specify an aggressive cool-down strategy, choose the lowest device
setpoint, measure room temperature, infer authorization, send a command,
or drive a real watch's vibration or speech. The later
[departure reminder](air-conditioner-replay-en.md) remains an independent
replay and does not receive authority from this preview.
