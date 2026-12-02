---
day: 8
title: A repeatable review method
minutes: 75
type: build
objective: Review the lab app with a fixed method and produce ranked findings with sources, sinks, and missing controls.
done_when:
  - "`lab/08-review.md` has a threat model with three assets, three actors, and every trust boundary drawn"
  - "five findings each name the entry point, the dangerous sink, and the missing control, ranked by impact times reachability"
  - "one candidate is rejected in writing because the input is not attacker-controlled or the sink is safe, citing the code line"
sources:
  - title: OWASP Code Review Guide
    url: https://owasp.org/www-project-code-review-guide/
    kind: primary
  - title: OWASP ASVS — verification requirements
    url: https://owasp.org/www-project-application-security-verification-standard/
    kind: primary
  - title: OWASP Web Security Testing Guide
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: practice
---

## Why this matters

Ad-hoc review produces whatever the reviewer noticed. A method produces coverage you
can defend: routes read, inputs traced, controls checked, and what you excluded —
which matters when you have ninety minutes and a large codebase.

## The idea

Review is a search procedure over data flow, not a mood. Fix the order:

1. Scope: which commit, which routes, which actors.
2. Inventory: every entry point with method, auth requirement, parameters, and
   whether it changes state.
3. Boundaries: browser/server, server/database, server/filesystem, user/user.
4. Trace: for each input, list the transformations and the sink it reaches.
5. Controls: for each sink, name the encoder, binder, or check that should be
   there and whether it is.
6. Rank: impact times reachability. A critical bug on a dead route is not urgent.

```text
GET  /search?q=     q -> f-string SQL -> notes table        no binding
POST /notes         title, body -> HTML template            no escaping
GET  /notes/<id>    id -> SELECT ... WHERE id = ?           no owner scope
GET  /admin/users    session only -> role check?             none
GET  /export?name=  name -> shell string -> cp              no argv, no allowlist
```

The inventory makes the review repeatable: a route that is not in it was not covered,
so say so. Use ASVS as a checklist of questions, not a score.

A finding needs three things: the entry point where the attacker controls data, the
sink where it becomes dangerous, and the missing control. Reproduction is the proof;
without it you have a hypothesis, which is a fine lead and not a finding.

## Build

1. Copy the app to `lab/08-target/` and reintroduce three week-1 bugs from your
   notes: the f-string query, the unescaped render, the unscoped read. Keep it pristine.
2. Build the route inventory from the router and handlers, not from the UI.
3. Draw the boundaries and write three assets (notes, credentials, session
   tokens), three actors (anonymous, user, admin), and what crosses each boundary.
4. Trace each input to its sink. Mark every place a value is concatenated,
   formatted, or passed to a shell or query.
5. Walk the ASVS-lite checklist: auth, session, access control, validation,
   encoding, headers, errors, logging. Mark pass, fail, or unknown with `file:line`.
6. Write five findings with severity, reachability, and a one-line reproduction
   each. Rank them.
7. Write one rejected candidate: a pattern that looked dangerous but is safe here,
   with the reason and the line that proves it.
8. Hand the review to someone else. They must reproduce one finding from the text
   alone; fix anything they cannot follow.

## Stretch

Write five grep rules for the sink patterns and run them over the repo. Compare the
hits with your manual trace, then name one false negative the grep cannot catch.

## Traps

> [!WARNING]
> A scanner alert is a lead, not a finding. Until a request shows attacker input
> reaching the sink, it is a pattern match; reporting it as confirmed costs you
> credibility on the findings that are real.

> [!WARNING]
> Reviewing only the change you just made misses everything already deployed.
> Vulnerabilities do not care when they were introduced; scope by route and data
> flow, then use the change to understand intent.
