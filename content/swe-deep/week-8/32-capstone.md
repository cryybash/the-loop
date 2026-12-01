---
day: 32
title: Ship and hand over the service
minutes: 120
type: project
objective: Deliver a tested, observable service with a migration, a deploy, and a rollback.
done_when:
- a clean checkout installs and passes the test suite
- the service deploys, serves, and rolls back from the runbook
- the handover includes the known limits and the next three tasks
sources:
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
- title: Python Packaging User Guide
  url: https://packaging.python.org/en/latest/
  kind: primary
---

## Why this matters

A service is finished when someone else can install it, run it, see that it is
healthy, deploy a change, and roll back without asking you. That is a higher bar
than "the tests pass", and it is the bar this course has been building toward. The
capstone is a handover artifact, not a feature contest.

## The idea

The proof chain:

1. **Clean checkout** — installs, type-checks, tests.
2. **Migration** — creates the schema from an empty database.
3. **Serve** — the documented API answers the documented statuses.
4. **Observe** — one request is traceable, one metric shows traffic, one alert has
   an owner.
5. **Deploy** — a versioned artifact starts behind a health gate.
6. **Roll back** — the previous version returns with one documented command.
7. **Hand over** — the runbook covers the first five minutes of an incident.

If any link depends on your shell history, it is not finished.

## Build

Start from a clean checkout in a fresh directory.

1. Follow the README to install and run the test suite. Record every missing step.
2. Create the database from the migration and seed one record.
3. Exercise the API: create, list, get, update, delete, and each error case.
4. Make one request and find its ID in the log and the trace. Paste the evidence.
5. Build the versioned artifact, deploy it, and pass the health check.
6. Break the new version on purpose and roll back. Record both commands and outputs.
7. Ask someone else to follow the runbook for a restart and a rollback. Fix every
   place they needed your memory.
8. Write `EVIDENCE.md`: commands, outputs, versions, and known limits.

Use fake secrets, a local database, and a local deployment target. Do not put real
customer data or credentials in the repository.

## Stretch

Add one performance measurement (latency and throughput) before and after a change.
Explain whether the change is worth the complexity at the scale you actually have.

## Traps

> [!WARNING]
> A deploy without a health gate is a hope. The gate must fail the deploy, not just
> log a warning.

> [!WARNING]
> A rollback that only works because the database is small is not a rollback. State
> the migration compatibility rule.

> [!WARNING]
> A document that is accurate today and not updated with the code is a future trap.
> Change the docs in the same commit as the behaviour.
