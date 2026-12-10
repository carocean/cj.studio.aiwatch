# AIWatch offline scenario replays

The replay release number is independent of the original business plan edition.

## v0.2.0

- Replay BP6 watch preview and zoom followed by an explicit, read-only phone
  preview of the same dish edition. Retired views cannot hand off a replacement
  dish or revision ([offline dish preview](docs/dish-preview-replay.md)).

- Replay explicit withdrawal of a pending BP8 reminder proposal. The same
  departure inputs remain silent, and confirmation of the withdrawn proposal
  is rejected.

- Replay the BP8 handoff from unavailable deferred shutoff to a separately
  requested and confirmed departure reminder. Link loss alone cannot trigger it
  ([offline handoff](docs/air-conditioner-replay-en.md#offline-handoff)).

- Replay the BP8 room-temperature cue and explicit read separately from an
  inert cooling preference preview ([room comfort](docs/room-comfort-replay.md)).

- Expire an unread simulated factory cue at the factory's local midnight; a
  stale read or backwards sample cannot consume a new cue
  ([offline replay](docs/factory-daily-report.md#crossing-factory-midnight)).


- Add a synthetic BP7 factory daily report with separate visit, exact-edition
  attention, and preorder counters, explicit cutoff, and retry deduplication.
- Replay a content-free report cue and explicit owner-scoped read, without
  sending a notification or granting article publication permission.

## v0.1.0

- Reject air conditioner observations acquired on or before the current confirmation, even if delivered later. Older or duplicate confirmation ticks cannot reopen a cancelled rule.
- Preserve one reminder per confirmed departure, with no appliance command. Cover delayed observations and same-tick ordering with offline regressions.
- Publish the existing café and air conditioner scenarios together as the first tagged replay source snapshot. This is not a device build or a deployed service.

See the [replay guide](docs/air-conditioner-replay-en.md) for use and limitations.
