---
day: 10
title: Review and remediate the lab app
minutes: 120
type: project
objective: Deliver a review with three reproduced findings, one patched sink, and a regression test that proves the patch.
done_when:
  - "`lab/10-report.md` scopes the app, names its assets and boundaries, and ranks three findings with request/response evidence"
  - "one finding is patched, `pytest -q` passes, and the new test fails on the unpatched copy and passes on the patched one"
  - "the report names the residual risk and one finding left unfixed with a reason, an owner, and a review date"
sources:
  - title: OWASP ASVS — verification requirements
    url: https://owasp.org/www-project-application-security-verification-standard/
    kind: primary
  - title: OWASP Web Security Testing Guide
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
  - title: OWASP Juice Shop — optional local target
    url: https://owasp.org/www-project-juice-shop/
    kind: practice
---

## Why this matters

This is the job: someone hands you a small app and asks whether it is safe to ship.
The useful answer is not a scanner dump or a list of fears but a short document
saying what you looked at, proved, changed, and what still needs a decision.

## The idea

The report is the product. A finding without a reproduction is a rumour; a patch
without a test is a hope; a risk without an owner is nobody's problem.

Structure it so a stranger can act:

```text
Scope        version, routes, actors, what was excluded
Model        assets, boundaries, the three threats that matter
Findings     title, severity, source -> sink, reproduction, impact, fix
Patch        diff summary, why this boundary, what else it touches
Evidence     red test output, green test output, manual replay
Residual     what remains, who accepts it, when it is reviewed
```

Severity is impact times likelihood, adjusted for reachability. Say who can reach a
confirmed SQL injection, do not inflate a finding to look busy, and do not downgrade
one because the fix is inconvenient.

Fix one finding completely rather than three halfway. A patch that moves the
boundary, a test that encodes the attack, and a benign-input test are worth more
than a page of recommendations.

## Build

1. Copy `lab/08-target/` to `lab/10-app/` and work only in that copy.
2. Write the scope and threat model first, reusing session 8's method. Three
   assets, three actors, every boundary. If a route is out of scope, say why.
3. Reproduce three findings from at least two families (injection, access control,
   XSS/CSRF, session, headers). Save the exact request, the response, and the code
   path for each. Benign payloads only.
4. Pick one and fix it at the shared boundary, not at the reported URL. Keep the
   diff small enough to review.
5. Write the regression test before the patch, run it red, patch, run it green.
   Add the benign lookalike test. Save both runs as evidence.
6. Replay all three reproductions. The patched one must no longer work; the other
   two should still work, proving you did not change unrelated behaviour.
7. Write the report. Include the one finding you are not fixing, with a reason, an
   owner, and a date. "Accepted" without those three is not accepted.
8. Give the report to someone who did not write it. They must reproduce the patched
   finding from the text alone on a clean copy. Fix every gap they hit.
9. Remove credentials, tokens, and personal data from the report and the lab. Use
   roles, ranges, and synthetic records.

## Stretch

Run the same method against OWASP Juice Shop in a local container and add one
finding your app does not have, such as a client-side trust decision or an
information leak in an error page. Keep it local and do not attack other users.

## Traps

> [!WARNING]
> Screenshots are not reproduction. Without a copy-pasteable request, the exact
> response, and the code path, the next person cannot confirm the bug or the fix,
> and the finding will be argued about instead of repaired.

> [!WARNING]
> Blocking the one payload you used is a symptom fix. If the sink still
> concatenates, escapes in the wrong context, or trusts a client-supplied id, the
> next encoding of the same attack works and your test gives false comfort.
