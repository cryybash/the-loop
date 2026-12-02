---
day: 6
title: Web fundamentals
minutes: 90
type: build
objective: Intercept, replay, and modify a request until the app's surface is a list, not a mystery.
build: >-
  Proxy a lab application through Burp, map every endpoint and parameter you can reach, then replay one
  request with a modified value and document the server-side difference. Produce `surface.md` with the
  raw pairs.
done_when:
  - "`surface.md` lists endpoints, auth requirements, and input types with the request that proved each"
  - "one replay shows a server-side difference, with both raw responses attached"
  - "the proxy history contains nothing outside the lab host — no telemetry, no real sites"
sources:
  - title: "OWASP Web Security Testing Guide — the methodology"
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
  - title: "OWASP Cheat Sheet Series — the fix for each bug"
    url: https://cheatsheetseries.owasp.org/
    kind: primary
  - title: "PortSwigger Web Security Academy — free labs"
    url: https://portswigger.net/web-security
    kind: practice
---

## Why this matters

The browser shows you a page. The server sees a request: method, path, headers, cookies,
body. Everything security-relevant happens in that second object, and almost every web
finding starts with somebody noticing a request that should not have worked.

Learning to see the request is the difference between "the app has a search box" and
"`GET /search?q=` reflects into the response with no encoding, and the session cookie is
`HttpOnly=false`". The first is a tour. The second is a finding.

## The idea

An application's surface is the set of tuples that reach server-side code:
`(method, path, parameter, auth requirement)`. The browser renders one path through that
set; the proxy records all of them, including the XHR calls the page makes after it
loads, the headers your browser adds, and the hidden fields it submits for you.

Replay is the instrument. Send the exact recorded bytes, change one thing, and compare
the response. The comparison is the evidence, and the classes of difference are small:
status code, body length or content, response headers, and timing. Name which one moved
and what server-side decision it implies.

```http
POST /api/orders/1042 HTTP/1.1
Host: lab.local
Cookie: session=alice-token
Content-Type: application/json

{"quantity": 1}
```

Change the path to `1043` with the same cookie. If the body comes back, the server
checked that you were logged in and skipped checking that the order was yours. That is
object-level authorization missing, and it is the most common API bug there is.

A difference is not yet a finding. The finding is the boundary that was crossed: whose
data, which action, what the correct behaviour should have been, and what an attacker
gets. Write that sentence before you write the impact paragraph.

## Build

Use a deliberately vulnerable lab app — OWASP Juice Shop, DVWA, or the PortSwigger labs.
Do not point the proxy at a site you do not own, and do not let the browser browse
normally while the proxy is on.

1. Set Burp as the browser's proxy and install its CA certificate in the browser
   profile you use for the lab. Use a dedicated browser profile: your normal profile
   has sessions and extensions that will generate traffic you did not intend.
2. Set the proxy scope to the lab host and port only. Then open the target and click
   through every feature you can reach without an account, then again with the account
   you were given.
3. Use the site map and the proxy history to list endpoints. For each one record the
   method, the path, the parameters (query, body, JSON keys, cookies), and the auth
   requirement — unauthenticated, any user, or a specific role.
4. For each parameter record the type you believe the server expects and the request
   that proves the endpoint reads it. A parameter that never changes the response is
   either unused or validated somewhere you cannot see; say which you think it is.
5. Pick one request that carries an object identifier or a role-like value. Replay it
   unchanged first and save the raw request and response as `pairs/01-baseline.txt`.
6. Change exactly one value — the object ID, a role field, a boolean, an array length.
   Save the raw pair as `pairs/02-modified.txt`. Keep the bytes verbatim; a reconstructed
   request in prose is not evidence.
7. Write the difference in one table row: what changed, which response field moved, and
   the server-side decision it implies. If nothing moved, that is also a result — try a
   different parameter or record the validation.
8. Write `surface.md` with the endpoint table, the input table, and the two raw pairs
   attached as fenced blocks. Add a one-paragraph "boundary" note naming what an
   attacker would gain if the difference is real.
9. Close with the scope check: scroll the proxy history, confirm every entry is the lab
   host, and delete anything that is not. Note in `surface.md` that you did this.

## Stretch

Take the same endpoint and test it with a second account you create in the lab. Two
accounts turn "the response changed" into "user A can read user B's object", which is a
finding rather than an observation. Then write the server-side check that would have
prevented it, in one sentence and one line of pseudocode.

## Traps

> [!WARNING]
> An unscoped proxy records everything the browser does: update checks, telemetry,
> certificate revocation lookups, the tabs you forgot were open. That history is both a
> privacy problem and a scope violation. Set the scope before you start browsing, and
> clear the history at the end.

> [!WARNING]
> Hidden form fields, disabled inputs, and JavaScript validation are client-side
> suggestions. The server either validates the value or it does not, and only a replay
> that bypasses the browser tells you which. Never report "the field is not editable" as
> a control.

> [!WARNING]
> A changed status code is not automatically a vulnerability. A 403 turning into a 200
> with an empty body may just be a different error path, and a 200 with the same content
> may be a cached response. Compare bodies and headers, and state the boundary crossed.
