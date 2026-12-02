---
day: 18
title: Workers and retries
minutes: 90
type: build
objective: Process jobs with bounded retries, backoff, and a dead-letter path.
done_when:
- retries are bounded and backed off
- a permanent failure lands in dead letter with a reason
- the worker shuts down without losing an in-flight job
sources:
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
- title: Julia Evans — debugging and systems
  url: https://jvns.ca/
  kind: practice
---

## Why this matters

Retries are the difference between a blip and an outage. A worker that retries a
permanent failure forever turns one bad message into a spinning CPU and a queue
that never drains; a worker that retries immediately turns a dependency hiccup into
a thundering herd. And a worker that is killed mid-job on every deploy loses exactly
the work it was holding. Bounded retries, backoff, a dead-letter path, and a clean
shutdown are four small pieces of one contract.

## The idea

Classify the failure before you retry it. A timeout, a 503, or a lock conflict is
transient: retry with backoff. A validation error, a 404 on a required parent, or a
deserialisation bug is permanent: retrying is just delay before the dead letter.
Most worker bugs come from treating every exception the same.

Backoff needs jitter. Without it, all workers that failed together retry together,
and the dependency gets the same spike that knocked it over:

```python
delay = min(cap, base * 2 ** attempt) * random.uniform(0.5, 1.0)
```

Record the attempt count and the last error on the message. After the cap, move it
to a dead-letter table with the reason, the payload, and the timestamps — a place a
human can inspect without replaying the queue.

Shutdown is the other half. On `SIGTERM`, stop reserving new work, finish the
in-flight job, ack it, then exit. If the orchestrator's grace period is shorter
than your longest job, you will lose work on every deploy, and no amount of retry
logic fixes that.

## Build

1. Add `attempts`, `last_error`, and `first_seen` to the job record. Persist them,
   not just in memory.
2. Implement the retry policy: a maximum attempt count, exponential backoff with
   jitter, and a cap on the delay. Write the numbers in `docs/queue.md`.
3. Split failures into transient and permanent with an explicit exception type or a
   classification function. Permanent failures skip retries.
4. Add a dead-letter table and a `dead_letter(job, reason)` path that records the
   payload, the error, and the attempt count without dropping the original row.
5. Test a permanent failure: publish a job that raises a validation error, run the
   worker, and assert it lands in dead letter after exactly one attempt.
6. Test a transient failure: fail twice, succeed on the third, and assert the
   recorded delays increase and the effect happened once.
7. Handle `SIGTERM`: stop the reserve loop, await the in-flight task, ack, exit
   zero. Test with a job that sleeps longer than the signal handler's start.
8. Configure the orchestrator's grace period to exceed the longest job and record
   both numbers.

## Stretch

Add a circuit breaker in front of the dependency: after N consecutive failures,
reject new work immediately for a cooldown instead of occupying workers. Measure
the queue depth and the retry count with and without it, and say which one you
would ship.

## Traps

> [!WARNING]
> Retrying a permanent failure forever is a poison message: the queue never drains
> and the dead-letter path is never exercised. Classify, then cap.

> [!WARNING]
> Fixed-delay retries from many workers synchronise into a retry storm that keeps a
> struggling dependency down. Exponential backoff without jitter has the same
> effect at a smaller scale.

> [!WARNING]
> `docker stop` sends `SIGTERM` and then `SIGKILL` after ten seconds by default. If
> the job takes thirty, the ack never happens and the work is redelivered. Raise
> the grace period or shorten the job.
