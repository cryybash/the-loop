---
day: 16
title: AppSec review
minutes: 90
type: project
objective: Review the service for the bug families that matter and ship one fix.
done_when:
- the finding is reproducible with a request or test
- the fix addresses the sink, not just the input
- the regression test fails without the fix
sources:
- title: OWASP ASVS
  url: https://owasp.org/www-project-application-security-verification-standard/
  kind: primary
- title: PortSwigger Web Security Academy
  url: https://portswigger.net/web-security
  kind: practice
- title: OWASP API Security Top 10
  url: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
  kind: primary
---

## Why this matters

Most application vulnerabilities are not exotic. They are the same few bug
families — injection, broken object authorization, mass assignment, unsafe
deserialisation, SSRF — appearing wherever a new endpoint forgot the lesson. A
review that walks those families against your own routes finds real issues in an
afternoon. The hard part is not spotting them; it is resisting the urge to "harden
the input" instead of fixing the place the data is used.

## The idea

Review from sink to source. Pick one dangerous operation — a SQL string, a shell
call, a file path, an outbound URL, an attribute setter — and ask what can reach
it, rather than starting at the route and hoping you notice. The fix belongs at the
sink: a parameterised query, an allowlisted path root, an allowlisted URL scheme
and host, an explicit field list.

Mass assignment is the one people miss because there is no obvious sink:

```python
# vulnerable: the client chooses which columns change
db.execute(f"UPDATE records SET {', '.join(body)} WHERE id = ?", (rid,))

# fixed: the server chooses
allowed = {"title", "body", "status"}
fields = {k: v for k, v in payload.items() if k in allowed}
```

Sink-level fixes survive new payloads. Input blocklists do not: the attacker tries
the encoding you did not think of, and the sink is unchanged.

## Build

1. Build the review checklist from OWASP Top 10 and the ASVS chapter that matches
   your stack: authentication, access control, validation, injection, logging.
2. Walk every route. For each one, record: who may call it, what object it touches,
   what input reaches a sink, and what is logged.
3. Pick one finding you can actually reproduce — a cross-tenant read, a mass
   assignment of `tenant_id`, an SSRF via a callback URL, a path traversal in an
   export name.
4. Write the reproduction as a request in a test or a `curl` command. It must fail
   today for the reason you claim, not because of a typo.
5. Fix the sink. If the finding was mass assignment, whitelist fields at the update
   layer; if injection, parameterise; if SSRF, allowlist.
6. Write the regression test that fails without the fix and passes with it. Run it
   both ways and record the two results.
7. Add the finding to `docs/security-review.md` with severity, reproduction, fix,
   and whether the same pattern exists elsewhere in the codebase.

## Stretch

Search for the same sink pattern across the whole codebase and fix every instance,
then add a lint rule or test that fails when a raw f-string reaches that sink
again. One finding plus a guard is worth more than ten findings on a list.

## Traps

> [!WARNING]
> Escaping quotes in user input is not a fix for SQL injection. Any encoding you
> invent can be bypassed by a different input; parameterised queries remove the
> grammar problem entirely.

> [!WARNING]
> Blocklisting `../` misses absolute paths, URL-encoded separators, and symlinks.
> Resolve the path and check it is under an allowed root.

> [!WARNING]
> A regression test that passes before the fix proves nothing. Run it against the
> vulnerable commit and paste the failing output before you claim coverage.
