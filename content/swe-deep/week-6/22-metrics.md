---
day: 22
title: Metrics and dashboards
minutes: 90
type: build
objective: Instrument the four signals that explain a service.
done_when:
- the metrics have units and bounded labels
- one dashboard query answers a real question
- a card label does not explode cardinality
sources:
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: OpenTelemetry documentation
  url: https://opentelemetry.io/docs/
  kind: primary
- title: Julia Evans — debugging and systems
  url: https://jvns.ca/
  kind: practice
---

## Why this matters

Logs tell you what happened to one request; metrics tell you what is happening to
all of them. Without them, "the service is slow" is an argument, and capacity
planning is a guess. With four signals — traffic, errors, latency, saturation — you
can answer "is it worse than an hour ago" in one query, and you can see the wall
coming before a user does.

## The idea

Instrument the request path with counters and a histogram, and the resource with a
gauge. A counter only goes up (`requests_total`), a histogram buckets observations
(`request_duration_seconds`), a gauge goes up and down (`queue_depth`). Rates and
percentiles are computed at query time from those primitives, not stored as
pre-averaged numbers.

The cardinality rule is the one that bites. Every label value multiplies the number
of time series. `route="/records/{id}"` is bounded; `route="/records/8f21"` is not.
The same applies to user id, tenant id, raw error message, and anything a client
controls. If you need per-tenant detail, it belongs in logs or a sampled trace, not
in a metric label.

```python
REQUESTS = Counter("http_requests_total", "requests", ["route", "method", "status"])
LATENCY = Histogram(
    "http_request_duration_seconds", "latency", ["route"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5),
)
```

Bucket boundaries are a design decision: they should straddle your SLO. If the
target is 200 ms at p95, you need buckets at 0.1, 0.25, and 0.5, or your percentile
is an interpolation of two very wide buckets.

## Build

1. Add the four signals: request count by route and status, error count (as the
   status-class subset, not a separate counter you can forget to increment), a
   latency histogram, and one saturation gauge (queue depth, in-flight requests, or
   connection pool usage).
2. Fix every label to a bounded set: route templates, method, status class. Grep
   for any label fed by a path, id, or free text.
3. Expose the metrics on a local endpoint and scrape them with a local Prometheus,
   or a small script that prints the values.
4. Write three queries: request rate by route, error ratio, and p95 latency. Run
   them against a few minutes of traffic.
5. Build one dashboard panel or a single plotted query that answers a real question
   — "did latency change after the deploy" — with the time range and unit labelled.
6. Explain one trend in `docs/metrics.md`: what moved, when, and the most likely
   cause you can check next.
7. Break something deliberately (slow the store, return 500 on one route) and show
   the metric that moves first.
8. Restart the service and confirm your queries still work — that is `rate()`
   handling the counter reset, not a bug.

## Stretch

Add a per-tenant request counter in a separate, sampled stream rather than as a
label on the main metric, and compare the cardinality and storage cost of the two
approaches with your own numbers.

## Traps

> [!WARNING]
> A label with a user id, tenant id, or raw path creates a new time series per
> value until the metrics backend falls over. Keep labels to a fixed vocabulary.

> [!WARNING]
> Averaging per-second averages, or reporting a mean latency, hides the tail where
> users live. Use a histogram and read p95 or p99.

> [!WARNING]
> Timing only the handler excludes queueing and middleware, so the number looks
> better than the user's experience. Measure at the edge, from arrival to response.
