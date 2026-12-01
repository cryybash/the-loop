---
day: 11
title: README and runbook
minutes: 75
type: build
objective: Write documentation that lets a stranger run, test, and recover the service without asking you.
cold_open: 2
done_when:
  - "`swe/README.md` covers what, install, run, test, config, and API in that order"
  - "`swe/RUNBOOK.md` covers start, stop, health, logs, and rollback"
  - a clean checkout followed only by the README reaches a working request
sources:
  - title: The Twelve-Factor App — dev/prod parity
    url: https://12factor.net/dev-prod-parity
    kind: primary
  - title: Google SRE Book — being on-call
    url: https://sre.google/sre-book/being-on-call/
    kind: primary
  - title: Write the Docs — documentation guide
    url: https://www.writethedocs.org/guide/
    kind: practice
---

## Why this matters

Documentation is the interface to everyone who is not you: the next maintainer, the
person on call, and your future self at 02:00. A README that starts with a paragraph
of history and ends before the run command is worse than none, because it looks like
help. The test is simple: can someone who has never seen the repo get a working
request using only the file?

## The idea

A README answers the first five minutes. A runbook answers the first five minutes
of an incident. They are different documents with different readers.

README order: what it is, prerequisites, install, run, test, configuration, API,
troubleshooting. Put the copy-paste commands early. State the supported version and
the expected output.

RUNBOOK order: purpose, owner, start, stop, health, logs, common failures, rollback,
escalation. Every command must be copy-pasteable and every expected result stated.
A runbook that says "check the logs" is a hint, not a procedure.

```bash
# README
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest -q
BOOKMARKS_TOKEN=dev uvicorn app.main:app --port 8000
```

## Build

1. Write `swe/README.md` in the order above. Include the exact Python version, the
   install command, the run command with environment variables, and one `curl`
   that proves it works.
2. Document the API at the level a client needs: endpoints, auth, errors, and
   pagination. Link to `swe/api.md` for detail instead of duplicating it.
3. Write `swe/RUNBOOK.md`: start, stop, health, where logs go, the three most likely
   failures, and the rollback step.
4. Copy the repo to a temporary directory without `.venv`, `data/`, or caches.
   Follow only the README to a successful request. Record every missing step.
5. Add those steps to the README, delete the temporary copy, and do it again.
6. Add a "known limits" section: one user, localhost only, SQLite, no migrations
   beyond the initial schema. Honesty is part of the contract.

Do not document a command you have not run in the clean checkout. A README with an
untested command is a trap.

## Stretch

Add a `Makefile` or task runner with `run`, `test`, `lint`, and `clean`. Then delete
one target and confirm the README still explains the underlying command, so the
documentation does not depend on the wrapper.

## Traps

> [!WARNING]
> A README that assumes an activated virtualenv fails for the reader who did not
> activate it. Show the command that works from a clean shell.

> [!WARNING]
> A runbook without expected output cannot be followed under stress. Show what
> success looks like.

> [!WARNING]
> Copied API docs drift. Keep one source of truth and link to it.
