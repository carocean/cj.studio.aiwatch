# BP6 held restaurant rating · v0.3.0

The [restaurant scene](../TRANSCRIPT.md#page-06) separates a creature's suggested
2/5 from the diner's response. The replay treats that response as dismissal,
not assent. This interpretation is explicit fixture input, not a language
inference or a policy for interpreting real speech.

From the repository root (Python 3.9+):

```sh
python3 prototypes/restaurant_rating_replay.py --offer
python3 prototypes/restaurant_rating_replay.py --offer --dismiss
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s prototypes -p 'test_restaurant_rating_replay.py' -v
```

Only the currently held offer may be shown or dismissed in its exact diner and
restaurant scope. A new offer, even with the same score, replaces the old one.
Dismissal clears the preview; the CLI emits only a local dismissal event. The
demo uses no real diner, restaurant, receipt, speech, scheduling, persistence,
payment, rating submission, device connection, or network.
