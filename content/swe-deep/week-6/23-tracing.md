---
day: 23
title: Tracing and correlation
minutes: 90
type: build
objective: Follow one request across the API, the store, and a worker.
done_when:
- the trace crosses at least two components
- the slowest span is named with a duration
- sampling and retention are documented
sources:
- title: OpenTelemetry documentation
  url: https://opentelemetry.io/docs/
  kind: primary
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: Julia Evans — debugging and systems
  url: https://jvns.ca/
  kind: practice
---

## Why this matters

A request that crosses the API, a database, and a worker is three log lines with no
obvious relationship. When it is slow, the question is which hop — and logs cannot
answer it because they have no shared clock and no parent-child structure. A trace
answers it directly: one id, a tree of spans, and a duration on each. This session
is about making that tree survive the moment work leaves the request.

## The idea

A trace is a tree of spans. Each span has a trace id (shared by the whole request),
a span id, a parent span id, a start time, and a duration. The API root span is the
parent of the database span; when the API enqueues a job, the worker's span must
carry the same trace id and point at the span that published the message.

That propagation is the whole trick, and it is where implementations break: the
worker starts a fresh trace because the message payload did not carry the context.
The W3C `traceparent` header is the standard carrier for HTTP; for a queue, put the
same string in the message envelope.

```python
# producer
carrier = {}
inject(carrier)                     # {"traceparent": "00-<trace>-<span>-01"}
queue.publish({"payload": body, "trace": carrier})

# consumer
ctx = extract(msg["trace"])
with tracer.start_as_current_span("process_job", context=ctx) as span:
    span.set_attribute("job.kind", msg["payload"]["kind"])
    apply(msg["payload"])
```

Attributes are what make a span useful: status code, row count, job kind, retry
attempt. High-cardinality values (ids, emails) belong in baggage only if you accept
the cost; usually they belong in the log line the span id points at.

## Build

1. Choose a tracer (OpenTelemetry SDK with a local exporter is enough) and
   initialise it in one place at startup.
2. Instrument the API: one server span per request, with route, method, and status
   as attributes.
3. Wrap the database call in a client span. Record the statement name (not the
   interpolated SQL with values) and the row count.
4. Publish a job with the trace context in the envelope. In the worker, extract it
   and start the job span as a child, not as a new root.
5. Export spans to a local file or a local collector, and print one whole trace as a
   tree.
6. Identify the slowest span by duration and name it, with the number.
7. Add one attribute that would have helped in a past bug — attempt count, tenant
   id hashed, cache hit — and confirm it appears in the trace.
8. Document sampling and retention: what fraction is kept, whether errors are always
   kept, and how long traces live.

## Stretch

Correlate the trace with the log line: emit the trace id and span id as log fields
and write a query that, given a slow span, returns the exact log line for that
request. Then do it in reverse from a user-reported request id.

## Traps

> [!WARNING]
> Starting a new trace in the worker produces two unrelated traces and a broken
> tree. The context must travel in the message; check the trace id on both sides.

> [!WARNING]
> Head-based sampling at 1% that drops errors makes the one trace you need the one
> you do not have. Keep all errors or sample at the tail.

> [!WARNING]
> A span per function turns a trace into a profile and inflates storage without
> answering "which component". Span the boundaries: request, query, call, job.
