---
day: 35
title: Scaling background work
minutes: 90
type: build
objective: Add consumers without duplicating effects or starving one tenant.
done_when:
- a slow tenant does not block another tenant's jobs
- a repeated message still produces one effect
- throughput and per-tenant latency are measured, not estimated
sources:
- title: RabbitMQ — reliability guide
  url: https://www.rabbitmq.com/reliability.html
  kind: primary
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
---

## Why this matters

One queue and two consumers is easy. The trouble starts when one tenant publishes a
batch of slow jobs: with a single FIFO, every other tenant waits behind it, and
adding consumers does not help because the head of the queue is still one job. This
session is about turning a queue into a fair, measurable system — partitioned,
bounded per tenant, and honest about duplicates.

## The idea

Partition by tenant so ordering is preserved within a tenant and never across one.
Each partition has its own backlog, so a slow tenant delays only its own work. The
consumer count is then a separate decision from the partition count: you can run two
consumers over many partitions, and each takes from more than one.

Fairness needs a cap. Per-tenant concurrency limits stop one tenant's backlog from
occupying every worker slot; a round-robin or weighted fetch across partitions stops
one partition from starving the others. Without a cap, "two consumers" just means
one tenant can use both.

```python
async def next_job():
    for tenant in scheduler.order():          # round-robin, not FIFO
        if inflight[tenant] >= max_per_tenant:
            continue
        msg = await queues[tenant].reserve(timeout=1)
        if msg:
            inflight[tenant] += 1
            return msg
    await asyncio.sleep(0.05)
```

The duplicate rule does not change with partitioning: at-least-once delivery still
means a repeated message, so the dedupe key must be per logical effect, not per
partition offset.

## Build

1. Partition the queue by tenant — separate tables, separate queues, or a partition
   key with a per-partition consumer. Write down which, and why.
2. Add a per-tenant concurrency cap and a fair selection order across partitions.
   The cap must be enforced by the scheduler, not by hope.
3. Seed two tenants: one with a hundred fast jobs, one with five jobs that each sleep
   for several seconds.
4. Run two consumers and measure per-tenant completion latency and total throughput.
   Record the numbers with the input sizes.
5. Show the slow tenant does not block the fast one: the fast tenant's p95 stays
   within a stated bound while the slow backlog drains.
6. Re-run with the cap removed and record the starvation. Restore the cap.
7. Deliver one message twice and prove the dedupe key still yields one effect across
   partitions.
8. Document the partition key, the cap, and the measured numbers in `docs/queue.md`.

## Stretch

Add weighted fairness: tenant A paid for twice the throughput and gets a larger
concurrency share. Measure whether the weights actually hold when one tenant's jobs
are slower, and write down the rule for what "share" means when job costs differ.

## Traps

> [!WARNING]
> Partitioning without a per-tenant cap lets one tenant's backlog occupy every
> consumer slot; the partition exists but the starvation remains. Cap concurrency
> per tenant.

> [!WARNING]
> An unbounded prefetch lets one consumer hoard hundreds of messages from a single
> partition, so the second consumer idles while work waits. Set prefetch to a small
> number.

> [!WARNING]
> Deduping by queue offset or delivery id fails across partitions and retries. The
> key must identify the logical effect — same rule as the single-queue case.
