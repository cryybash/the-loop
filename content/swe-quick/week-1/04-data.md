---
day: 4
title: Model the data
minutes: 90
type: build
objective: Write a schema with real constraints and prove the database rejects bad data.
cold_open: 1
done_when:
  - "`swe/schema.sql` has two related tables, a foreign key, and a uniqueness rule"
  - inserting a duplicate and a bad reference both fail with the expected error
  - "`EXPLAIN QUERY PLAN` shows the index used by the list query"
sources:
  - title: SQLite — SQL syntax
    url: https://www.sqlite.org/lang.html
    kind: primary
  - title: SQLite — foreign keys
    url: https://www.sqlite.org/foreignkeys.html
    kind: primary
  - title: Use The Index, Luke — SQL indexing
    url: https://use-the-index-luke.com/
    kind: practice
---

## Why this matters

Application code can be bypassed: a script, a migration, a second service, or a
mistake in a transaction. Constraints in the database are the rules that survive all
of them. A schema without a foreign key and a uniqueness rule is a suggestion. When
the constraint is missing, the bug shows up later as duplicates or orphan rows that
are expensive to clean.

## The idea

A relational model has tables, rows, and keys. A primary key identifies a row. A
foreign key says one table's value must exist in another. A unique constraint says a
value may appear once. A check constraint says a value must satisfy a predicate.
Indexes make lookups fast and writes slightly slower; add one for a query you
actually run.

```sql
CREATE TABLE bookmarks (
  id         INTEGER PRIMARY KEY,
  url        TEXT NOT NULL UNIQUE,
  title      TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE tags (
  bookmark_id INTEGER NOT NULL REFERENCES bookmarks(id) ON DELETE CASCADE,
  name        TEXT NOT NULL,
  PRIMARY KEY (bookmark_id, name)
);
```

SQLite enforces foreign keys only when `PRAGMA foreign_keys=ON` is set per
connection. That is a connection setting, not a schema property. Verify it; do not
assume it.

## Build

1. Create `swe/schema.sql` with `bookmarks` and `tags` as above, plus any columns
   the API needs (for example `updated_at`).
2. Create `swe/seed.sql` with three bookmarks and several tags.
3. Run both with `sqlite3 swe/dev.db < swe/schema.sql` and `< swe/seed.sql`.
4. Prove a duplicate URL fails. Prove a tag for a missing bookmark fails with
   foreign keys enabled. Prove a title of 201 characters fails the check.
5. Run `EXPLAIN QUERY PLAN SELECT * FROM bookmarks WHERE url = ?` and record the
   index it uses.
6. Write `swe/data.md`: the model, the constraints, the index, and one query that
   would be slow without it.
7. Add a migration note: how would you add a `notes` column without losing data?

Keep `dev.db` out of Git. It is local state, not source.

## Stretch

Add a `folders` table with a self-referencing parent and a cycle you must prevent in
application code. Explain why the database cannot easily enforce "no cycles" and
what you would test instead.

## Traps

> [!WARNING]
> `DELETE` without `ON DELETE CASCADE` or a manual cleanup leaves orphan rows.
> Decide the behaviour and encode it.

> [!WARNING]
> A `UNIQUE` index on a nullable column allows multiple `NULL`s in SQLite. If
> "unknown" must be unique, enforce it with a check or a sentinel.

> [!WARNING]
> Adding an index for every column slows writes and rarely matches the query plan.
> Add indexes for measured queries, then recheck the plan.
