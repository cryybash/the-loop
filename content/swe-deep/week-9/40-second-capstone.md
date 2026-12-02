---
day: 40
title: Second increment — multi-tenant and load-tested
minutes: 180
type: project
objective: Deliver the multi-tenant increment with an isolation proof, a load test, and a rollback.
done_when:
- a cross-tenant attempt fails closed and the test proves it
- the load test meets the stated SLO or the deviation is explained
- deploy, rollback, and drill runbooks are current and followed without help
sources:
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: OWASP ASVS
  url: https://owasp.org/www-project-application-security-verification-standard/
  kind: primary
- title: PostgreSQL documentation
  url: https://www.postgresql.org/docs/
  kind: primary
---

## Why this matters

The second increment is where the service stops being a demo of good intentions.
Tenancy has to hold under a hostile request, not just a happy-path test; throughput
has to be a number with a method behind it; and the runbook has to work for someone
who was not in the room when it was written. This capstone is an evidence pack, not
a feature list.

## The idea

Four proofs, each with an artefact:

1. **Isolation** — a cross-tenant request fails closed, and the test fails when the
   tenant predicate is removed.
2. **Load** — throughput and latency measured against a stated SLO, with the input
   size and the client count recorded.
3. **Backpressure** — past capacity, the service refuses with the documented status
   and bounded latency, and the shed work is counted.
4. **Recovery** — deploy, break, roll back, and a drill that shows degradation and
   recovery inside the stated objective.

If a proof depends on your memory or your shell, it is not a proof. The test that
fails without the control is the strongest artefact you can produce, because it
survives you leaving.

## Build

1. Start from a clean checkout in a fresh directory. Follow the README to install,
   migrate, and run the tests. Fix every missing step in the README, not in your
   shell.
2. Run the isolation suite: cross-user, cross-tenant read, write, and delete. Record
   the statuses and the bodies, then remove one tenant predicate and show the suite
   failing. Restore it.
3. Run the load test with a recorded method: clients, duration, input size, and the
   read/write mix. Compare p50, p95, p99, throughput, and error rate with the SLO.
4. Push past capacity and record the overload responses, the bounded latency, and
   the count of shed requests.
5. Deploy the versioned artifact, then break the new version and roll back with the
   documented command. Record both the refusal and the restored version and digest.
6. Run one drill from the reliability session end to end and record detection,
   symptom, recovery time, and the alert that fired.
7. Recompute unit cost from the current metrics and note the largest component.
8. Update the runbook with anything you had to look up, and have someone follow the
   deploy and rollback sections without help.
9. Write `HANDOVER.md`: what the service does, its limits, its SLOs, the known gaps,
   and the next three tasks, each with a reason.

## Stretch

Add a regression gate to CI that runs the isolation test and a short smoke load test
on every merge. Then measure how much longer the pipeline takes and decide whether
the protection is worth the wait.

## Traps

> [!WARNING]
> An isolation proof that only tests the happy path proves nothing about
> isolation. The test must attempt the cross-tenant request and assert the refusal.

> [!WARNING]
> A load-test number with no input size, client count, or duration is not
> reproducible and will be argued about. Record the method with the result.

> [!WARNING]
> A runbook that you alone can follow is a single point of failure. Watch someone
> else use it before you call the handover complete.
