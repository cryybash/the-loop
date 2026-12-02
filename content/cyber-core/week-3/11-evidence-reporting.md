---
day: 11
title: Evidence and reporting
minutes: 75
type: build
objective: Write a finding a client can act on without asking you a question.
build: >-
  Write one finding end to end: title, CVSS 3.1 vector, affected asset, reproduction steps, evidence,
  business impact, remediation with a verification step. Then write the executive summary paragraph
  above it.
done_when:
  - "the CVSS vector computes to the score you claim, and the string is in the document"
  - "a stranger can reproduce the issue from the steps without your notes"
  - "remediation includes how the client proves it is fixed"
sources:
  - title: "FIRST — CVSS 3.1 specification and calculator"
    url: https://www.first.org/cvss/
    kind: primary
  - title: "MITRE CWE — name the weakness, don't invent one"
    url: https://cwe.mitre.org/
    kind: primary
  - title: "SANS posters — report and scoring references"
    url: https://www.sans.org/posters/
    kind: practice
---

## Why this matters

A finding is the unit of delivery. Everything before it — the scan, the exploit, the
timeline — is preparation; everything after it is management. If the finding is vague,
the fix is vague, and the same issue comes back next quarter with a different ticket
number.

Clients do not ask "what did you find". They ask "what do I do on Monday". The document
you write today has to answer that without a call, because the person reading it may not
be the person who hired you.

## The idea

A finding is an argument with five claims, and every claim needs evidence: **what** the
weakness is, **where** it lives, **how** it is reached, **so what** it costs the business,
and **what to do**. If any claim is a guess, the finding is a guess.

CVSS 3.1 is the shared way to describe the first three in one string. Eight base metrics:
attack vector, attack complexity, privileges required, user interaction, scope, and
confidentiality/integrity/availability impact. The vector is auditable; the number is
derived from it.

```text
CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:N   → 8.1 High

AV network, AC low, PR low (any authenticated user), no user interaction,
scope unchanged: the vulnerable component and the impacted component are the same,
high confidentiality and integrity impact, no availability impact.
```

Read it back in English before you ship it. If you cannot explain each metric in one
sentence tied to the reproduction, you scored the vibe, not the bug. Scope is the metric
people inflate; `S:C` means the vulnerable component and the impacted component are
different security authorities — a container escape, not a database read.

Severity is not risk. CVSS says how bad this bug is in the abstract; risk adds whether
the asset matters, who can reach it, and what else is on that host. Put the score in the
finding, and put the risk argument in the impact paragraph.

## Build

Work from a real issue you found in the lab, not a hypothetical. One finding, done
properly, teaches more than five sketches.

1. Write the title as an outcome, not a category: "Any authenticated user can read any
   invoice by changing its ID", not "IDOR". The title is what appears in the tracker.
2. Name the affected asset precisely: hostname, path, version, and environment. "The API"
   is not an asset.
3. Walk the reproduction from a clean browser profile or a fresh shell. Number every
   step, include the exact request or command, and assume the reader has the same lab
   access and nothing else.
4. Have somebody else follow the steps without asking you anything. Every pause is a
   missing step; fix the document, not the reader.
5. Attach evidence: the raw request and response, the log lines with timestamps, the
   before/after state. Redact credentials and personal data, and say that you did.
6. Score it. Fill the eight metrics, generate the vector in the FIRST calculator, and
   paste both the vector and the score. Then write the one-line English reading of each
   metric.
7. Write the business impact in the client's terms: which data, which process, which
   obligation. "An attacker could read invoices" is technical; "billing data for every
   customer is exposed to any account holder, which is a notification event under the
   contract" is impact.
8. Write the remediation as a change, not a wish: the check to add, where it goes, and
   what it must return. Then add the verification step the client can run themselves —
   the request that must now fail, and the status code or body that proves it.
9. Write the executive summary paragraph last: three sentences on what was found, what it
   means, and what to do first. No jargon, no CVSS string, no tool names.

## Stretch

Write the same finding for two audiences — a engineering ticket and a one-paragraph
board note — and check that the facts agree while the vocabulary does not. Then find the
weakest sentence in the technical version and replace it with a measurement or an
observation.

## Traps

> [!WARNING]
> Inflating scope or impact to raise the score is the fastest way to lose the room. A
> reviewer who recomputes the vector and gets a lower number will distrust the rest of
> the report. Score what you demonstrated, and say what you did not test.

> [!WARNING]
> Reproduction steps that depend on your proxy history, your notes, or a session you left
> open are not reproduction steps. Start from a clean state every time, and include the
> setup, not just the payload.

> [!WARNING]
> "Apply the patch" is not a remediation. If the client cannot run one command or request
> that proves the issue is closed, the finding will be reopened — and you will be the one
> asked to verify it.
