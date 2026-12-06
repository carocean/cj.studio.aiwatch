# Air conditioner departure replay · v0.1.0

This offline fixture exercises the non-Wi-Fi air conditioner scenario in [AIWatch BP page 8](../TRANSCRIPT.md#page-08). It lets maintainers check exactly when a confirmed rule requests a reminder, without a device, microphone, or model provider. It cannot send an appliance command.

## Quickstart

Run from the repository root with Python 3.9+ and no dependencies:

```sh
python3 prototypes/air_conditioner_replay.py
python3 -B -m unittest discover -s prototypes -v
```

The CLI prints a JSON trace with the replay version, rule, observations and one reminder request. The second command also runs the separate café scenario tests.

## Confirmation and observation contract

- Call `Replay.confirm(confirmed_at)` with a timestamp on the same replay clock as the acquisition and receipt timestamps of observations. Confirmation times must strictly advance across calls, even after cancellation. An invalid confirmation raises `ValueError`; it does not change the rule state.
- Only samples acquired **strictly after** the current confirmation can affect it. A sample received after confirmation may have been acquired earlier. Samples with the same tick as confirmation are discarded because the clock cannot establish their order.
- A valid in-range sample arms the rule. Sustained out-of-range observations request one reminder for that departure. After firing, seeing the selected appliance in range again can rearm the rule. Other appliances do not change the rule.
- The fixed replay limits are 3 seconds for observation age, 5 seconds for a gap between usable samples, and at least 4 seconds between the first explicit out-of-range sample and the one confirming departure. Unknown or expired readings do not prove departure. These are fixture parameters, not proposed device thresholds.

## Regression and limits

With a new confirmation at tick 5, deliver an in-range observation captured at tick 3 and then outside observations at ticks 6 and 10. There must be no request. A fresh inside observation at tick 11 followed by outside at 12 and 16 must produce one request.

Use comparable timestamps from one replay clock; these checks do not address clock offsets between hardware components. The rule and observations are synthetic. Actual location sensing, permission behavior, speech delivery, and deduplication across restarts are not verified.
