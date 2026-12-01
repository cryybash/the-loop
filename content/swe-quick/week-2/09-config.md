---
day: 9
title: Config and access
minutes: 75
type: build
objective: Move every environment value out of code and require a token for writes.
cold_open: 2
done_when:
  - no token, path, or port is hard-coded in the app
  - a write without the bearer token returns `401`, and the token is not logged
  - the service refuses to start in production mode without the required values
sources:
  - title: The Twelve-Factor App — config
    url: https://12factor.net/config
    kind: primary
  - title: OWASP — secrets management cheat sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html
    kind: primary
  - title: Pydantic — settings management
    url: https://docs.pydantic.dev/latest/concepts/pydantic_settings/
    kind: practice
---

## Why this matters

Configuration is where code meets the machine. A hard-coded token becomes a leak
the moment the repo is public; a hard-coded database path makes the test write to
production; a missing config value silently falls back to a default that is wrong
for the environment. Moving config to the boundary and failing closed is the
cheapest security work you can do.

## The idea

Read configuration once at startup, validate it, and expose a typed settings object.
Environment variables are the usual interface because they do not live in the repo.
Secrets are a subset of config with stricter handling: never in Git, never in logs,
never in an error response, rotated when exposed.

```python
import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    db_path: str
    token: str
    env: str

def load() -> Settings:
    env = os.getenv("APP_ENV", "dev")
    token = os.getenv("BOOKMARKS_TOKEN", "")
    if env == "prod" and not token:
        raise SystemExit("BOOKMARKS_TOKEN is required in prod")
    return Settings(os.getenv("BOOKMARKS_DB", "data/bookmarks.db"), token, env)
```

Authentication answers who is calling; authorization answers whether they may write.
For this service one bearer token is enough: compare it in constant time and return
`401` when it is missing or wrong. Use `403` only when the caller is authenticated
but not allowed.

## Build

1. Add `swe/app/config.py` with a frozen settings object and validation.
2. Read `APP_ENV`, `BOOKMARKS_DB`, `BOOKMARKS_TOKEN`, and `PORT` from the
   environment. Replace every hard-coded value in the app.
3. Protect `POST`, `PATCH`, and `DELETE` with a bearer token. Leave `GET` public on
   localhost.
4. Return `401` with the standard error shape and no hint about the expected token.
5. Write tests: missing token, wrong token, correct token, and a production-mode
   startup with no token.
6. Create `.env.example` with placeholder values and keep `.env` git-ignored. Run
   `git ls-files` and prove neither a real token nor a database is tracked.
7. Record the commands and the refusal in `swe/config.md`.

Use a generated test token and delete it when you are done. Do not paste a real
secret into a note, a log, or a commit.

## Stretch

Add a second, read-only token and distinguish it from the write token in the
authorization check. Explain why scoped tokens are easier to rotate than one shared
admin token.

## Traps

> [!WARNING]
> A default token in code is a public token. Fail closed when the environment
> requires a secret, even if that makes local setup one step longer.

> [!WARNING]
> Logging the whole request to debug auth leaks the token. Log the principal and
> the decision, never the credential.

> [!WARNING]
> `401` and `403` are not interchangeable. A client that retries on `401` may loop
> forever if the real problem is authorization.
