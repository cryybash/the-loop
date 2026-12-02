---
day: 9
title: HTTP for service authors
minutes: 75
type: build
objective: Use methods, statuses, and headers deliberately instead of returning 200 for everything.
done_when:
- methods match the operation and are documented
- errors use the documented status and envelope
- one cache or idempotency header is explained
sources:
- title: RFC 9110 — HTTP Semantics
  url: https://www.rfc-editor.org/rfc/rfc9110.html
  kind: primary
- title: MDN — HTTP
  url: https://developer.mozilla.org/en-US/docs/Web/HTTP
  kind: practice
- title: FastAPI documentation
  url: https://fastapi.tiangolo.com/
  kind: primary
---

## Why this matters

An API is a promise about behaviour under partial failure. Clients cache `GET`,
retry `PUT`, and give up on `POST` — those decisions are driven entirely by the
method and status you chose. Returning `200` with `{"error": "..."}` in the body
tells every proxy, retry library, and browser in the path the opposite of the
truth. This session makes the promise explicit and checks it against what the
service actually does.

## The idea

Two properties do most of the work. **Safe** methods do not change state, so `GET`
can be retried and cached. **Idempotent** methods can be repeated with the same
effect, so a client that times out can retry `PUT` or `DELETE` without asking. `POST`
is neither, which is why creating twice on retry is the client's problem only if
you do not offer an idempotency key.

Statuses are a vocabulary, not decoration. `201` with a `Location` header after a
create; `204` after a successful delete with no body; `404` for a missing resource
the caller may know about; `409` for a conflict with current state; `422` for a
well-formed body that fails a rule. Pick one status per case and write it down —
the contract test asserts the same thing the docs claim.

```http
POST /records HTTP/1.1
Content-Type: application/json
Idempotency-Key: 3f0c9e7a-...

HTTP/1.1 201 Created
Location: /records/8f21
ETag: "v3"
```

`ETag` on a single resource pays for itself the first time two clients edit the same
record: a conditional `If-Match` turns a silent overwrite into a `412`.

## Build

1. List the endpoints for one resource: create, read one, list, replace, delete.
   Next to each, write the method, the success status, and the headers you will
   send.
2. Implement them so the status and headers match the list. No route returns `200`
   for a failure.
3. Add a single error envelope (`code`, `message`, `field` when relevant) and make
   every failure path use it.
4. Add `Location` on create and `ETag` on read-one. Make `PUT` accept `If-Match`
   and return `412` when it does not match.
5. Write a table-driven test: one row per method and failure case, asserting status
   and the presence of the documented header. Every row is a claim from step 1.
6. Record the table in `docs/api.md`, including the one cache or idempotency header
   you chose and what a client should do with it.
7. Curl one create, one failed create, and one delete; paste the status lines and
   headers next to the table.

## Stretch

Add `HEAD` and a conditional `GET` with `If-None-Match`, returning `304` without a
body. Then check with a real client (browser or `curl -I`) that the cache behaviour
is what you claimed, and note where intermediaries could still differ.

## Traps

> [!WARNING]
> A retried `POST` that creates a second row is the classic duplicate charge. If
> the operation is not naturally idempotent, support an idempotency key rather
> than documenting "do not retry".

> [!WARNING]
> Returning `403` for someone else's object confirms the object exists. For
> resources the caller has no access to, return the same `404` you return for one
> that does not exist.

> [!WARNING]
> A `204` with a body, or a `201` with no `Location`, breaks clients that trust the
> status. Let the status decide whether a body is allowed, and test both.
