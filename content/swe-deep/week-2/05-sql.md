---
day: 5
title: SQL you will actually use
minutes: 90
type: build
objective: Write joins, aggregates, and window-free reports without an ORM.
done_when:
- each query answers a named question
- the join returns the expected count and no duplicates
- the plan shows an index or explains why a scan is fine
sources:
- title: SQLite documentation
  url: https://www.sqlite.org/docs.html
  kind: primary
- title: PostgreSQL documentation
  url: https://www.postgresql.org/docs/
  kind: primary
- title: MDN — HTTP
  url: https://developer.mozilla.org/en-US/docs/Web/HTTP
  kind: practice
---

## Why this matters

An ORM makes the simple queries pleasant and the wrong queries invisible. Sooner
or later a report, a migration, or an incident needs SQL you wrote yourself, and
that is where row multiplication, missing indexes, and `NULL` semantics stop being
theory. This session is the smallest schema that can still surprise you, queried by
hand until the shapes are predictable.

## The idea

SQL operates on sets, and every clause changes the size of the set. `WHERE` filters
rows, `JOIN` can multiply them, `GROUP BY` collapses them. Most "wrong number"
bugs are a join fan-out: one parent row matched by three child rows becomes three
result rows, and `SUM` over them counts the parent three times.

```sql
-- one row per record, with the number of events: no fan-out
SELECT r.id, r.title, COUNT(e.id) AS events
FROM records AS r
LEFT JOIN events AS e ON e.record_id = r.id
GROUP BY r.id, r.title;

-- who has no events at all
SELECT r.id FROM records AS r
WHERE NOT EXISTS (SELECT 1 FROM events AS e WHERE e.record_id = r.id);
```

`LEFT JOIN` plus `COUNT(e.id)` (not `COUNT(*)`) keeps records with zero events.
`NOT EXISTS` beats `NOT IN` when the subquery can return `NULL`, because
`x NOT IN (1, NULL)` is never true — a filter that silently returns nothing.

Read the plan before you trust a query: `EXPLAIN QUERY PLAN` in SQLite,
`EXPLAIN (ANALYZE, BUFFERS)` in PostgreSQL. A scan on a ten-row table is correct
and fast; the same scan on a million rows is the bug.

## Build

1. Create `schema.sql` with three tables: a parent, a child with a foreign key, and
   a lookup. Add the indexes you believe the queries need.
2. Write `seed.sql` that inserts enough rows to make fan-out visible: at least one
   parent with three children, one with none, and one child with a null optional
   field.
3. Write five named queries in `queries.sql`, each with a comment stating the
   question it answers: filter, join, aggregate, group, and a correlated subquery.
4. For each query, write the expected row count or value in the comment before you
   run it. Run it and compare. Investigate every mismatch as a set-shape mistake,
   not a typo.
5. Prove the join does not duplicate parents: run the join with `COUNT(*)` and with
   `COUNT(DISTINCT r.id)` and explain the difference in one sentence.
6. Run the plan for the query that filters on the foreign key. Record whether it
   uses an index. If it scans, either add the index or write down why the scan is
   fine at this size.
7. Add one deliberately bad query — a filter on an unindexed column over the whole
   table — and record its plan next to the good one.

## Stretch

Write the same report two ways: a `GROUP BY` with a `HAVING` filter, and a
correlated subquery. Compare the plans for both, and say which one you would keep
once the table grows tenfold and why the planner might disagree with you.

## Traps

> [!WARNING]
> `SELECT *` across a join returns duplicate column names that your driver
> silently resolves by position. When two tables both have `id`, you get the wrong
> one and no error. Name every column you actually use.

> [!WARNING]
> `SUM` over a joined row set multiplies the parent value by the number of child
> rows. Aggregate the child side in a subquery, or sum `DISTINCT` only after you
> have convinced yourself that is the right answer.

> [!WARNING]
> An index on `lower(email)` or `created_at::date` does not serve a query written as
> `WHERE email = ?` or `WHERE created_at > ?` unless the expression matches. Check
> the plan, not the index list.
