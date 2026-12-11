# Selected vehicle status replay (v0.3.0)

The [BP8 vehicle dialogue](../TRANSCRIPT.md#page-08) separates a watch request
from the moving vehicle creature's report. This replay covers only the latter:
reading a fresh, synthetic state for an explicitly selected vehicle. It does not
implement ignition, cooling, navigation, notification, or real vehicle access.

A local host retains the exact selection returned by the replay. Only newer
observations acquired after that selection populate the readout. Disconnects
and unusable observations clear prior state. A five-second fixture limit
distinguishes fresh state from unavailable state. Switching or closing the
selection does not let an older reply reopen it. These are prototype rules,
not promises about network behavior or vehicle support.

From the repository root:

```sh
python -B -m unittest discover -s prototypes -p test_vehicle_status_replay.py
```

No watch, phone, vehicle or live data is connected.
