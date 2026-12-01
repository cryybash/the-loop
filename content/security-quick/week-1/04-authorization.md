---
day: 4
title: Authorization
minutes: 75
type: build
objective: Map every object-level decision in a small API and prove one is enforced server-side.
cold_open: 1
done_when:
  - "`sec/authz-matrix.md` lists actor, action, object, and decision for each endpoint"
  - a request for another user's object is refused by the server, not hidden by the UI
  - the test fails when the check is removed and passes when it is restored
sources:
  - title: OWASP ASVS — access control
    url: https://owasp.org/www-project-application-security-verification-standard/
    kind: primary
  - title: OWASP — authorization cheat sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html
    kind: primary
  - title: PortSwigger — access control labs
    url: https://portswigger.net/web-security/access-control
    kind: practice
---

## Why this matters

Broken access control is the most common serious web flaw because it is boring.
The UI hides the admin button, so the endpoint is assumed safe. The object ID is
sequential, so the next record is one request away. Authorization must be a
server-side decision on every request, made against the authenticated principal
and the specific object, not a menu item.

## The idea

Authentication tells you who is calling. Authorization decides whether this
principal may perform this action on this object. Three models cover most systems:
role-based (a role grants permissions), attribute-based (policy over user, object,
and context), and relationship-based (ownership, team, tenant). Most real systems
mix them.

Deny by default. Check on the server for every endpoint, including the ones the UI
never links. Check the object, not just the route: `/api/notes/42` needs a check
that note 42 belongs to the caller. Log authorization failures without logging
secrets.

```text
request -> authenticate -> load object -> authorize(principal, action, object)
        -> 403 if denied -> handler
```

A `403` is a decision. A `404` can hide existence, but it must not replace the
check: the handler must never run.

## Build

Use a small app you own, or the course site's API in a local copy.

1. List the endpoints and the objects they touch. Write `sec/authz-matrix.md`:
   actor, action, object, expected decision, where the check lives.
2. Find one endpoint that relies on the UI or on a route-level role check without
   an object check. Write a test that requests another user's object as the first
   user.
3. Confirm the test is refused. Remove the check and confirm the test fails.
   Restore it.
4. Add a negative case: a valid user with the wrong role, and a valid role with
   the wrong object.
5. Add a log line for denials: principal, action, object ID, and decision. Do not
   log the object contents.
6. Note one place where a `404` is better than a `403` and one where it is not.

Only test apps in your own environment with accounts you created. Do not probe
another person's account or a production service.

## Stretch

Add a tenancy boundary and show that a user in tenant A cannot read tenant B even
with a guessed object ID. Then explain why a global admin role needs a separate
audit trail.

## Traps

> [!WARNING]
> Hiding a button is not access control. The endpoint is still reachable with a
> crafted request.

> [!WARNING]
> Checking the route role is not enough. An admin route can still return another
> tenant's object if the object query is unscoped.

> [!WARNING]
> Client-supplied roles, tenant IDs, or prices are claims, not facts. Resolve them
> from the authenticated session on the server.
