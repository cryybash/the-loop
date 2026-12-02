---
day: 21
title: Structured logging
minutes: 75
type: build
objective: Emit one request log line that is useful and safe.
done_when:
- the line has stable fields and no secrets
- one request is traceable end to end
- log volume and retention are bounded
sources:
- title: OpenTelemetry documentation
  url: https://opentelemetry.io/docs/
  kind: primary
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: OWASP ASVS
  url: https://owasp.org/www-project-application-security-verification-standard/
  kind: primary
---

## Why this matters

A request that fails in production leaves exactly one trail: what the service wrote
down. If that trail is `print("error", e)` you learn nothing; if it is a dump of the
request body you learn too much and leak a token. The useful middle is one line per
request with stable fields, one id that ties related lines together, and a hard rule
about what never appears.

## The idea

Structured logging means the line is data, not a sentence. One JSON object per
event with a fixed set of keys: `ts`, `level`, `event`, `request_id`, `route`,
`status`, `duration_ms`. Stable keys are what let you count, filter, and alert
without regex; the message text is for humans and may change.

The route, not the path. `GET /records/8f21` and `GET /records/9a02` are the same
route with different ids. Logging the raw path gives you a new value per request,
which is useless for grouping and eventually expensive in whatever indexes it.

```python
log.info("request", extra={
    "request_id": rid,
    "method": request.method,
    "route": request.scope["route"].path,   # "/records/{id}"
    "status": response.status_code,
    "duration_ms": round(elapsed * 1000, 1),
})
```

Never the body, the `Authorization` header, the cookie, or the query string without
scrubbing. A token in a log line is a live credential in a system with weaker access
control than your database. Test that, rather than trusting the reviewer.

## Build

1. Configure one JSON formatter for the app logger, with the field set written in
   `docs/logging.md`. Every record must carry the same keys.
2. Add middleware that assigns a request id (accepting a well-formed inbound one,
   otherwise generating one), times the handler, and emits exactly one line on
   completion, including on exceptions.
3. Use the route template rather than the raw path, and confirm two different ids
   produce the same `route` value.
4. Put the request id in the response as a header so a user can quote it in a
   report, and include it in every error response body.
5. Add scrubbing for a known set of sensitive keys (`authorization`, `cookie`,
   `password`, `token`) applied to any structured field you log.
6. Write a test that sends a request with a bearer token and a distinctive body
   value, captures the log output, and asserts neither string appears anywhere.
7. Write an end-to-end trace by hand: one request that calls the store and enqueues
   a job, with the same `request_id` on all three lines. Paste them in order.
8. Set retention and volume bounds: a rotation policy or a daily cap, and a sampled
   debug level that is off by default.

## Stretch

Add a per-request sampling rule: log every error and slow request at full detail,
sample the fast successful ones at 10%. Measure the volume before and after on the
same traffic and state which questions you can no longer answer.

## Traps

> [!WARNING]
> Logging the full URL or the request body puts tokens and personal data in a file
> that is copied into tickets, shipped to a log service, and kept for months. Log
> the route and the status, and scrub the rest.

> [!WARNING]
> `logger.exception(e)` inside a handler can serialise local variables, headers, and
> the request object into the traceback. Log the exception type and message, plus
> the request id.

> [!WARNING]
> Debug logging inside a hot loop produces gigabytes in an hour and slows the
> request it is meant to explain. Gate it behind a level that is off in production
> and sample it when you turn it on.
