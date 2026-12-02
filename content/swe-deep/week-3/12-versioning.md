---
day: 12
title: Versioning and compatibility
minutes: 90
type: build
objective: Change a response without breaking an existing client.
done_when:
- the old client behaviour is preserved or explicitly broken
- the deprecation has a date and an owner
- the documentation and tests agree on the contract
sources:
- title: RFC 9110 — HTTP Semantics
  url: https://www.rfc-editor.org/rfc/rfc9110.html
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
- title: OWASP API Security Top 10
  url: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
  kind: primary
---

## Why this matters

Somebody else's deploy will break your client, and the only question is whether
they find out from you or from a support ticket. Compatibility is a property you
either design or discover. Adding a field is cheap; removing one, renaming one, or
changing what a value means is a migration that needs a plan, a date, and a person
who owns it.

## The idea

Classify the change before you make it. Additive changes — a new optional field, a
new endpoint, a new enum member clients ignore — are backward compatible. Changes
that alter meaning are not: same name, different units, a string that becomes an
object, a `null` that becomes required. The dangerous ones are invisible in a diff
because the JSON still parses.

Deprecation is a process, not a comment. Announce it with machine-readable headers,
keep the old path working for a stated window, measure whether anyone still calls
it, and only then remove it:

```http
Deprecation: @1767225600
Sunset: Wed, 01 Jan 2027 00:00:00 GMT
Link: </v2/records>; rel="successor-version"
```

`Deprecation` and `Sunset` are RFC 9745 / RFC 8594 fields, so clients and gateways
can act on them without reading your changelog. A date in a header is a promise;
a date in a wiki is a wish.

Versioning strategy is a separate decision. A `/v2` prefix is easy to explain and
expensive to maintain; a header or media type keeps URLs stable but hides the
version from logs and curl examples. For a small service, additive-only plus
deprecation windows often removes the need for a new version at all.

## Build

1. Take one endpoint and add a field. Confirm an existing client test — written
   against the old response — still passes unchanged.
2. Deprecate one existing field: keep returning it, add the `Deprecation` and
   `Sunset` headers to the response, and add a `schema_version` value or a
   documented compatibility rule that states what you promise.
3. Write a compatibility test that parses the old documented response shape and
   asserts every field it depends on is still present and still the same type.
4. Add one deliberately breaking change behind the version rule (a rename), and
   prove the old client path fails in exactly the documented way — not with a
   confusing `KeyError` deep in the client.
5. Write the migration note: what changed, what the client must do, the date, and
   the owner. One page, with a request and response example before and after.
6. Check that the reference docs and the tests agree: every field in the note
   appears in the test, and every removed field is absent from both.
7. Record the deprecation date in the runbook so it is not forgotten when the
   window closes.

## Stretch

Serve two versions from one codebase: a v1 response mapper and a v2 mapper over
the same domain object. Measure how much code the second mapper actually costs, and
write down the rule for when a new version is worth that cost versus an additive
field plus a deprecation window.

## Traps

> [!WARNING]
> Reusing a field name with new semantics is the worst kind of breaking change: old
> clients parse it without error and compute wrong results. Add a new field and
> deprecate the old one instead.

> [!WARNING]
> A deprecation with no owner and no removal date never ends; the field stays for
> years and every new client depends on it. Name a person and a date, and put both
> in the calendar.

> [!WARNING]
> Adding a required request field is a breaking change even though it is "just
> validation". Make new inputs optional with a server-side default, and reject
> ambiguity explicitly.
