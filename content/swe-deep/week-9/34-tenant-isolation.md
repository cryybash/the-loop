---
day: 34
title: Isolation at the boundary
minutes: 90
type: build
objective: Enforce tenant isolation in the database and the request path, not only in application code.
done_when:
- a query without a tenant predicate fails closed
- one tenant cannot exhaust another tenant's request budget
- every denial is logged without the object contents
sources:
- title: PostgreSQL documentation — row security policies
  url: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
  kind: primary
- title: OWASP API Security Top 10
  url: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
  kind: primary
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
---

## Why this matters

Application-level tenancy is one forgot a `WHERE` from being a breach, and the
forgetting happens on the busiest day. Isolation at the boundary means the database
or the repository refuses an unscoped query instead of trusting every caller. The
same session adds the other half of isolation: one tenant's traffic must not be able
to consume another tenant's capacity.

## The idea

Two independent controls, because each has a bypass. PostgreSQL row-level security
filters rows by a policy evaluated against a session variable; the repository guard
raises if a query was built without a tenant. RLS catches the raw query someone
writes at 02:00; the guard catches the missing scope before the query runs at all.

```sql
ALTER TABLE records ENABLE ROW LEVEL SECURITY;
ALTER TABLE records FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON records
  USING (tenant_id = current_setting('app.tenant_id')::bigint);

-- per request, on the same connection, before any query
SET LOCAL app.tenant_id = '42';
```

`FORCE` matters: without it the table owner bypasses the policy, and application
connections often are the owner. `SET LOCAL` scopes the value to the transaction, so
a pooled connection cannot leak tenant 42 into the next request.

The capacity half is a per-tenant rate limit keyed by the authenticated tenant, not
by IP — IPs are shared behind NAT and spoofable at the edge. Count with a token
bucket or a fixed window in the store, and return `429` with `Retry-After` when the
bucket is empty.

## Build

1. Enable RLS on every tenant-owned table with a policy on `tenant_id`, and `FORCE`
   it so the owner is subject to it too.
2. Set the tenant with `SET LOCAL` inside the request transaction, and reset by
   ending the transaction. Verify with a pooled connection that the next request
   does not inherit the value.
3. Add a repository guard: a query builder that requires a tenant and raises
   `UnscopedQuery` if it is absent. Route all queries through it.
4. Attempt the bypasses: a raw query with no policy variable set, a query with the
   wrong tenant, and a direct connection as a superuser. Record each result.
5. Add a per-tenant rate limit with a documented burst and refill rate. Return `429`
   plus `Retry-After` with a real number of seconds.
6. Test fairness: hammer tenant A at its limit and assert tenant B's requests still
   succeed with normal latency.
7. Log every denial with the principal, tenant, route, and reason — no row contents.
8. Record the controls, their bypasses, and the outcomes in `docs/tenancy.md`.

## Stretch

Move the guard from the repository into the database entirely: revoke the app role's
direct table access and expose only views that filter on `current_setting`. Then
list what application code you deleted and what debugging ability you lost.

## Traps

> [!WARNING]
> RLS without `FORCE ROW LEVEL SECURITY` is bypassed by the table owner, which is
> usually the role the app connects as. Test as that exact role, not as a superuser.

> [!WARNING]
> A tenant set once per connection (not per transaction) leaks across pooled
> requests. Use `SET LOCAL` inside the transaction, or reset explicitly on checkout.

> [!WARNING]
> Rate limiting by IP lumps a whole office or carrier NAT into one budget and lets a
> single tenant rotate IPs to bypass it. Key on the authenticated tenant.
