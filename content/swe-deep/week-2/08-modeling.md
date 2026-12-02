---
day: 8
title: Domain modeling and boundaries
minutes: 90
type: build
objective: Draw the domain, choose the aggregates, and keep persistence out of the API shape.
done_when:
- every invariant has one enforcement point
- the API response shape is not the table row
- one boundary can be replaced in a test
sources:
- title: OWASP ASVS
  url: https://owasp.org/www-project-application-security-verification-standard/
  kind: primary
- title: PostgreSQL documentation
  url: https://www.postgresql.org/docs/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
---

## Why this matters

The API shape outlives the schema. Clients build against field names and status
codes; migrations, normalisation, and a new persistence choice happen behind them.
If the response is a serialised database row, every schema decision becomes a
public API change, and every future refactor is a negotiation with clients you
cannot see. Modelling the domain first is how you keep that door closed.

## The idea

Start from invariants, not tables. An invariant is a sentence that must stay true
no matter which code path runs: "a record always belongs to exactly one tenant",
"a closed record cannot be reopened", "sum of line items equals the total". Each
invariant needs exactly one enforcement point — a database constraint, a domain
method, a state machine — and every other layer defers to it. Two enforcement
points drift; zero is a bug waiting for a second writer.

Then draw the boundary. The repository is the seam between domain objects and
rows: it takes and returns domain types, and it hides SQL, sessions, and column
names. The API mapper is a second seam: it takes domain objects and produces
response objects with names and shapes chosen for clients.

```python
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Record:
    id: str
    tenant_id: str
    title: str
    status: Status

    def close(self) -> "Record":
        if self.status is not Status.OPEN:
            raise DomainError("record is not open")
        return replace(self, status=Status.CLOSED)
```

The domain object refuses the invalid transition without knowing about HTTP or
SQL. The repository stores it; the API mapper decides that clients see
`"is_open": true` rather than a `status` enum.

## Build

1. Write the domain on paper: three or four entities, and the relationships with
   their cardinality. Mark the aggregate root — the entity whose invariants span
   the others.
2. List every invariant as a sentence, and next to each write the single place it
   is enforced: a `CHECK`, a unique index, a foreign key, or a method.
3. Implement the entities as dataclasses or small classes with methods for the
   legal transitions and errors for the illegal ones.
4. Define one repository interface for the aggregate root, with `get`, `add`, and
   the one query the API needs. Implement it against your database.
5. Write a fake implementation of the same interface in tests, backed by a dict,
   and run the API tests against it. If they pass, the boundary is real.
6. Write the API response mapper separately from the row mapping. Assert in a test
   that the response has no snake_case column names and no internal fields.
7. Rename one database column and show the API response does not change.
8. Record the invariant-to-enforcement table in `docs/domain.md`.

## Stretch

Add a second consumer of the same aggregate — a background job that packages
records for export. Give it its own read model rather than reusing the API
response type, and explain what you gained and what duplication you accepted.

## Traps

> [!WARNING]
> Serialising the ORM row or the `SELECT *` dict straight into the response leaks
> every column you add later, including ones you meant to keep internal. Map
> explicitly, field by field, and default to omission.

> [!WARNING]
> Enforcing an invariant in the service *and* in a database trigger sounds
> defensive until the two disagree and the trigger wins in production but not in
> tests. Pick one owner, and test that owner directly.

> [!WARNING]
> A repository that returns cursors, sessions, or query builders has not hidden
> persistence; it has moved it. Return domain objects or plain values, and let
> callers ask for what they need in domain terms.
