---
day: 14
title: Authorization and tenancy
minutes: 90
type: build
objective: Enforce object-level access and a tenant boundary on every request.
done_when:
- the check runs on the server for every object access
- cross-user and cross-tenant requests are refused
- the denial is logged without the object contents
sources:
- title: OWASP ASVS
  url: https://owasp.org/www-project-application-security-verification-standard/
  kind: primary
- title: OWASP API Security Top 10
  url: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
  kind: primary
- title: PortSwigger Web Security Academy
  url: https://portswigger.net/web-security
  kind: practice
---

## Why this matters

Broken object-level authorization is the most common serious flaw in APIs, and it
survives every test that only checks the happy path. The pattern is always the
same: the endpoint authenticates the caller, loads the object by id, and returns
it — without ever asking whether this caller may see this object. Fixing it once,
in a place no handler can forget, is the difference between a policy and a habit.

## The idea

Two layers, two questions. Roles answer "what kind of action may this user
perform". Object-level checks answer "may this user perform it on *this* object".
The second cannot be derived from the first: an `editor` role still may not edit
another tenant's record. Tenancy is the object-level check that matters most here,
because it applies to every table and every query.

Enforce it in the query, not after the fetch:

```python
row = db.execute(
    "SELECT id, title FROM records WHERE id = ? AND tenant_id = ?",
    (record_id, principal.tenant_id),
).fetchone()
if row is None:
    raise NotFound()          # same 404 as a record that never existed
```

Fetching first and then checking has two costs: the object's contents briefly exist
in a process that has no right to them, and any early return or debug branch can
skip the check. A scoped query makes the check structural. If the row is not
visible, it is not there.

Deny by default. A route with no policy should refuse, not allow, and the test for
a new route should be "unauthenticated, wrong tenant, wrong role, allowed" — in that
order. Cache nothing about authorization across requests until you can name the
invalidation.

## Build

1. Add a `principal` object to the request: user id, tenant id, role. Resolve it in
   one dependency, and make it required on every non-public route.
2. Add a policy function per action (`can_read`, `can_write`, `can_delete`) that
   takes the principal and the object's owner or tenant. Keep it pure and unit-test
   it.
3. Scope every query by `tenant_id`, including `get`, `list`, `update`, and
   `delete`. Grep for every `WHERE id =` and confirm none is missing the tenant
   predicate.
4. Return `404` for another tenant's object and `403` only for an action the caller
   can see but may not perform. Test both.
5. Write negative tests: user A reads user B's object in the same tenant, and
   tenant A reads tenant B's object. Assert the exact status and that the body does
   not contain the other object's fields.
6. Log every denial with the principal id, route, and target id — never the object
   contents.
7. Remove the tenant predicate from one query and confirm the negative test fails.
   Restore it.

## Stretch

Replace per-query scoping with PostgreSQL row-level security: set the tenant on the
session, add a policy per table, and run the same tests as a non-owner role. Then
explain which of the two layers you would keep if you could only keep one, and why
the answer is "both".

## Traps

> [!WARNING]
> Filtering the list endpoint in the client or in the response serialiser leaves
> `GET /records/<other-id>` wide open. Authorization belongs where the query is
> built.

> [!WARNING]
> A `role == "admin"` early return inside the policy is an unaudited bypass that
> grows into "admin can do anything including cross-tenant". Model admin as extra
> permissions, not as a skipped check.

> [!WARNING]
> Caching an authorization decision by user id ignores that the object's owner can
> change. Cache by (principal, object, action, version) or not at all.
