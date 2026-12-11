# Straw-weaving factory report replay (v0.3.0)

[BP page 7](../BP.md#page-07) describes the owner asking for daily visits
and later hearing three separate numbers after leaving: factory visits,
attention to the day's article, and preorders. This is an offline replay of
the count calculation, not of the notification, speech, or publication.

From the repository root, with Python 3.9+ and an installed IANA time-zone
database (no package installation needed when the system provides it):

```sh
python3 prototypes/factory_daily_report.py
python3 -m unittest discover -s prototypes -p 'test_factory_daily_report.py' -v
```

The CLI emits one report for an in-memory fixture; expected counts are
2 visits, 1 attention event for the selected edition and 1 preorder event.
No filesystem database, location feed, real identity, visitor tracking,
device, provider, notification, order, or payment is involved. Output
contains no event IDs, editions, or per-event timestamps.

## Scope and assumptions

- The report is an as-of snapshot for one factory, one local calendar
  date in the declared factory zone (`America/Los_Angeles`), and one exact
  article edition for the attention count. Events observed at or after
  the explicit cutoff are excluded. The observer's travel zone is not
  an input. The repeated hour at fall-back consists of distinct instants.
- Visits, attention and preorders are separate **fixture event counts**,
  not estimates of unique people, sales or conversion. The BP does not
  specify real metric definitions or a reporting cutoff; these are
  replay policies, not claims about the original plan.
- Exact retries count once. A conflicting reuse of the same ID within
  the selected factory fails the whole supplied fixture rather than
  guessing; peer-factory events are not counted. Attention for a
  different edition does not count toward the selected article.
- A caller supplies the complete trusted synthetic snapshot. The
  fixture does not verify telemetry provenance, ingest-time visibility,
  visitor consent, ownership, or publication. A zero count describes only
  the supplied events, not absence of real activity. No actual broadcast
  or automatic report delivery is implemented.

## Cue and explicit read replay

The same BP panel shows a vibration after the owner gets home, followed by
the owner's request to speak. The separate CLI below uses the synthetic
report above; by default it emits a content-free cue, with the counts printed
only when the owner explicitly requests them in the replay.

```sh
python3 prototypes/factory_cue_replay.py
python3 prototypes/factory_cue_replay.py --speak
python3 -m unittest discover -s prototypes -p 'test_factory_cue_replay.py' -v
```

One in-memory replay covers one factory and simulated owner. The owner
must opt in before a cue can be offered. The cue contains no counts and can
be offered only once per factory-local day in this process. A read for the
matching owner, factory and day consumes it. Revocation clears the pending report and
regranting does not replay it. These consumption and revocation rules are
prototype policies, not requirements explicitly specified in the BP.
No durable retries, real user authentication, watch vibration, speech,
location, article approval or publication are implemented. Reporting consent
does not grant publication permission.

The in-process `offer(factory=..., day=..., article_edition=..., events=...)`
operation now takes trusted synthetic events rather than a precomputed
`Report`. The replay derives the private readout for its selected factory,
current local day and exact edition, with the single accepted offer-time
instant as an exclusive cutoff. A later explicit read only consumes the
frozen result; it does not add newly eligible events. This prevents attaching
an unscoped tally to a different day or factory. Invalid fixture records do
not commit the cue; a corrected input can retry the still-eligible day. It
does not authenticate the fixture or grant the caller reporting authority.


### Crossing factory midnight

```sh
python3 prototypes/factory_cue_replay.py --rollover
python3 prototypes/factory_cue_replay.py --rollover --speak
```

The replay accepts an injected aware clock. It computes each operation's day
in the factory zone, not the caller's travel zone. On the first observation
of a new factory date, it discards any unread old report and permits a new
cue if the same owner still subscribes. A stale-day request cannot consume
a new cue. In the demo the two cues are content-free; the explicit read
prints only the new date's 1 visit, 0 attention and 0 preorders. The demo
excludes a prior-day event and an event exactly at its cutoff.

Within a process, regressive clock samples are ignored (they cannot revive
an old cue or consume a new one); repeated DST wall-clock labels are ordered
by UTC instants. The midnight expiry and non-regression rule are replay
policies; BP page 7 specifies daily reports, not expiry or rollback behavior.
This is not a durable entitlement, a trusted time service, or an actual
vibration, notification or speech implementation.

### Replaced or withdrawn article (v0.3.0)

A trusted replay input can call `observe_article(factory=..., day=...,
edition=...)` to select that day's exact article edition, or pass `None`
for withdrawal. An accepted offer also establishes the edition when no
selection has been observed. If the selection changes before the owner asks
to read, the old frozen report is retired. Restoring the former edition
does not revive it or reset the existing one-cue-per-day limit. Repeating an
identical observation does not retire the report, and a different factory
or stale day cannot replace it. This is a local fixture rule, not an article
publication action, a durable restart mechanism, or live visitor tracking.

```sh
python3 prototypes/factory_cue_replay.py --article-replaced --speak
```

The replay prints the original content-free cue and no retired counts.
