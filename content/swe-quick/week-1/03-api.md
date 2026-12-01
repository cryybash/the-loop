---
day: 3
title: Design the API
minutes: 90
type: build
objective: Write the contract for five endpoints before writing an endpoint.
cold_open: 1
done_when:
  - "`swe/api.md` defines resources, methods, status codes, and one error shape"
  - the create and update bodies are validated by a written rule, not by hope
  - pagination and one conflict case are specified with examples
sources:
  - title: RFC 9110 — HTTP Semantics
    url: https://www.rfc-editor.org/rfc/rfc9110.html
    kind: primary
  - title: OWASP ASVS — API and web service requirements
    url: https://owasp.org/www-project-application-security-verification-standard/
    kind: primary
  - title: OpenAPI Specification
    url: https://spec.openapis.org/oas/latest.html
    kind: practice
---

## Why this matters

An API is a promise to every client you will ever have, including your own front
end six months from now. Changing a field name after clients depend on it is a
breaking change; documenting it first makes the change a conversation. A written
contract also gives the tests something to assert against.

## The idea

Model resources as nouns, not verbs: `/bookmarks`, not `/getBookmarks`. Use methods
for actions. The URL identifies the resource; the method and body describe the
operation. Return the representation the client needs, not your database row.

Use a consistent error shape. A useful default:

```json
{"error": {"code": "invalid_url", "message": "url must be http or https", "field": "url"}}
```

Status codes carry meaning: `201` with `Location` on create, `204` on delete with no
body, `400` for a malformed request, `404` for a missing object, `409` for a
conflict, `422` for a well-formed request that fails validation. Pick one style and
apply it everywhere.

## Build

Design a bookmarks service. One user, local only, no cloud.

1. Write `swe/api.md` with these endpoints:
   - `GET /bookmarks` with pagination and an optional tag filter;
   - `POST /bookmarks` to create;
   - `GET /bookmarks/{id}`;
   - `PATCH /bookmarks/{id}` for title and tags;
   - `DELETE /bookmarks/{id}`.
2. For each, write the request, the success response, and the failure responses.
   Include one example of each error shape.
3. Define validation: URL scheme, title length, tag count, duplicate URL policy.
4. Define pagination: `limit`, `offset` or cursor, default and maximum. Say what
   happens when the client asks for too much.
5. Define one conflict: creating a bookmark whose URL already exists. Choose `409`
   or an idempotent return and defend the choice.
6. Write `swe/api-tests.sh` as a list of `curl` commands with expected status codes.
   It will run against the service in week 2. Use `set -euo pipefail`.

Do not design an endpoint you cannot test with a command. If the contract cannot be
checked, it is not a contract.

## Stretch

Write the same contract as an OpenAPI fragment for two endpoints. Validate it with a
local tool if one is installed. Note one thing the prose caught that the schema
would not.

## Traps

> [!WARNING]
> Verbs in URLs (`/createBookmark`) hide the method semantics and make caching and
> retries harder to reason about.

> [!WARNING]
> A `PATCH` that replaces the whole object is a `PUT`. Decide whether omitted
> fields mean "unchanged" or "clear", and write it down.

> [!WARNING]
> Returning your database schema couples clients to storage. Define the response
> shape and map to it deliberately.
