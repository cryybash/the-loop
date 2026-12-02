---
day: 33
title: Multi-tenant data model
minutes: 90
type: build
objective: Model tenancy so one client's data cannot be reached through another's request.
done_when:
- every tenant-owned table has a non-null tenant key
- a cross-tenant request is refused without revealing whether the object exists
- the test fails if the tenant predicate is removed
sources:
- title: PostgreSQL documentation — row security policies
  url: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
  kind: primary
- title: OWASP ASVS
  url: https://owasp.org/www-project-application-security-verification-standard/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
---

## Why this matters

Multi-tenancy is not a column; it is a promise that one customer's request can
never reach another customer's row. The first version of that promise is usually a
`WHERE tenant_id = ?` added to the endpoints someone remembered. It holds until a
new endpoint, a background job, or an admin tool forgets it. Modelling tenancy into
the schema and the query path is what makes forgetting hard.

## The idea

Two decisions, both made deliberately. First, where the tenant lives: a `tenant_id`
column on every tenant-owned table, non-null, indexed, and part of every uniqueness
constraint that previously spanned the whole table. A global unique email becomes
unique per tenant; a global slug becomes unique per tenant.

Second, how a request carries it: the tenant is derived from the authenticated
principal, never from a request parameter or body field. A client that can send
`tenant_id` can read another tenant's data by editing JSON.

```sql
CREATE TABLE records (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL REFERENCES tenants(id),
  slug TEXT NOT NULL,
  payload JSONB NOT NULL,
  UNIQUE (tenant_id, slug)
);

CREATE INDEX records_tenant_created ON records (tenant_id, created_at DESC, id DESC);
```

The composite index matches the query you actually run — tenant first, then the sort
— so the scoped list is an index range scan rather than a filter over everything.

Cross-tenant access should look identical to a missing object: `404`, same body,
same timing class. A `403` that says "exists but not yours" is an enumeration
oracle, and in a multi-tenant product it is a business problem, not just a security
one.

## Build

1. Add a `tenants` table and a non-null `tenant_id` foreign key to every tenant-owned
   table. Backfill existing rows to a default tenant before adding the constraint.
2. Rewrite every uniqueness constraint to include `tenant_id`. Write down each one:
   email, slug, external id.
3. Add the composite index for the main list query and check the plan uses it.
4. Derive the tenant from the principal in one dependency, and delete every code
   path that reads a tenant from the request body or query string.
5. Seed two tenants with overlapping slugs and similar records, so a leak would be
   visible rather than an empty response.
6. Write the negative test: authenticate as tenant B, request tenant A's record by
   id, assert `404` and a body identical to a nonexistent id.
7. Run the test twice — once with the tenant predicate, once with it removed — and
   record the failure. Restore it.
8. Record the response and the query plan in `docs/tenancy.md`.

## Stretch

Make the tenant key part of the primary key (`(tenant_id, id)`) instead of a
separate column, and compare the query plans and the foreign-key ergonomics with the
single-column version. Then decide which one you would choose for a service with
thousands of tenants.

## Traps

> [!WARNING]
> A nullable `tenant_id` with a `COALESCE(tenant_id, 0)` fallback silently puts
> legacy rows in a shared bucket. Make it non-null and migrate deliberately.

> [!WARNING]
> Reading the tenant from a header, query parameter, or request body lets the client
> choose its identity. The tenant comes from the authenticated session.

> [!WARNING]
> A test that asserts `403` for cross-tenant access passes while leaking existence.
> Assert `404` and an identical body to the missing-object case.
