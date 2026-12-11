# BP10 ecology: offline scoped catalog discovery (v0.3.0)

[Original redacted BP10](../BP.md#page-10) depicts an ecosystem across geography,
commerce, social activity, and industries. The named companies are illustrations
in the plan, not integrated providers. The following is an engineering derivation,
not an implementation of an ecosystem or a default app directory.

An explicitly requested preview lists independent synthetic providers matching
both the requested domain and capability. The caller supplies the simulated host
discovery scope anew on every call. Nothing is inferred from a past query. Missing
scope or opt-in returns no rows; a valid request with no exact matches does not
fall back to a different domain or capability. Returned metadata is inert: no
selection, endpoint, external request, subscription, contact, payment, or durable
grant follows. All responses have `action: null`. This local test is not an
authentication or live provider integration. No private data or packages are used.

From the repository root with Python 3:

```sh
python3 prototypes/ecology_discovery_replay.py geography preview --scope geography
python3 prototypes/ecology_discovery_replay.py geography preview --scope geography --request
python3 -m unittest discover -s prototypes -p 'test_*_replay.py'
```

The first invocation returns no providers. The second returns two matching
fictional geography entries with no chosen provider or automatic call. The tests
also check exact capability matching, revoked scope, and response mutation.

### Explicit selection recheck

A separate opt-in metadata view takes the exact fixture ID, domain, capability,
and immutable catalog observation that the user was shown. The host supplies
its current observation and scope afresh; selecting a row does not authorize it.
A new observation retires the old choice even when the visible rows happen to
match. A removed provider does not select another one, and a withdrawn domain
cannot expose previous details. The original discovery invocation and full-catalog output remain unchanged. This
fixture trusts the host to supply true current observations; it does not provide
a durable monotonic store, authentication, network or subscription capability.

```sh
python3 -m unittest discover -s prototypes -p 'test_ecology*_replay.py'
```

### Ordered host replay

The opt-in in-memory host adapter accepts a single fixture snapshot containing
the catalog and visible domains together. Host sequence must increase. Even
with a newer sequence, a snapshot cannot rewind catalog revision or replace the
rows at an existing catalog revision. Duplicate or malformed input leaves the
accepted view unchanged. A scope-only revocation may keep the catalog revision;
a later genuine regrant still requires a new view and explicit selection. A
retired sequence cannot be used to preview metadata after reordering or regrant.
This is a local fixture, not authenticated delivery, durable replay protection,
access control, a subscription, or a provider call. The CLI remains stateless.

```sh
python3 -m unittest discover -s prototypes -p 'test_ecology_host_replay.py'
```

### Incomplete catalog coverage

A complete host observation with no exact match still returns `no_match`.
When the host's synthetic observation is incomplete, absence of an exact
row instead returns `unknown`. One or more positively observed exact rows
return `partial_preview`; those rows can be opened only by explicitly
selecting the exact fixture under the same observation and scope.
Neither response infers a fallback or uses the previous catalog.
Changing the completeness of an ordered snapshot requires a new catalog
revision. Absent opt-in or domain scope still returns `unavailable`.

```sh
python3 prototypes/ecology_discovery_replay.py geography preview --scope geography --request --partial-catalog
python3 prototypes/ecology_discovery_replay.py geography preview --scope geography --request --partial-catalog --observed-fixture fixture-atlas
```

These commands return `unknown` and `partial_preview`, respectively.
The latter lists only the Atlas fixture. This is an offline coverage fixture,
not provider outage detection, network retry, automatic selection, or execution.
