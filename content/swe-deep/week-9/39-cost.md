---
day: 39
title: Unit cost and capacity
minutes: 75
type: build
objective: Measure unit cost and find one saving that does not hurt reliability.
done_when:
- unit cost is computed from measured usage, with the inputs listed
- exactly one variable changes between runs
- reliability and latency are rechecked after the change
sources:
- title: AWS Well-Architected — cost optimization pillar
  url: https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/welcome.html
  kind: primary
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
---

## Why this matters

A monthly bill tells you what you spent, not what a request costs. Without a unit
cost you cannot answer the only useful questions: does the new feature pay for
itself, which tenant is unprofitable, and would halving the instance size hurt. The
measurement is arithmetic over data you already have — requests, CPU seconds,
storage, egress — divided by a unit you can defend.

## The idea

Unit cost is total cost of the measured resources divided by units of work: per
thousand requests, per active tenant, per job processed. List the inputs and their
prices, so the number can be recomputed when a price changes. A cost with no inputs
is a rumour.

```text
cost_per_1k_requests =
    (cpu_seconds_per_1k * cpu_price_per_second)
  + (requests_per_1k * avg_db_time * db_price_per_second)
  + (egress_bytes_per_1k * egress_price_per_byte)
  + fixed_share_per_1k
```

The `fixed_share` is where honesty is tested. Allocating the whole database instance
across tenants by request count is a choice, not a truth; say so, and use it
consistently so comparisons between runs mean something. The same for idle capacity:
charging it to nobody makes every unit look cheap.

One change at a time, and recheck the thing you were not optimizing. Cutting
retention, log volume, or replicas saves money and quietly removes the evidence you
need during the next incident. Reliability is part of the cost.

## Build

1. List the cost inputs: compute time, database time, storage, egress, and any fixed
   component with its price. Record where each price came from.
2. Measure per-request usage over a fixed window from metrics you already emit:
   request count, CPU seconds, database time, bytes out.
3. Compute cost per thousand requests and per active tenant, showing the arithmetic
   and the allocation rule for fixed costs.
4. Identify the largest component. Write a hypothesis about why it is large, and one
   change that would reduce it.
5. Apply exactly one change — batch a query, cache a read, compress a response,
   reduce an instance size.
6. Re-measure the same window length under the same load, and recompute the unit
   cost with the same inputs.
7. Recheck reliability and latency: error rate, p95, and any SLO you defined. If they
   moved, say by how much.
8. Record the before/after table and the decision in `docs/cost.md`, including whether
   you would keep the change.

## Stretch

Compute the cost of one tenant's workload separately, including their share of fixed
capacity, and compare it with what they pay or what budget they were given. Then
write the rule you would use to decide whether to optimise for them or ask them to
change their usage pattern.

## Traps

> [!WARNING]
> Comparing this month's bill with last month's confuses traffic changes with
> efficiency changes. Compare unit cost at similar load, or normalise explicitly.

> [!WARNING]
> Saving money by cutting log retention, metrics, or replicas removes the evidence
> you need in an incident. Recheck error rate and recovery time, not just the bill.

> [!WARNING]
> A cost model with no allocation rule for idle capacity makes every tenant look
> profitable and every optimisation look free. State the rule and keep it fixed
> across runs.
