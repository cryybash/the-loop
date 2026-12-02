---
day: 5
title: Authorisation and object-level access
minutes: 75
type: build
objective: Break object-level and role checks in the lab app, then enforce both on the server for every route.
done_when:
  - "user B reads user A's note by changing the id before the fix, and gets 404 after it, while A still gets 200"
  - "a non-admin session gets 403 on `GET /admin/users`, an admin session gets 200, and no session gets 401"
  - "`lab/05-access-matrix.md` records actor, route, expected status, and actual status, and every cell matches the code"
sources:
  - title: OWASP — Authorization Cheat Sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html
    kind: primary
  - title: OWASP Web Security Testing Guide
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
  - title: PortSwigger Web Security Academy — access control labs
    url: https://portswigger.net/web-security/access-control
    kind: practice
---

## Why this matters

Authentication answers "who is this". Authorisation answers "may this actor do
this to this object". The gap between the two is where the most common and most
expensive web bugs live: the page hides the button, the route still accepts the
request. Every reviewer needs to test the route, not the interface.

## The idea

Authorisation is a server-side decision made per request, per object, per action.
Three inputs matter: the actor from the session, the object from the request, and
the action from the method and path. If any of them is taken from the client
without checking, the client is choosing its own privileges.

```python
# the query itself enforces ownership, so no later branch can forget
row = db.execute(
    "SELECT id, title, body FROM notes WHERE id = ? AND owner_id = ?",
    (note_id, session_user_id),
).fetchone()
if row is None:
    return 404
```

Scoping in the query is stronger than fetching and then comparing, because there
is no early return to miss. For roles, check the role stored server-side against
the session user, not a role field submitted in the form or kept in the cookie.
Deny by default: a new route should be unreachable until someone adds the check.

Use 404 for another user's object when you do not want to confirm that the id
exists; use 403 when existence is not sensitive. Pick one and stay consistent, and
test both the allowed and the denied case.

## Build

1. Seed `alice`, `bob`, and `admin`, with one note each for alice and bob.
2. Add `GET /notes/<id>` selecting by id alone, and `GET /admin/users` checking
   only that some session exists.
3. Log in as bob, request alice's note id, and record the 200 with her title. Do
   the same for `/admin/users`.
4. Write `lab/05-access-matrix.md`: rows for anonymous, alice, bob, admin; columns
   for list, read own, read other's, delete own, delete other's, admin. Fill in
   the *expected* status before you run anything.
5. Fix the read path by adding `AND owner_id = ?` and returning 404 when no row
   comes back. Fix the admin path with a `require_role("admin")` helper that runs
   before the handler.
6. Re-run every cell and fill in the actual status. Any mismatch is a bug in the
   code or in your expectation; resolve it in writing.
7. Try method and parameter tampering: `POST /notes/<id>/delete` as bob on alice's
   id, and `?role=admin` on a normal route. Both must fail.

## Stretch

Add sharing: an owner can grant one other user read access to a note. Model it as
an `acl(note_id, user_id)` row and change the read query to allow owner or ACL.
Then show why the check can no longer live in a template conditional.

## Traps

> [!WARNING]
> Hiding the edit or delete link is presentation, not authorisation. The route is
> still reachable with `curl`, and the attacker does not use your HTML.

> [!WARNING]
> A role or user id read from a cookie, a header, or a hidden form field is
> client-supplied. Keep the role in the server-side session record, or look it up
> from the database on every request.
