---
day: 16
title: Load balancing and health checks
minutes: 90
type: build
objective: Put two backends behind a local proxy and prove failover when one dies.
build: >-
  Run two HTTP backends with distinct responses, put a reverse proxy in front, kill one backend,
  and observe the health check and the remaining traffic.
done_when:
  - the proxy serves both backends before the failure
  - a killed backend is removed after the health-check window
  - the client sees errors only inside the documented failover window
sources:
  - title: Ubuntu Server documentation
    url: https://documentation.ubuntu.com/server/
    kind: primary
  - title: RFC 9110 — HTTP Semantics
    url: https://www.rfc-editor.org/rfc/rfc9110.html
    kind: primary
  - title: Beej's Guide to Network Programming
    url: https://beej.us/guide/bgnet/
    kind: practice
---

## Why this matters

Every load balancer is a bet that a backend is healthy, and every health check is a bet
with a delay attached. The delay is the interesting part: between the moment a backend
dies and the moment the proxy stops sending to it, real requests fail. Being able to
state that window — and to show the requests that fell inside it — is what separates a
rollout plan from wishful thinking.

## The idea

A reverse proxy terminates the client connection and opens a separate one to a backend,
so the client's TCP state says nothing about the backend's. L4 proxies forward packets or
connections; L7 proxies parse HTTP and can route by path or header. Selection is usually
round-robin, least-connections, or a hash; failover is the part that matters here.

Health checks come in two flavours. Active checks probe a dedicated endpoint on a
schedule. Passive checks watch real traffic and mark a backend down after N failures
within a timeout. Both have a detection window — interval times failures, or the
`fail_timeout` — and during that window the proxy is still allowed to choose the dead
backend. That is the error budget you must know before you claim failover works.

```nginx
upstream app {
    server 127.0.0.1:9001 max_fails=2 fail_timeout=5s;
    server 127.0.0.1:9002 max_fails=2 fail_timeout=5s;
}
server {
    listen 8080;
    location / { proxy_pass http://app; }
}
```

Nginx's open-source health checking is passive: `max_fails=2 fail_timeout=5s` means two
failures within five seconds marks the server unavailable for five seconds, and then it
is tried again. There is no probe when traffic is idle, so a dead backend can look alive
until someone requests it. Retries are governed by `proxy_next_upstream`, whose default
covers connection errors and timeouts — not a 500 response — and retrying a POST can
duplicate a side effect.

## Build

Work in `~/lab/net/day16`. Everything is local; no external hosts.

1. Start two backends that identify themselves:
   `python3 -m http.server 9001` in a directory containing `a.txt`, and the same on 9002
   with `b.txt`. Add a `/health` file to each so a health check has a stable target.
2. Write the nginx config above, with `proxy_set_header Connection ""` and an
   `access_log` that records `$upstream_addr` and `$upstream_status`. Start nginx and
   confirm the config with `nginx -t`.
3. Request `http://127.0.0.1:8080/` ten times and show both backends in the responses
   and in the access log. Record the distribution; round-robin should be even.
4. Kill backend 9002 with `kill`. Immediately issue ten requests, timestamping each, and
   count how many fail or land on the dead upstream. Note the exact time of the kill.
5. Keep polling every half second and record when traffic becomes clean again. Compare
   that interval with `max_fails × fail_timeout` and with what the error log says.
6. Restart 9002 and show it returns to rotation. Note whether it returns immediately or
   after the fail timeout expires.
7. Write `failover.md`: the detection window you measured, the requests that fell inside
   it, the configuration that produced it, and the smallest change that would shorten it.

## Stretch

Add a third backend that accepts connections but never responds, and see how a
connection timeout differs from a connection refusal in the access log. Then make the
health endpoint slow and show that a proxy with a short timeout marks a healthy backend
down — the failure mode where the health check becomes the outage.

## Traps

> [!WARNING]
> Passive checks need traffic to notice a failure. A backend that dies while the site is
> idle stays in rotation until the first unlucky request pays for the discovery. If the
> requirement is "no failed requests", you need active probes or connection draining.

> [!WARNING]
> Keepalive connections to an upstream can survive a backend restart and fail in ways the
> access log reports as 502 with an empty `$upstream_status`. Clear the pool or set a
> short keepalive timeout before you conclude the backend is bad.

> [!WARNING]
> `proxy_next_upstream` defaults to retrying on error and timeout only, and a retry can
> repeat a non-idempotent request. Check the method before you enable retries on POST, or
> you will create duplicate orders while fixing a latency problem.
