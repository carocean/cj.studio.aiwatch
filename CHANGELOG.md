# AIWatch offline scenario replays

The replay release number is independent of the original business plan edition.

## v0.1.0

- Reject air conditioner observations acquired on or before the current confirmation, even if delivered later. Older or duplicate confirmation ticks cannot reopen a cancelled rule.
- Preserve one reminder per confirmed departure, with no appliance command. Cover delayed observations and same-tick ordering with offline regressions.
- Publish the existing café and air conditioner scenarios together as the first tagged replay source snapshot. This is not a device build or a deployed service.

See the [replay guide](docs/air-conditioner-replay-en.md) for use and limitations.
