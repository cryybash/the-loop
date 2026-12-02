---
day: 36
title: Backpressure and load shedding
minutes: 90
type: build
objective: Shed load deliberately before the service falls over.
done_when:
- overload returns the documented status and a retry hint
- latency stays bounded while the load is above capacity
- shed work is counted and visible in a metric or log
sources:
- title: Google SRE Book — handling overload
  url: https://sre.google/sre-book/handling-overload/
  kind: primary
- title: RFC 9110 — HTTP semantics
  url: https://www.rfc-editor.org/rfc/rfc9110.html
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
---

## Why this matters

Every service has a capacity, and the only question is what happens past it. Without
admission control, requests queue until memory or connections run out and latency
grows without bound — every user waits, and the ones who time out retry, making it
worse. Shedding load on purpose is how you keep the requests you can serve fast and
tell the rest the truth.

## The idea

Bound every queue in the path. A bounded queue with a fixed worker count gives you a
predictable maximum wait: `queue_size / service_rate`. Past that, the correct answer
is refusal, not a longer wait. Unbounded queues convert overload into a memory
incident and a latency cliff with no recovery.

Refuse with the right signal. `503` with `Retry-After` means "not now, try later";
`429` means "you, specifically, are over your budget". Both should be documented,
and both should be rare under normal load. A `500` for overload tells the client
something is broken and triggers the wrong retry behaviour in every library.

```python
if not semaphore.acquire(blocking=False):
    return JSONResponse(
        status_code=503,
        headers={"Retry-After": "1"},
        content={"error": {"code": "overloaded", "message": "try again shortly"}},
    )
try:
    return handle(request)
finally:
    semaphore.release()
```

Shedding by priority is the refinement: drop background and batch work before you
drop interactive requests. That requires knowing which is which at admission time —
a header, a route class, or a separate pool with its own limit.

## Build

1. Add a concurrency limit to the request path (a semaphore or a bounded worker
   pool) and a bounded queue in front of it. Write down both numbers and the
   resulting maximum wait.
2. Return the documented overload response with `Retry-After` when admission fails.
   Add the code to the API reference.
3. Add a counter for admitted, rejected, and completed requests, plus a gauge for
   queue depth. These are the metrics that prove shedding works.
4. Drive load from below capacity upward in steps and record latency, error rate,
   and queue depth at each step.
5. Identify the point where p95 starts rising and the point where rejections begin.
   Show that latency stays bounded past the second point.
6. Count shed work: rejected requests per step, visible in the metric or the log.
7. Compare with a run where the queue is unbounded, and record the latency curve and
   memory use. Restore the bound.
8. Document the capacity number, the overload behaviour, and the retry hint in the
   runbook.

## Stretch

Add priority shedding: reserve half the slots for a `interactive` class and let
batch traffic use the rest, rejecting batch first. Measure what the interactive p95
does when batch load triples, and decide whether the reserved capacity is worth the
idle slots.

## Traps

> [!WARNING]
> An unbounded queue does not prevent errors; it converts them into memory growth and
> unbounded latency, and recovery takes as long as the backlog. Bound the queue and
> reject.

> [!WARNING]
> Returning `500` for overload makes clients and load balancers retry immediately,
> which is the opposite of what you need. Use `503` or `429` with `Retry-After`.

> [!WARNING]
> Retries without jitter and without a cap multiply load exactly when the service is
> weakest. Bound client retries, and say so in the API docs.
