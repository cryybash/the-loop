---
day: 4
title: Audit evidence without theatre
minutes: 75
type: build
objective: Turn a control set into an audit request list with evidence, owners, periods, and acceptance tests.
done_when:
  - "`audit/request-list.md` has ten requests, each with a source system, period, owner, format, and acceptance test"
  - "one over-broad request is rejected and narrowed, with the data-minimisation reason written next to it"
  - "one control that cannot produce evidence records alternative evidence and the exact disclosure sentence you would send to an auditor"
sources:
  - title: NIST SP 800-53A — Assessing security and privacy controls
    url: https://csrc.nist.gov/pubs/sp/800/53/a/r5/final
    kind: primary
  - title: NIST SP 800-37 — Risk management framework
    url: https://csrc.nist.gov/pubs/sp/800/37/r2/final
    kind: primary
  - title: AICPA & CIMA — SOC 2 overview
    url: https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2
    kind: practice
---

## Why this matters

An audit is a sampling exercise, not a storytelling contest. The request list decides whether the evidence arrives in two days or two months, and whether you hand over more patient data than the auditor needs. At Fernbank, "send all the logs for the year" sounds cooperative and is a privacy incident waiting to happen.

A good request list is also a control. It forces you to name the assertion, the population, the period, and the test before anyone exports a file.

## The idea

Evidence has three qualities: **sufficient** (enough to support the conclusion), **appropriate** (relevant and reliable), and **timely** (it covers the period under review). A system-generated export beats a screenshot, a screenshot beats a verbal confirmation, and a verbal confirmation is not evidence at all.

Design each request backwards from the assertion. If the claim is "access is reviewed quarterly", the evidence is not the policy; it is four review records, each with a reviewer, a date, and the removals. Define the population and the sample. State what a passing artifact looks like, so the evidence provider is not guessing.

```text
REQ-03  Control: C-04 quarterly access review
Assert: Reviews ran in all four quarters and removals were actioned.
Evidence: review tickets, reviewer sign-off, removal tickets
Source: identity provider export plus ticketing system
Period: 2025-10-01 to 2026-09-30, one sample per quarter
Accept: four reviews, each signed and dated, with removal actions
```

Data minimisation belongs in the request. Ask for the fields you need, the period you need, and a sample rather than the whole population. Redact identifiers that do not affect the conclusion, and use a transfer method you can describe. If evidence does not exist, disclose the gap and offer alternative evidence; do not reconstruct a clean-looking record. Fabricated evidence is a much bigger finding than a missing control.

## Build

1. Create `audit/request-list.md` with ten requests drawn from your control matrix.
2. Use columns: request ID, control, assertion, evidence, source system, period, owner, format, acceptance test, sensitivity.
3. For each request, write the acceptance test as a sentence a stranger could apply without asking you.
4. Add a deliberately over-broad request — "all application logs, January to December" — mark it rejected, and replace it with scoped fields, a shorter period, and a sample.
5. Pick one control that cannot produce evidence. Record the alternative evidence you can offer and the exact sentence you would send an auditor.
6. Add a short "not requested" note naming at least two data sets you deliberately excluded, and why.

## Stretch

Design a five-item sample for one control: state the population, how you would select the sample, what would make you expand it, and what result would make you conclude the control failed.

## Traps

> [!WARNING]
> "Send everything" feels helpful and creates two problems: a larger breach surface and a pile of data where the auditor cannot find the sample. Scope the request and redact what does not change the conclusion.

> [!WARNING]
> A screenshot with no system name, date, or owner is unverifiable. Evidence has to identify where it came from and when, or it is just a picture of a claim.
