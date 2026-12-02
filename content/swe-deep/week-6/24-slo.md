---
day: 24
title: SLOs and error budgets
minutes: 90
type: project
objective: Define one SLO, measure it, and write the response to a breach.
done_when:
- the SLI is measurable from existing data
- the SLO has a window and a target
- the breach action has an owner
sources:
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: OpenTelemetry documentation
  url: https://opentelemetry.io/docs/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
---

## Why this matters

"We aim for high availability" is not a target anyone can act on. An SLO turns it
into arithmetic: this fraction of requests, over this window, must be good, and here
is what we do when the fraction drops. That last clause is the part teams skip, and
it is the only part that changes behaviour during an incident.

## The idea

An SLI is a ratio of good events to valid events, measured from data you already
have. For availability: requests that returned non-5xx, divided by all requests
that were not rejected as invalid. For latency: requests faster than 300 ms,
divided by all requests. The ratio is the number you report; the target is the line
you defend.

An SLO is the target plus a window: 99.9% over 28 days. The complement is the error
budget — 0.1% of events, or about 40 minutes of full outage in 28 days. The budget
is not a score; it is permission to ship. Spend it on deploys and experiments, and
stop spending when it is gone.

Burn rate makes the budget actionable: how fast you are spending relative to the
sustainable rate. A burn rate of 14x over one hour exhausts a 28-day budget in two
days, which is worth waking someone for; a slow 1.1x burn is a ticket, not a page.

```text
SLI      = good_requests / valid_requests
SLO      = 0.999 over 28d
budget   = 1 - SLO                  # 0.001 of the window
burn(t)  = (1 - SLI(t)) / (1 - SLO) # 1.0 = on budget
```

## Build

1. Pick one user-visible behaviour: successful reads, successful writes, or reads
   under a latency threshold. Write it as a sentence a non-engineer could check.
2. Define the good and valid event counts from metrics you already emit. Write the
   exact query, with the status filter and the window.
3. Compute the current SLI over the last 24 hours and over 28 days (or your
   available retention) and record both numbers, with the query next to them.
4. Choose a target you can defend from the last month's data, not from ambition.
   State the window and why that length.
5. Compute the error budget in events and in minutes of full outage, and show the
   arithmetic.
6. Define two burn-rate alerts (fast and slow) with thresholds and windows, and
   explain what each one asks a human to do.
7. Write the breach action: who decides to freeze deploys, what "freeze" covers,
   how the budget is restored, and who owns the follow-up. Name a role and a person.
8. Put the SLO, the queries, and the action in `docs/slo.md`.

## Stretch

Add a second SLO for the queue: fraction of jobs completed within 60 seconds. Then
show what happens to the API SLO when the worker SLO is breached — if the answer is
"nothing", decide whether that is correct or whether the SLI is measuring the wrong
thing.

## Traps

> [!WARNING]
> An SLI built from CPU or memory measures your infrastructure's mood, not the
> user's experience. A service at 95% CPU that answers in 20 ms is fine; a service
> at 20% CPU returning 500s is not.

> [!WARNING]
> A 100% target leaves no error budget, so every deploy is a policy violation and
> the SLO is quietly ignored. Pick a target you can miss occasionally and still
> defend.

> [!WARNING]
> An error budget with no agreed action is a dashboard. Write the freeze rule, the
> owner, and the exit condition before the first breach, not during it.
