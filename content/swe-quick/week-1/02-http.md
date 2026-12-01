---
day: 2
title: HTTP as a contract
minutes: 75
type: build
objective: Send a raw request and read the response well enough to debug it without a framework.
cold_open: 1
done_when:
  - "`swe/http.md` contains a raw request, the status line, and the headers that matter"
  - a missing path and an unsupported method produce different, explained statuses
  - the method table marks which methods are safe and which are idempotent
sources:
  - title: RFC 9110 — HTTP Semantics
    url: https://www.rfc-editor.org/rfc/rfc9110.html
    kind: primary
  - title: MDN — HTTP overview
    url: https://developer.mozilla.org/en-US/docs/Web/HTTP
    kind: primary
  - title: httpbin — request and response practice
    url: https://httpbin.org/
    kind: practice
---

## Why this matters

Every framework hides HTTP until something goes wrong: a proxy strips a header, a
client retries a non-idempotent request, a server returns `200` with an error body,
or a load balancer turns a `POST` into a `GET`. Reading the raw request and response
is how you tell a framework bug from a protocol bug.

## The idea

A request is a method, a target, a version, headers, and an optional body. A
response is a status line, headers, and a body. The method describes intent; the
status describes the outcome. Headers carry metadata: content type, length,
caching, authentication, and request correlation.

```http
GET /bookmarks?limit=2 HTTP/1.1
Host: 127.0.0.1:8000
Accept: application/json

HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 87
```

Safe methods (`GET`, `HEAD`, `OPTIONS`) should not change state. Idempotent methods
(`GET`, `HEAD`, `PUT`, `DELETE`) produce the same effect if repeated. `POST` is
neither, which is why a retry needs a key or a check. Status classes: `2xx`
success, `3xx` redirect, `4xx` request problem, `5xx` server problem.

## Build

1. Start a local server: `python3 -m http.server 8080 --bind 127.0.0.1`.
2. Use `curl -i` to fetch `/` and record the status line, `Content-Type`, and
   `Content-Length`.
3. Send a raw request with `printf 'GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n' |
   nc 127.0.0.1 8080` and compare it with curl's request.
4. Request a missing path and record the `404`.
5. Send `POST /` to the static server and record the `501`. Explain why it is not a
   `404` and why it is not a server bug in this case.
6. Write `swe/http.md` with the transcripts and a method table: safe, idempotent,
   has a body in the request, has a body in the response.
7. Add one header you would use for correlation and one you would use for caching.
   Explain who reads each.

Do not send malformed requests to a server you do not own. `nc` is for localhost.

## Stretch

Use `curl -v` against a local server and identify every stage: DNS or address,
connect, request, headers, body. Then use `--http1.1` and `--http2` if available and
note what changed on the wire.

## Traps

> [!WARNING]
> Returning `200` with `{"error": ...}` hides failures from clients, proxies, and
> metrics. Use the status code that matches the outcome.

> [!WARNING]
> `GET` with side effects breaks caches, prefetchers, and retries. State changes
> belong in `POST`, `PUT`, `PATCH`, or `DELETE`.

> [!WARNING]
> A `Content-Length` that disagrees with the body can hang a client or truncate a
> response. Let the framework compute it unless you have a reason.
