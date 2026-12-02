---
day: 6
title: Schema and migrations
minutes: 90
type: build
objective: Change a live schema without losing data or breaking a running service.
done_when:
- the migration is forward-only and idempotent where possible
- the backfill is separate from the constraint change
- a rollback or restore step is tested
sources:
- title: PostgreSQL documentation
  url: https://www.postgresql.org/docs/
  kind: primary
- title: SQLite documentation
  url: https://www.sqlite.org/docs.html
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
---

## Why this matters

Schema changes are the part of a deploy that cannot be rolled back by restarting
the old image. The service can run two versions at once during a rolling deploy,
and both talk to the same database. A migration that assumes the code and the
schema change together will lock a table, break the old pods, or lose rows — and
the failure shows up as a timeout in a request path that has nothing to do with
the migration.

## The idea

Expand, then contract. Adding a nullable column is fast and backward compatible.
Backfilling it is a data operation, run in batches, separately from any constraint.
Making it `NOT NULL` is a third step, done only after every writer fills it and
every reader can cope. Removing the old column is a fourth step, in a later
release, after nothing reads it.

```sql
-- migration 004: add, no constraint, no default rewrite
ALTER TABLE records ADD COLUMN tenant_id BIGINT;

-- migration 005: backfill in batches, resumable, no long transaction
UPDATE records SET tenant_id = 1
WHERE tenant_id IS NULL AND id IN (
  SELECT id FROM records WHERE tenant_id IS NULL LIMIT 1000
);

-- migration 006: now the constraint is cheap to validate
ALTER TABLE records ALTER COLUMN tenant_id SET NOT NULL;
```

Each step is forward-only and safe to re-run: the `WHERE tenant_id IS NULL` makes
the backfill a no-op the second time. The whole sequence is boring, which is what
you want at 02:00.

The lock matters more than the syntax. In PostgreSQL, `ALTER TABLE ... SET NOT
NULL` takes an `ACCESS EXCLUSIVE` lock and scans the table to validate; a column
added with a volatile default rewrites every row. In SQLite, many `ALTER TABLE`
forms are not supported at all and the safe path is a new table plus a copy. Know
which engine you are on before you promise "no downtime".

## Build

1. Copy the database with its seed data to a scratch file, keeping the copy so you
   can re-run the migration from the same starting point.
2. Write migration 1: add a nullable column. Time it and record the lock it takes.
3. Write the backfill as a separate script or migration that updates in bounded
   batches and is safe to interrupt and re-run. Run it twice; the second run must
   change zero rows.
4. Write migration 2: make the column required. Measure how long it holds the lock
   on your data size.
5. Write the rollback path: either a tested down-migration, or a documented
   restore-from-copy with the exact command. Test whichever you chose.
6. Run the whole sequence on a fresh copy from zero and record the total time and
   the longest lock.
7. Document, in `docs/migrations.md`, the compatibility rule for a rolling deploy:
   which version of the code can read the schema before and after each step.

## Stretch

Add a column with a non-null default on a table large enough that the rewrite is
visible. Compare the plan and duration with the expand/contract sequence for the
same change. Write down the data size at which you would refuse the one-step
version in a live system.

## Traps

> [!WARNING]
> Backfilling a million rows inside the same transaction as the `NOT NULL` change
> holds locks for the whole update and can block every write. Split the data change
> from the schema change, and commit in batches.

> [!WARNING]
> Dropping the old column in the same release that stops writing it leaves no
> rollback: the previous image still selects that column and fails on startup.
> Remove it one release later, after the deploy is old news.

> [!WARNING]
> A migration that reads or writes application data via the ORM couples the schema
> history to today's model classes. When a model changes, old migrations stop
> running. Migrations should use raw SQL and freeze the shape they expect.
