---
day: 12
title: Ship the service
minutes: 120
type: project
objective: Deliver a tested local service that survives a restart and someone else following the runbook.
cold_open: 2
done_when:
  - "`pytest` passes and `swe/api-tests.sh` matches every documented status"
  - create, list, and delete work against the running service, and data survives a restart
  - a clean checkout from the README reaches a request, and the runbook covers rollback
sources:
  - title: FastAPI documentation
    url: https://fastapi.tiangolo.com/
    kind: primary
  - title: Python Packaging User Guide
    url: https://packaging.python.org/en/latest/
    kind: primary
  - title: Google SRE Book — release engineering
    url: https://sre.google/sre-book/release-engineering/
    kind: practice
---

## Why this matters

This is the artifact the course points at: a small service with a contract, a
schema, tests, configuration, logs, and documentation. It is deliberately local and
boring. The point is not the feature set; it is that every part can be checked by
someone else. That is what "engineer" means in practice.

## The idea

Shipping is a sequence of proofs:

1. **Contract** — the API spec and the tests agree.
2. **Data** — the schema enforces its rules and survives a restart.
3. **Boundary** — validation rejects bad input before storage.
4. **Access** — writes require the token; reads are scoped to local use.
5. **Observability** — one request is traceable by ID, without secrets.
6. **Delivery** — a clean checkout installs, runs, tests, and rolls back from the
   docs alone.

A demo that works only in your terminal is not shipped. A service that cannot be
rolled back is not operated.

```bash
pytest -q
BOOKMARKS_TOKEN=dev uvicorn app.main:app --port 8000
curl -fsS -H "Authorization: Bearer dev" -H "Content-Type: application/json" \
  -d '{"url":"https://example.com","title":"Example","tags":["demo"]}' \
  http://127.0.0.1:8000/bookmarks
```

## Build

This is the course capstone.

1. Freeze the API against `swe/api.md`. Run `swe/api-tests.sh` and fix every mismatch.
2. Add the missing endpoints so create, list, get, update, and delete all work.
3. Run the unit and integration tests. Add one test for each endpoint's failure
   path if it is missing.
4. Stop the server, start it again, and prove the data survives. Record the startup
   command and the row count before and after.
5. Make one request, find its request ID in the response and the log, and paste both
   lines into the evidence file.
6. Copy the repo to a clean directory. Follow only `README.md` to a working request,
   then follow `RUNBOOK.md` for a restart and a rollback. Fix the docs until both
   work without your memory.
7. Write `swe/EVIDENCE.md` with the commands and the observed output. Include one
   known limit and one thing you would do next.

Keep the token fake, the database local, and the service bound to `127.0.0.1`. Do
not deploy this to a public host; it is a learning artifact, not a hardened service.

## Stretch

Add a second client: a small CLI that calls the API through the token. Then add a
contract test that runs the same assertions against the HTTP API and the store.
Explain what the extra layer caught.

## Traps

> [!WARNING]
> A passing test suite with no failure-path tests proves the happy path only. Add
> the rejection cases the API spec promised.

> [!WARNING]
> A clean-checkout test that reuses your virtualenv or database is not clean. Remove
> both before you start.

> [!WARNING]
> Documentation that drifts from the code is a bug. If a command changes, update the
> README in the same commit.
