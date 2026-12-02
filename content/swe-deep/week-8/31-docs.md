---
day: 31
title: Docs, API reference, and runbook
minutes: 75
type: build
objective: Write the documents a new maintainer and an on-call engineer need.
done_when:
- the README gets a clean checkout to a working request
- the API reference matches the implemented statuses
- the runbook covers start, health, rollback, and escalation
sources:
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: Python Packaging User Guide
  url: https://packaging.python.org/en/latest/
  kind: primary
---

## Why this matters

The last mile of a service is the person who did not build it. If a clean checkout
takes an afternoon of tribal knowledge, if the API reference lists a status code
the code no longer returns, if the runbook says "restart the pod" without saying
which one — the service is not handed over, it is still yours. Writing these three
documents is how you find the gaps, because someone else following them is the
test.

## The idea

Three documents, three readers, three jobs. The README gets a new maintainer from a
clean checkout to a working request. The API reference tells a client what the
contract is, generated from the same source as the contract so it cannot drift. The
runbook gets an on-call engineer through the first five minutes of an incident
without thinking.

```markdown
## Runbook: service unhealthy

1. Check `GET /healthz`; note the status and body.
2. `podman logs --tail 200 svc` — look for the request id from the alert.
3. If the database is down: ... (link to the database runbook)
4. If the new version is bad: `./rollback.sh <previous-tag> <digest>`.
5. Escalate to <role> if not resolved in 15 minutes.
```

Every step should be a command with an expected result, and the escalation line
should name a role and a channel. "Contact the team" is not a step.

Generated documentation is the only kind that stays true. If the reference is hand
written, it will describe the version the author had in mind; if it is generated
from the OpenAPI schema the code emits, a wrong doc is a bug in the code.

## Build

1. Write the README: prerequisites, install, configure, run, test, and one `curl`
   that returns a real response. No step may assume a shell you already have.
2. Delete your environment: new directory, clean virtualenv, no cached downloads.
   Follow your own README exactly, and write down every place you had to improvise.
3. Fix the README until the clean run needs no improvisation, then have someone
   else do it while you watch without speaking.
4. Generate the API reference from the schema the service emits. Include methods,
   paths, statuses, error envelope, pagination, and one example per endpoint.
5. Diff the generated reference against your contract tests; every status the tests
   assert should appear, and every documented status should be produced somewhere.
6. Write the runbook: start, health, logs, rollback, escalation, and the three most
   likely failures with a first diagnostic step each.
7. Have someone follow the runbook for a restart and a rollback, with no help from
   you. Record where they stopped.
8. Fix the runbook and repeat once. Note the time it took the second person.

## Stretch

Add a "known limits" section: what the service does not do, at what size it breaks,
and which failure it has not been tested against. Then add the three next tasks you
would pick up. That is the document a new owner actually needs most.

## Traps

> [!WARNING]
> A README tested only by its author is tested against the author's shell history.
> Do the clean checkout in a fresh directory and a fresh virtualenv.

> [!WARNING]
> Hand-maintained API docs drift within one release. Generate them from the schema,
> or assert in CI that they match.

> [!WARNING]
> A runbook with no expected output leaves the reader unable to tell "fixed" from
> "different error". Show the command and what a healthy result looks like.
