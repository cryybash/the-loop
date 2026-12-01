---
day: 6
title: Web basics and bug families
minutes: 90
type: build
objective: Trace one request through a local app and name the control that stops each bug family.
cold_open: 2
done_when:
  - "`sec/web-review.md` maps XSS, CSRF, SQL injection, SSRF, and broken access control to a control"
  - one finding is reproduced in a local lab with a request and a response
  - the fix is verified by repeating the request and showing the change
sources:
  - title: OWASP Web Security Testing Guide
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
  - title: OWASP Top 10
    url: https://owasp.org/www-project-top-ten/
    kind: primary
  - title: PortSwigger Web Security Academy
    url: https://portswigger.net/web-security
    kind: practice
---

## Why this matters

Almost every security role touches a web app: red teams get in through one, blue
teams read its logs, AppSec reviews its code, and GRC writes policy about it. You
do not need to exploit every bug to be useful. You need to recognise the family,
name the missing control, and describe the fix in the language the developer uses.

## The idea

A web request crosses several trust boundaries: browser to server, server to
database, server to internal service, and server to the user's data. Each bug family
is a failure to encode, authorize, or constrain at one of those boundaries.

- **XSS**: untrusted data reaches HTML without context-aware encoding.
- **CSRF**: a state-changing request is accepted without proof of intent.
- **SQL injection**: data is concatenated into a query instead of bound as a value.
- **SSRF**: a user-controlled URL makes the server fetch something it should not.
- **Broken access control**: the server does not check the object or the action.

```http
POST /notes HTTP/1.1
Cookie: session=...
Content-Type: application/x-www-form-urlencoded

title=<script>alert(1)</script>
```

The same string is harmless in a JSON API and dangerous in an HTML template. The
context decides the encoding; there is no universal escape.

## Build

Use a local lab app you run yourself, or a PortSwigger Academy lab. Do not test a
site you do not own.

1. Draw the request path for one feature: browser, route, handler, query, template.
2. Write `sec/web-review.md` with the five families. For each: the boundary, the
   missing control, the fix, and one regression test.
3. Reproduce one finding in the lab. Record the exact request, the response, and
   the evidence that the input reached the dangerous sink.
4. Apply the fix: parameterised query, output encoding, CSRF token or SameSite
   cookie, URL allowlist, or object-level authorization.
5. Repeat the request and show the change. If you cannot fix the lab, document the
   patch a developer would apply.
6. Add one security header that helps the class you reproduced, and one that does
   not replace the fix. Explain the difference.

Keep the payloads benign: an alert, a reflected marker, or a read of your own test
record. Do not exfiltrate data, attack other users, or leave a working exploit
behind.

## Stretch

Add a Content Security Policy to the lab and show which inline payload stops
working. Then show a payload the CSP does not stop and explain why encoding is
still required.

## Traps

> [!WARNING]
> Sanitising input on the way in is not the same as encoding on the way out. The
> same value may need different treatment in HTML, an attribute, JavaScript, and
> SQL.

> [!WARNING]
> `SameSite=Lax` reduces CSRF risk but is not a complete defence for every flow.
> State-changing GETs and cross-site top-level posts still matter.

> [!WARNING]
> A WAF is a mitigation, not a fix. The vulnerable sink remains reachable if the
> rule is bypassed or disabled.
