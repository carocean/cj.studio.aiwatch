# BP6 synthetic restaurant receipt (v0.3.0)

[BP6 Strange Dishes](../TRANSCRIPT.md#page-06) describes a restaurant visit
ending in a spoken itemization: 56 yuan for the dish plus 2 yuan for tea.
This local replay uses those illustrated amounts. It demonstrates the receipt
projection only, not the BP's automatic ordering, deduction or speech.
The separate generic cue and explicit read are design constraints in this replay,
not claims about how the BP presents the receipt.

From the repository root:

```sh
python3 prototypes/restaurant_receipt_replay.py
python3 prototypes/restaurant_receipt_replay.py --read
python3 prototypes/restaurant_receipt_replay.py --read-line tea
python3 -m unittest discover -s prototypes -p test_restaurant_receipt_replay.py -v
```

The default cue contains no amount or receipt identity. The explicit read
shows two line items in integer minor units (fen) and checks that their sum
matches the fixture total. It requires the local cue's exact handle, receipt
and edition; replacing or dismissing the cue invalidates prior handles.
A valid handle can be read repeatedly while current. A separate one-line
request selects exactly `dish` or `tea` and returns only that kind, its amount
and the currency. It does not return the other line, total, receipt identity
or edition. Unrecognized lines never fall back to a full read. The exact
current cue and explicit request are still required. All output is synthetic;
there is no merchant, account, transaction status assertion, data persistence,
network, real payment or authorization to pay.
