---
day: 15
title: Secrets and configuration
minutes: 75
type: build
objective: Keep secrets out of code, logs, and client bundles.
done_when:
- no secret is tracked or printed
- production mode refuses to start without required values
- rotation is documented and tested with a fake value
sources:
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
- title: OWASP ASVS
  url: https://owasp.org/www-project-application-security-verification-standard/
  kind: primary
- title: PortSwigger Web Security Academy
  url: https://portswigger.net/web-security
  kind: practice
---

## Why this matters

A secret in a git history is permanent, and a secret in a log line is one support
bundle away from a stranger. Neither requires an attacker to break cryptography;
both are ordinary mistakes made on a Friday. The goal here is structural: make the
service unable to start without its secrets, unable to print them, and unable to
fall back to a default that silently works in production.

## The idea

Configuration comes from the environment; secrets come from the environment or a
secret store; code contains neither. The important half is what happens when a
value is missing. A dev default (`SECRET_KEY or "insecure"`) turns a deployment
mistake into a live service with a published key, so the startup path must fail
closed in production and only relax under an explicit `APP_ENV=dev`.

```python
class Settings(BaseModel):
    database_url: str
    session_secret: SecretStr
    app_env: Literal["dev", "prod"] = "prod"

def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as exc:
        raise SystemExit(f"invalid configuration: {exc.error_count()} problem(s)")
```

`SecretStr` is not encryption; it is a repr guard. It keeps the value out of
`print(settings)`, traceback locals, and most structured loggers. Anything that
formats the object as a string still gets `**********`, which is what you want.

Scanning is the other half. `gitleaks` or `trufflehog` over the working tree and
the history catches committed keys; a test that walks the log records catches the
runtime leak. Neither proves absence, but both catch the mistake you are about to
make.

## Build

1. List every value the service reads: database URL, session secret, external API
   key, salt, admin bootstrap token. Classify each as config or secret.
2. Move all of them to environment variables read once at startup into a settings
   object. Delete every literal from the source.
3. Make startup fail with a clear message when a required value is missing in
   production. Add a test that runs the loader with a missing value and asserts the
   process exits non-zero.
4. Log the settings object once at startup with secrets masked, and assert in a
   test that the secret's value never appears in any emitted log record.
5. Run `gitleaks detect` (or `trufflehog filesystem .`) over the repo and its
   history. Record the findings and remove or rotate anything real.
6. Add a pre-commit hook or CI step running the same scan, so the mistake is
   caught before merge.
7. Write the rotation procedure: where the value lives, how to roll it, which
   sessions or connections it invalidates, and the order of steps. Rehearse it with
   a fake value.
8. Commit a `.env.example` with placeholder names only, and confirm `.env` is
   ignored.

## Stretch

Rotate the session secret without logging everyone out: support two accepted
values during the overlap, sign new sessions with the new one, and drop the old one
after the maximum session lifetime. Measure the window in which both work and
write it down.

## Traps

> [!WARNING]
> `SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret")` ships the default to
> production the first time the variable is mistyped. Fail closed, and make the dev
> value require an explicit environment flag.

> [!WARNING]
> Logging an exception with `logger.exception(exc)` can include request headers and
> form data in the traceback locals. Attach the request id, not the request.

> [!WARNING]
> A secret passed as a container build argument or an `ENV` line is stored in the
> image layer and visible to anyone who pulls it. Inject it at run time.
