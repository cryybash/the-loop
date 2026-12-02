---
day: 19
title: Idempotency and exactly-once effects
minutes: 90
type: build
objective: Make a retried request produce one effect, not two.
done_when:
- the replay returns the original result
- a different body with the same key is rejected
- the key has a retention window and an owner
sources:
- title: RFC 9110 — HTTP Semantics
  url: https://www.rfc-editor.org/rfc/rfc9110.html
  kind: primary
- title: OWASP API Security Top 10
  url: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
---

## Why this matters

A client that times out on a create has no idea whether the server created
anything. The useful answer is not "retry and hope" but a key that makes the second
attempt return the first attempt's result. Every payment API, every order API, and
every webhook receiver needs this, and the version that only checks "have I seen
this key" without storing the response still double-charges on the race.

## The idea

An idempotency key identifies a logical operation, not an attempt. The client
generates one UUID when it decides to create something, and reuses it across every
network retry. The server stores, under that key, the request fingerprint and the
response it produced — then replays the stored response on a repeat.

```sql
CREATE TABLE idempotency (
  key TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  request_hash TEXT NOT NULL,
  status INTEGER NOT NULL,
  response TEXT NOT NULL,
  created_at TIMESTAMP NOT NULL
);
```

Three rules make it work. The `PRIMARY KEY` makes the "insert the key" step the
concurrency control: two simultaneous requests race, one wins, the loser waits or
returns a conflict rather than executing twice. The `request_hash` catches a
different body under the same key — reject with `409`, do not silently replay the
old result. A retention window bounds the table: keys older than, say, 24 hours are
deleted, and the doc says so.

The scope matters as much as the key. Keys are per owner and per operation: a key
from tenant A must not let tenant B replay or block anything.

## Build

1. Add the idempotency table with a key scoped by owner, a request hash, the stored
   status and body, and a timestamp.
2. Accept `Idempotency-Key` on the create endpoint. Require it, or document what
   happens when it is absent — a chosen behaviour, not an accident.
3. On request: hash the canonical body, attempt to insert the key. If it already
   exists, compare hashes.
4. Same hash: return the stored status and body, unchanged, with no new side effect.
   Different hash: return `409` and do not touch the original.
5. Make the create and the key insert happen in one transaction, so a crash cannot
   leave a key with no result or a result with no key.
6. Test the replay: create, capture the response, repeat the identical request, and
   assert the same id comes back and the row count is one.
7. Test the conflict: same key, different body, assert `409` and unchanged store.
8. Test concurrency: fire two identical requests at once; assert one row and two
   identical responses (or one `409`, if that is your documented choice).
9. Document the retention window and who deletes expired keys.

## Stretch

Make the replay safe across a deploy: store a schema version with the response so a
replay after an upgrade returns a body the current code can still serve, or refuses
cleanly. Then decide what a replay should return when the original request is still
in progress — `409` with `Retry-After`, or a wait — and implement it.

## Traps

> [!WARNING]
> Generating the key inside the retry loop creates a new key per attempt, which is
> the same as having no key. The key belongs to the logical operation on the client
> side, once.

> [!WARNING]
> Storing the key without hashing the body means a client bug that reuses a key for
> a different record silently returns the wrong object. Hash the canonical body and
> reject mismatches.

> [!WARNING]
> A key table with no retention window grows forever and its index becomes a
> liability. Pick a window longer than your longest client retry, and delete on a
> schedule.
