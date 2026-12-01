---
day: 1
title: The web attack surface
minutes: 75
type: build
objective: Map a lab application's entry points and rank the three most likely to break.
cold_open: 1
done_when:
  - Ten entry points are recorded from proxied traffic, not from memory
  - Each entry has an auth requirement and a state-changing flag
  - Three candidates have a hypothesis and a concrete next request
sources:
  - title: OWASP WSTG — how to map an application
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
  - title: OWASP ASVS — what the app is supposed to guarantee
    url: https://owasp.org/www-project-application-security-verification-standard/
    kind: primary
  - title: PortSwigger Web Security Academy — labs to map against
    url: https://portswigger.net/web-security
    kind: practice
---

## Why this matters

Every web bug you will ever find starts as an inventory item. The IDOR exists
because you noticed an object identifier in a request. The injection exists
because you noticed a parameter reaching a shell. The SSRF exists because you
noticed a URL parameter that fetches. Testers who skip the map spend the day
clicking randomly and call it "methodology".

There is also a commercial reason. AppSec work is judged on coverage and on
findings that matter, not on how clever a payload was. A clean map with three
ranked hypotheses is what a senior tester produces in the first hour of an
engagement, and it is what a developer can actually act on.

## The idea

The attack surface is every place where data crosses a trust boundary. Not just
URL parameters — headers, cookies, JSON bodies, path segments, file names, file
contents, GraphQL fields, websocket frames, and the values the app reads from
another service. If a human or another system can influence it, it is surface.

For each entry point, record enough to reason about it later:

- **Method and route** — `POST /api/v1/orders`, not "the order page".
- **Inputs** — names, types, and whether they are reflected, stored, or used in
  a query.
- **Auth** — anonymous, any user, specific role, admin.
- **State** — does it change data, send email, spend money, or delete anything?
- **Data touched** — PII, credentials, files, internal services.

Then threat-model the top of the list. Asset, actor, entry point, control, and
what happens when the control fails. STRIDE is a useful checklist here, not a
religion: spoofing, tampering, repudiation, information disclosure, denial of
service, elevation.

Prioritise ruthlessly. Authentication and session handling first, then object
authorisation, then anything that reaches a shell, a filesystem, or another
service. A reflected XSS on the marketing page is real; a missing ownership check
on `/api/invoices/{id}` is the finding that gets the engagement extended.

```yaml
target: https://lab.example
scope: academy lab account only
roles: [anonymous, user, admin]
entry_points:
  - {method: GET,  path: /product,        params: [id],        auth: anon,  state: false}
  - {method: POST, path: /login,          params: [user, pass], auth: anon, state: true}
  - {method: GET,  path: /api/orders/{id},params: [id],        auth: user,  state: false}
  - {method: POST, path: /api/orders,     params: [sku, qty],  auth: user,  state: true}
  - {method: POST, path: /admin/import,   params: [file],      auth: admin, state: true}
```

## Build

Use PortSwigger Academy, or run Juice Shop locally with Docker. Either way, the
scope is the lab and nothing else — write that sentence at the top of your notes
before you open the proxy.

1. Start Burp, set the browser to proxy through it, and confirm traffic appears
   in `Proxy > HTTP history`. If you cannot see requests, stop and fix that before
   mapping anything.
2. Browse the app like a curious user for ten minutes: every link, every form,
   every button, including the boring ones in the footer. Let the proxy record it.
   Do not test anything yet.
3. Read the JavaScript bundles. Search for `fetch(`, `axios`, `XMLHttpRequest`,
   `/api/`, `admin`, and route definitions. Hidden endpoints live in front-end
   code more often than in the sitemap.
4. Check `robots.txt`, `sitemap.xml`, and obvious paths (`/admin`, `/api`,
   `/graphql`, `/actuator`). A 401 or 403 is still an entry point — it tells you
   authentication exists and where.
5. Fill in the inventory: at least ten entries with method, route, inputs, auth
   level, and state-changing flag. Read them off the proxy history, not from
   memory.
6. If the app has registration, create a second account and note which entries
   change when you are logged in. The difference is the authenticated surface, and
   it is usually the interesting half.
7. Rank three candidates by impact and testability. For each, write the hypothesis
   in one sentence and the exact request you will send tomorrow. "Maybe IDOR" is
   not a hypothesis; "GET /api/orders/1002 with user B's session returns user A's
   order" is.

## Stretch

Map the app twice, once as each of two accounts, and diff the visible surface.
Build a table of every object identifier you can reach and whether the other
account can reach it. You have just built the test plan for the access-control
session, and you will find that the interesting bugs are all in the difference
between the two maps.

## Traps

> [!WARNING]
> Map only what you are authorised to map. A PortSwigger lab account covers the
> lab; it does not cover the academy's own site or any third party you find
> linked. Write the scope down before the first request, and stop at its edge.

> [!WARNING]
> Browsing is not mapping. If the entry points are not written down with method,
> inputs, and auth, you have a memory of an afternoon, not an artifact. The map
> is the deliverable; the bugs come later.

> [!WARNING]
> Do not fuzz or replay state-changing endpoints while mapping. A half-blind
> Intruder run against `/delete`, `/checkout`, or `/admin/import` will destroy
> your own lab data and teach you nothing about the bug. Read first, then test one
> hypothesis at a time.
