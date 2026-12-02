---
day: 11
title: Validation at the boundary
minutes: 90
type: build
objective: Reject bad input with one error shape and no partial writes.
done_when:
- invalid input never reaches the store
- the error names the field and a stable code
- a valid request with an unknown field follows the documented policy
sources:
- title: FastAPI documentation
  url: https://fastapi.tiangolo.com/
  kind: primary
- title: OWASP ASVS
  url: https://owasp.org/www-project-application-security-verification-standard/
  kind: primary
- title: OWASP API Security Top 10
  url: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
  kind: primary
---

## Why this matters

Every endpoint that accepts input is a boundary between code you trust and data you
do not. The cost of a missing check is not a bad error message; it is a partially
written row, a 500 that reveals a stack trace, or a value that passes validation
here and explodes in a worker ten minutes later. One error shape and one validation
point makes the whole surface reviewable — and reviewable is what stops the third
endpoint from inventing its own convention.

## The idea

Validate at the edge, once, before any side effect. In FastAPI that means a
Pydantic model per request body with the constraints expressed as types: `min_length`,
`ge`, `Literal`, `EmailStr`. The framework rejects with `422` before your handler
runs, which is exactly the property you want — "invalid input never reaches the
store" is a claim about control flow, not about intent.

Then translate. The framework's default validation error is verbose and shaped for
developers; map it to your envelope once, in a handler, so every rejection looks
the same:

```python
@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    first = exc.errors()[0]
    field = ".".join(str(p) for p in first["loc"][1:]) or "body"
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "invalid_input", "field": field,
                           "message": first["msg"]}},
    )
```

Report the first error, or all of them — but pick one and put the field path in a
stable place. The `code` is the part clients branch on; the `message` is for humans
and may change.

Unknown fields are a policy decision, not an accident. Ignoring them lets a client
send `is_admin: true` and believe it worked; rejecting them turns a typo into a
loud failure and catches version skew. Choose, document, and test it.

## Build

1. Write the request models for every write endpoint, with constraints in the type
   rather than in an `if` inside the handler. Include length bounds on strings and
   ranges on numbers.
2. Add the exception handler that maps validation failures into the documented
   envelope with a stable `code` and a field path.
3. Test each rejection: missing required field, wrong type, out-of-range value,
   over-long string, and a body that is not JSON.
4. For every rejection, assert the store's row count is unchanged. That is the
   no-partial-write claim.
5. Decide the unknown-field policy, configure the model for it, and add a test that
   proves the decision — a request with `{"unexpected": 1}` gets the documented
   result.
6. Add one cross-field rule (end after start, quantity times price equals total)
   where a per-field constraint cannot express it, and map its failure to the same
   envelope.
7. Record the envelope and the policy in `docs/api.md`.

## Stretch

Add a request-scoped validation step that depends on stored state (the referenced
tenant exists and is active) and make it fail with `422` rather than `404`. Then
argue the other way: which of those two statuses a client can actually act on, and
whether your choice helps it retry correctly.

## Traps

> [!WARNING]
> Validating in the handler after the first `INSERT` means a bad second field
> leaves a half-written record. Parse and validate the entire request before the
> first write, or wrap the write in a transaction that rolls back.

> [!WARNING]
> Returning the exception's `str()` or a traceback in the error body leaks table
> names, file paths, and internal types. Log the detail; return the code and a
> fixed message.

> [!WARNING]
> Coercing `"1"` to `1` or `"true"` to `True` silently hides a client bug and can
> widen what your store accepts. Accept the type you documented, reject the rest.
