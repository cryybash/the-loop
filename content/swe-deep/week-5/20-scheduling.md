---
day: 20
title: Schedules and time
minutes: 75
type: build
objective: Run periodic work without double-firing or drifting.
done_when:
- only one worker runs the job
- the missed-run policy is explicit
- the job stores UTC and displays a labelled time zone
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

Scheduled work is the easiest place to accidentally run something twice. Two
instances start at the same time, both read "last run: 10 minutes ago", both decide
the job is due, and the nightly billing run happens twice. The fix is not a bigger
sleep; it is one atomic claim, an explicit policy for missed runs, and a
disciplined relationship with time zones.

## The idea

A schedule is a claim plus an interval. The claim must be atomic, so the check and
the update happen in one statement or under one lock:

```sql
UPDATE jobs
SET locked_until = now() + interval '5 minutes',
    locked_by = :worker
WHERE name = 'nightly-export'
  AND next_run_at <= now()
  AND (locked_until IS NULL OR locked_until < now())
RETURNING id;
```

Zero rows means someone else has it or it is not due. The lock has a lease
(`locked_until`) so a worker that dies releases it without a human; the job must
finish inside the lease, or it needs to extend it while running.

`next_run_at` is stored in UTC. "Run at 02:00 local" is a rule, not a timestamp:
the job computes the next instant in the configured zone and stores the UTC
instant. Otherwise a daylight-saving change silently skips a run or runs it twice.

Missed runs are a product decision. If the worker was down for two hours, does it
catch up (run once now, or once per missed interval) or skip to the next? Write the
choice down; both are defensible, and "whatever the loop does" is not.

## Build

1. Add a `jobs` table: name, `next_run_at` (UTC), `locked_until`, `locked_by`,
   `last_run_at`, and the last status.
2. Implement the atomic claim above for your database. Verify with two connections
   that only one gets a row.
3. Run two worker processes with the same schedule at the same instant. Record
   which one ran the job and that the effect happened once.
4. Kill a worker while it holds the lease. Confirm the second worker picks the job
   up after the lease expires and not before.
5. Implement one missed-run policy: skip to the next future tick, or run once now.
   Write it in `docs/scheduling.md` with the reasoning.
6. Store the display time zone as a named zone (not an offset), render the next run
   in it, and label the zone in the output. Do the arithmetic in UTC.
7. Simulate a DST transition in the configured zone and record what happens to the
   02:00 job. If it fires twice or vanishes, fix the rule.
8. Log each run with the claimed job id, the start and end time, and the outcome.

## Stretch

Add catch-up with a bound: if more than N runs were missed, run once and record how
many were skipped, rather than replaying a backlog. Then measure how long a backlog
replay would have taken and justify the bound with that number.

## Traps

> [!WARNING]
> `if due: run()` followed by `last_run = now` is a race with no lock. Two workers
> both pass the check before either writes. Use one atomic conditional update.

> [!WARNING]
> A lease with no expiry leaves the job locked forever after a crash; a lease
> shorter than the job lets a second worker start while the first is still running.
> Measure the job's duration and set the lease with margin.

> [!WARNING]
> Storing local times and comparing them across a DST boundary double-fires or
> skips the job. Store UTC instants; keep the zone only for the human-readable
> schedule.
