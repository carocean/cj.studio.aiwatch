# BP6 mutual encounter review (v0.3.0)

The [Encountered Love scenario on BP6](../TRANSCRIPT.md#page-06)
distinguishes permission to talk to an AI cat from permission to meet its
owner in person. Later, the stand-in reports willingness to talk and the
user separately asks to dial. This offline test models **only** the
boundary between intent to remember an encounter and permission to act.
A reciprocal, expiring review is an engineering interpretation, not a
quoted BP6 feature or the separate BP7 café conversation. The radar,
red-envelope game, contact disclosure, and call are outside this replay.

Two fixed synthetic sides can each choose explicitly in one fixture
round. No intent or only one side yields the same result: deferred, no
action and no indication of who opted in. Duplicates cannot stand in for
the other side. Mutual intent yields only a review-ready flag; withdrawal
on either side clears that readiness. Expiry is exclusive (at the exact
deadline the review becomes unavailable), and starting another round
clears all prior choices. The test host supplies the monotonic decision
time; it is not taken from a transcript or a remote client. The round
lifetime is a fixture bound, not a production timing policy.

The replay never records or shares real identities, finds or geolocates
a person, dispatches a message, proposes a real match, makes a payment
or initiates a call. There is no persistence, network, or device adapter.

```sh
python3 -B prototypes/encounter_review_replay.py
python3 -B prototypes/encounter_review_replay.py --reciprocal
python3 -B prototypes/encounter_review_replay.py --reciprocal --expired
python3 -B -m unittest discover -s prototypes -v
```
