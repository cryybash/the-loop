---
day: 20
title: Api
minutes: 90
type: build
objective: Review an API for object-level authorization, input handling, and rate limits.
build: >-
  Use a local API or a lab. Map endpoints, test object-level access with two accounts, and record one
  validation and one rate-limit finding with a fix.
done_when:
  - "the endpoint map includes actor, action, and object"
  - "the cross-account request is refused by the server"
  - "the fix is verified by repeating the request"
sources:
  - title: "OWASP API Security Top 10"
    url: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
    kind: primary
  - title: "OWASP ASVS"
    url: https://owasp.org/www-project-application-security-verification-standard/
    kind: primary
  - title: "PortSwigger Web Security Academy"
    url: https://portswigger.net/web-security
    kind: practice
---

## Why this matters

APIs fail differently from web pages. There is no form to hide a field in, no page that
only renders your data, and no browser enforcing anything. Every rule has to be written in
the server, and the one that gets skipped is almost always object-level authorization.

The result is the most common high-impact API bug: the request is authenticated, the
endpoint is correct, and the object belongs to somebody else.

## The idea

Authorization is a decision about a triple: **actor**, **action**, **object**. Route-level
checks answer "may this user call this endpoint". They do not answer "may this user act on
this object", and the gap between those two questions is where BOLA — broken object-level
authorization — lives.

For every endpoint, write the rule the server should enforce: `actor may action object if
actor.tenant == object.tenant` or `actor.id == object.owner_id`. Then test it with a second
account. One account can only show you that the endpoint works; two accounts show you
whether it works for the wrong person.

Two more checks belong in the same pass. **Input handling**: does the server accept fields
the client should not set, and does it validate types and ranges before using them? **Rate
limits**: are they applied per identity at the application layer, and do they return a
consistent status with a retry hint?

```bash
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $ALICE" \
  http://lab.local:8080/v1/invoices/1042
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $ALICE" \
  http://lab.local:8080/v1/invoices/1043        # bob's invoice
for i in $(seq 1 60); do curl -s -o /dev/null -w '%{http_code}\n' \
  -H "Authorization: Bearer $ALICE" http://lab.local:8080/v1/invoices; done | sort | uniq -c
```

The correct answer for the second request is a refusal, and the correct refusal is usually
`404`, not `403`: a `403` confirms the object exists, which is information the caller has
not earned.

## Build

Use a local API you wrote or a lab target. Create two accounts, `alice` and `bob`, and give
each a few objects.

1. Map the endpoints from the OpenAPI document or the proxy history. For each one record
   method, path, parameters, auth requirement, and the object it acts on.
2. Add the actor/action/object column: who is allowed, what they may do, and which object
   the path or body selects. This column is the review; everything else is preparation.
3. Create one object as Bob, note its ID, then request it as Alice. Record both raw
   responses. If Alice gets it, you have a finding; if not, record the refusal and the
   status code.
4. Try the IDs around Bob's — one lower, one higher, and a random UUID if the IDs are not
   sequential. Sequential IDs make the bug trivial to exploit; note that as a separate
   weakness even if authorization is correct.
5. Test input handling: send a field the UI never sends (`role`, `tenant_id`, `is_admin`),
   a wrong type, a negative number, and an oversized string. Record which are rejected and
   which are silently accepted.
6. Test the rate limit: send a burst to one endpoint as Alice, then the same burst as Bob.
   If the limit is per IP, both are limited together; if it is per identity, they are
   separate. Record the status codes and the `Retry-After` header, or its absence.
7. Write the endpoint map and the two findings in `api-review.md`: one authorization or
   validation finding, one rate-limit finding, each with request, response, and the rule
   the server should enforce.
8. Fix one finding in the lab API. For object-level access, add the ownership check and
   return `404` for objects the actor cannot see. For rate limiting, key on the
   authenticated identity and apply it in the application, not only at the edge.
9. Re-run the exact request that worked. It must now fail, and the failure must be
   recorded as the verification. Then run the same request as Bob and confirm it still
   succeeds — a fix that breaks the legitimate path is a different bug.

## Stretch

Add a second tenant and test the boundary from both sides: Alice cannot read Bob's object,
Bob cannot read Alice's, and both can read their own. Then test the same rule through a
list endpoint and a bulk endpoint — object-level checks often exist on `GET /x/{id}` and
are missing on `GET /x?ids=...`.

## Traps

> [!WARNING]
> Returning `403` for an object that exists tells the caller it exists. Use `404` for
> objects outside the actor's scope, and keep the error body identical to the real
> not-found response. Enumeration is easier when the server is helpful.

> [!WARNING]
> A rate limit at the CDN or reverse proxy is not an application rate limit. It keys on IP,
> which shared networks defeat, and it may not cover authenticated API traffic at all.
> Check the layer that sees the identity.

> [!WARNING]
> Trusting a tenant or owner ID from the request body is authorization by assertion. The
> server must derive the actor's scope from the token or session and ignore client-supplied
> ownership fields, even when they are present in the schema.
