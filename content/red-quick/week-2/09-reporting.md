---
day: 9
title: Findings and reporting
minutes: 75
type: build
objective: Turn lab evidence into a redacted report with scored findings, reproducible steps, and owned fixes.
done_when:
  - "`red/09-report/findings.md` has three findings, each with evidence, impact, a CVSS vector and score, and a remediation owner"
  - one finding is rescored with an environmental metric and the before-and-after is justified in one paragraph
  - a redaction check finds no lab hostnames, usernames, or tokens in the shared copy, and one candidate is rejected as informational with a reason
sources:
  - title: FIRST — CVSS v3.1 specification document
    url: https://www.first.org/cvss/v3-1/specification-document
    kind: primary
  - title: OWASP — Web Security Testing Guide, reporting
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
  - title: TryHackMe — report writing and capstone rooms
    url: https://tryhackme.com/
    kind: practice
---

## Why this matters

The report is the deliverable. A clever chain that nobody can reproduce, or a
critical finding with no business impact, changes nothing. The reader is usually a
busy engineer or manager who needs to know what is affected, how to see it, what it
means, and who fixes it. Everything else is supporting material.

## The idea

A finding has a fixed anatomy: title, severity, affected asset, preconditions,
reproduction, evidence, impact, remediation, and references. Reproduction must work
from a clean state and name every input. Evidence is the smallest artifact that
proves the claim: a request and response, a command and output, a log line with a
timestamp. Screenshots help, but only when the text is also present.

CVSS is a severity language, not a risk score. The base metrics describe the
vulnerability's intrinsic properties: attack vector, complexity, privileges, user
interaction, scope, and confidentiality, integrity, and availability impact. They
do not know whether the asset holds public marketing copy or the payroll database.
Temporal metrics account for exploit maturity and remediation level; environmental
metrics account for the organisation's modified impact. Use them to have a
conversation, not to end one.

```text
CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N  =  7.5
```

That vector describes a remote, low-complexity, unauthenticated information
disclosure with high confidentiality impact. Change one assumption and the score
moves. Write the assumption next to the vector, or the number is theatre.

## Build

1. Collect the evidence from your lab sessions into `red/09-report/evidence/`.
   Rename files by finding id and record a SHA-256 for each.
2. Write `findings.md` with a summary table first: id, title, asset, severity,
   status, owner, plus one rejected candidate and why. Then one section per finding.
3. Write the top finding from a clean state: preconditions, exact request or
   command, observed result, expected result, and the impact in one paragraph.
4. Score it with the FIRST calculator. Record the vector and justify each metric in
   a single line. Do not paste a score without the vector.
5. Rescore one finding with an environmental metric, for example because a
   compensating control reduces confidentiality impact or the data is regulated.
   Show before and after and explain the change.
6. Redact the shared copy: replace hosts with `host-a`, users with `user-1`, and
   tokens with `<redacted>`. Run `grep -R` for the real values and for your lab
   domain; the result must be empty.
7. Write a 150-word executive summary: the three risks that matter, the decision
   each needs, and the one gap that is not being fixed.
8. Ask someone who did not write it to reproduce one finding from the report alone.
   Fix whatever they cannot follow.

## Stretch

Convert one finding into a detection test: the log line or query that would show
the behaviour, the expected result, and one benign event that looks similar.

## Traps

> [!WARNING]
> A CVSS score is not a business risk rating. A 7.5 on an isolated lab host and a
> 7.5 on the identity provider are not the same decision.

> [!WARNING]
> Screenshots leak. Session cookies, tokens, email addresses, and internal hostnames
> end up in image pixels and PDF metadata; redact the source, not just the caption.
