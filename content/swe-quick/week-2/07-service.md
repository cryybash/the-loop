---
day: 7
title: Build the service
minutes: 90
type: build
objective: Implement the API contract with validation and prove it with the test script.
cold_open: 2
done_when:
  - "`/bookmarks` returns the documented shape and `POST` returns `201` with a `Location` header"
  - an invalid body returns `422` and a missing object returns `404`
  - "`swe/api-tests.sh` runs against the local server and every expected status matches"
sources:
  - title: FastAPI documentation
    url: https://fastapi.tiangolo.com/
    kind: primary
  - title: Pydantic documentation
    url: https://docs.pydantic.dev/
    kind: primary
  - title: HTTPX documentation — testing
    url: https://www.python-httpx.org/
    kind: practice
---

## Why this matters

A framework is a set of defaults, and defaults are where bugs hide. FastAPI gives
you validation and docs for free, but only if the models match the contract and the
status codes are explicit. Building the endpoint against a written spec, then testing
it with a shell script, exposes the gap between what you meant and what the server
does.

## The idea

A route is a function with a declared input and output. Pydantic models validate
the input at the boundary and serialise the output. A dependency can provide shared
state. `HTTPException` sets a status and a detail; a response model keeps accidental
fields out.

```python
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, HttpUrl

app = FastAPI()

class BookmarkIn(BaseModel):
    url: HttpUrl
    title: str
    tags: list[str] = []

@app.post("/bookmarks", status_code=201)
def create(body: BookmarkIn, response: Response):
    item = store.create(body)
    response.headers["Location"] = f"/bookmarks/{item['id']}"
    return item
```

Keep the handler thin. Validation belongs in the model, storage in a store, and
policy in one place. Do not return the ORM row or the full request body; define the
response.

## Build

1. Create `swe/app/main.py` with `GET /bookmarks`, `POST /bookmarks`, and
   `GET /bookmarks/{id}`. Use an in-memory list for now; persistence is the next
   session.
2. Match `swe/api.md`: status codes, error shape, pagination, and the `Location`
   header on create.
3. Run `uvicorn app.main:app --reload --port 8000` from `swe/`.
4. Exercise it with `curl -i`: create a valid bookmark, create an invalid one, fetch
   a missing ID, and list.
5. Run `swe/api-tests.sh`. Fix every mismatch between the script and the server.
6. Open `/docs` in a browser on localhost and compare the generated schema with
   `swe/api.md`. Note one difference and decide which one is right.

Bind to `127.0.0.1` for this course. Do not expose the development server to a
network; it is not hardened and `--reload` is for a local machine.

## Stretch

Add a `PATCH` endpoint with an explicit rule for omitted fields. Then add a test
that sends `{}` and one that sends `{"title": null}`; the behaviour should be
documented, not accidental.

## Traps

> [!WARNING]
> A `422` from Pydantic is not your error shape. If the contract promises one
> error envelope, add a handler that maps validation errors into it.

> [!WARNING]
> `--reload` restarts on file changes and can drop in-memory state. Do not use it
> to test persistence.

> [!WARNING]
> Automatic docs expose the schema. On localhost that is useful; on a public host
> it is information disclosure. Keep this service local or put docs behind auth.
