---
day: 29
title: Performance under load
minutes: 90
type: build
objective: Measure a bottleneck and improve one number without guessing.
done_when:
- the test method and input size are recorded
- only one variable changes between runs
- the improvement or lack of it is explained with evidence
sources:
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: Julia Evans — debugging and systems
  url: https://jvns.ca/
  kind: practice
- title: PostgreSQL documentation
  url: https://www.postgresql.org/docs/
  kind: primary
---

## Why this matters

Performance work without measurement is a sequence of confident guesses, most of
them wrong. The database everyone suspects is often idle while a lock or a
serialisation step owns the latency. A load test with a recorded method turns "it
feels slower" into a number you can defend, and a single-variable change is what
lets you claim the number moved because of you.

## The idea

Measure a distribution, not a mean. Report p50, p95, and p99 plus throughput,
because the tail is where timeouts and retries live, and the mean hides it. Also
record the error rate: a change that improves latency by failing fast is not an
improvement.

Find the bottleneck before changing anything. While running the load, look at
where time goes: database query time and lock waits, CPU saturation on the service,
or time spent waiting on a mutex or pool. Only one of those is worth your afternoon,
and the metrics from week 6 tell you which.

```python
# one variable per run, same input, same duration
result = run_load(clients=8, seconds=60, seed=7)
print({
    "rps": result.rps,
    "p50_ms": result.p50, "p95_ms": result.p95, "p99_ms": result.p99,
    "errors": result.errors,
})
```

If your client saturates its own CPU before the service does, you measured the
client. Use enough clients and a machine that is not the one running the service.

## Build

1. Write the load script: fixed number of concurrent clients, fixed duration, a
   seeded mix of reads and writes, and a recorded input size (rows in the table).
2. Warm up for ten seconds, then measure for sixty. Record rps, p50, p95, p99, and
   the error count.
3. While the load runs, capture the evidence that identifies the bottleneck: the
   database's slow query log or `pg_stat_activity` waits, `py-spy dump` on the
   service, and CPU usage per process.
4. Write the hypothesis in one sentence, naming the component and the mechanism.
5. Change exactly one thing: add an index, raise the pool size, remove a
   serialisation, batch a query. Nothing else.
6. Re-run with the same inputs, clients, and duration. Record the new numbers beside
   the old ones.
7. Explain the result, including if nothing improved. A null result with evidence is
   a finding; keep it.
8. Put the method, the numbers, and the bottleneck in `docs/performance.md`.

## Stretch

Find the knee: increase concurrency in steps and plot throughput and p95 against
clients. Identify the point where latency rises while throughput stops improving,
and check it against the pool size or the CPU count. That point, not the peak rps,
is your capacity.

## Traps

> [!WARNING]
> Changing the index, the pool size, and the query in one commit means you cannot
> attribute the improvement. One variable per run, or you have a story, not a
> measurement.

> [!WARNING]
> A load generator on the same CPU as the service competes with it, so both numbers
> are wrong. Run the client elsewhere, or at least watch its CPU.

> [!WARNING]
> Benchmarking a cold process measures import time and cache misses. Warm up and
> say how long, or the first run defines your "before".
