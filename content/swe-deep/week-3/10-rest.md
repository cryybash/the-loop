---
day: 10
title: Resource design and pagination
minutes: 90
type: build
objective: Design resources, pagination, and filtering that survive growth.
done_when:
- the cursor is stable across inserts
- the page size has a default and a maximum
- the filter and sort are documented with examples
sources:
- title: RFC 9110 — HTTP Semantics
  url: https://www.rfc-editor.org/rfc/rfc9110.html
  kind: primary
- title: FastAPI documentation
  url: https://fastapi.tiangolo.com/
  kind: primary
- title: OWASP API Security Top 10
  url: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
  kind: primary
---

## Why this matters

Collections are where APIs quietly become unusable. The first version returns
everything, which works for forty rows and fails at forty thousand — and by then
the response shape is in three clients. Pagination, filtering, and sorting are
cheaper to design on day ten than to retrofit on day four hundred, and the failure
mode is rarely an error: it is a page that skips a row or shows one twice.

## The idea

Offset pagination (`LIMIT 20 OFFSET 40`) counts from the start of a changing list.
Insert a row before the offset and every subsequent page shifts: one item is served
twice, another never. Cursor pagination remembers a position in a stable order, so
inserts elsewhere cannot disturb the page you are reading.

The cursor needs a total order, which means a unique tiebreaker. Ordering by
`created_at` alone is not total: two rows can share a timestamp, and the database
is free to return them in either order between queries. Order by
`(created_at, id)` and seek past the cursor's pair, not past an offset.

```sql
SELECT id, created_at, title
FROM records
WHERE tenant_id = :tenant
  AND (created_at, id) > (:cursor_ts, :cursor_id)
ORDER BY created_at, id
LIMIT :limit;
```

The response carries an opaque `next_cursor` — base64 of the last row's pair — or
`null` at the end. Opaque because the encoding is yours to change; clients must not
parse it. If the sort is user-selectable, the cursor has to encode the sort, or a
client that changes the sort mid-walk gets nonsense.

## Build

1. Write the contract for a collection endpoint before implementing it: default
   page size, maximum page size, allowed `sort` values, allowed filters, and the
   exact shape of `next_cursor`.
2. Implement the cursor as an encoded `(sort_value, id)` pair. Reject an
   unparseable cursor with `400`, and reject a page size above the maximum with the
   documented error rather than silently clamping unless you documented clamping.
3. Implement one equality filter and one range filter. Build each as a parameter,
   never as string interpolation.
4. Test the boundaries: first page, last page (`next_cursor` is null), a page size
   of one, an empty collection, and a page size of zero.
5. Insert a new row between fetching page one and page two, then continue the walk.
   Assert no row is skipped and none is repeated.
6. Fetch every page and count the distinct ids; compare with `SELECT COUNT(*)`
   under the same filter.
7. Record the contract and three example requests in `docs/api.md`, including what
   happens when the filter matches nothing.

## Stretch

Add a second sort — `title` — with the same cursor guarantees, and make the cursor
carry the sort so a mismatched cursor is rejected. Then measure the query time for
page 1 and page 5000 on the same data and explain the difference from the plan.

## Traps

> [!WARNING]
> `ORDER BY created_at` without an `id` tiebreaker makes the cursor unstable: rows
> with identical timestamps can be reordered between queries, so a walk can miss
> them. Always include a unique column last.

> [!WARNING]
> Letting the client choose `limit=1000000` turns pagination into a denial of
> service. Set a default and a hard maximum, and enforce both server-side.

> [!WARNING]
> Building the `WHERE` clause by joining filter strings lets a client inject SQL
> and makes an unindexed filter look like a valid one. Allowlist the filter names
> and bind the values.
