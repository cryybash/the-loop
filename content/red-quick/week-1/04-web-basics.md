---
day: 4
title: The web attack surface
minutes: 75
type: build
objective: Test three web weaknesses in a legal lab and record reproducible evidence, impact, and a fix for each.
done_when:
  - "`red/04-web/findings.md` has three rows, each with the exact request, response, OWASP category, impact, and remediation"
  - one finding reproduces twice from a clean session and one scanner alert is rejected as a false positive with evidence
  - every request in the evidence went to a PortSwigger Academy lab or a local lab host named in the dossier
sources:
  - title: OWASP Top 10 — 2021
    url: https://owasp.org/Top10/
    kind: primary
  - title: OWASP — Web Security Testing Guide
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
  - title: PortSwigger — Web Security Academy
    url: https://portswigger.net/web-security
    kind: practice
---

## Why this matters

The web is the most common way into a network, and the web is mostly a request and
a response. A tester who can read those two messages can explain a bug; a tester
who only runs a scanner can only repeat a label. The report needs the request, the
response, the preconditions, and the impact, because that is what a developer needs
to reproduce and fix it.

## The idea

Every web request carries a method, a path, headers, cookies, and usually a body.
The attack surface is every part of that message the server trusts: an object id, a
role flag, a redirect target, a search term, a file path, a session cookie. Broken
access control (OWASP A01) is the server returning data or actions the user should
not have. Injection (A03) is data becoming code or a query. Authentication failures
(A07) are weaknesses in login, session, or recovery.

Evidence has a shape: preconditions, request, response, and the difference from the
expected behaviour. "The scanner said high" is not evidence. A screenshot of a page
is not evidence unless the request and response are visible too. Redact session
cookies and tokens in the copy you keep; keep the original only in the lab.

```http
GET /account?id=1002 HTTP/1.1
Host: lab.example
Cookie: session=<redacted>

HTTP/1.1 200 OK
Content-Type: application/json

{"id":1002,"email":"other@example.test","role":"user"}
```

The expected response for this session would be `403`, not another user's record.
That gap is the finding; the two ids are the reproduction.

## Build

1. Pick a PortSwigger Academy lab or a local vulnerable app (Juice Shop, DVWA) and
   record its host in `engagement.md`. Do not test any site you do not own.
2. Proxy the browser through Burp Community or the browser devtools. Walk the app
   and list five endpoints with the role each one requires.
3. Find one access-control issue. Use two lab accounts and capture both requests:
   the allowed one and the one that should be denied.
4. Find one injection or authentication issue. Use harmless lab payloads and keep
   the response that proves the effect.
5. Write `findings.md` with columns: id, title, endpoint, preconditions, request,
   response, OWASP category, impact, remediation, confidence.
6. Reproduce your best finding twice from a clean profile; if it only works once, it is not a finding yet.
7. Check one scanner alert, then reject it with evidence: show the request that
   proves the input is encoded, or the authorisation check that blocks it.
8. Add a detection note for one finding: the log line or query that would show the
   behaviour, and why normal traffic could look the same.

## Stretch

Add a second role and test vertical access control: a normal user calling an admin
endpoint. Explain why hiding the button is not an authorisation control.

## Traps

> [!WARNING]
> Testing a live site because it "looks like a lab" is unauthorised access. Lab
> platforms publish exact target hosts; use those and nothing else.

> [!WARNING]
> A scanner alert with no manual reproduction is a guess. Report it as a lead, not
> as a confirmed finding, or you will spend credibility on false positives.
