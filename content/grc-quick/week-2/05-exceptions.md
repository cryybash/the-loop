---
day: 5
title: Exceptions with an expiry date
minutes: 75
type: build
objective: Write an exception record that a reviewer can approve, monitor, and close without a meeting.
done_when:
  - "`exceptions/EXC-2026-001.md` has scope, control and risk IDs, owner, approver, start date, expiry within 90 days, a compensating control with evidence, and testable closure criteria"
  - "`exceptions/EXC-2026-002-rejected.md` names each missing element and records no expiry because the request is not an exception"
  - "a review date falls before expiry and names the person who escalates when closure slips"
sources:
  - title: NIST SP 800-39 — Managing information security risk
    url: https://csrc.nist.gov/pubs/sp/800/39/final
    kind: primary
  - title: NIST IR 8286 — Integrating cybersecurity and enterprise risk management
    url: https://csrc.nist.gov/pubs/ir/8286/final
    kind: primary
  - title: CIS — Controls list
    url: https://www.cisecurity.org/controls/cis-controls-list
    kind: practice
---

## Why this matters

Every organisation runs with known deviations; the dangerous ones are undocumented. A receptionist shares a login because the legacy booking server has no named accounts. If that is written down and time-boxed, it is a managed risk. If it is folklore, it is invisible until someone leaves.

An exception record lets Fernbank say yes to a legacy system without pretending the risk is gone. It also gives the reviewer a date on which the answer must change.

## The idea

An exception is a temporary, scoped deviation from a requirement, approved by someone with authority, linked to a risk, and paired with a compensating control. It is not a policy change and not a silent acceptance. The difference is the expiry date and the closure criteria.

```text
EXC-2026-001 | Control C-03, named accounts and access review
Scope:     legacy booking server, one host, three shared reception accounts
Reason:    application cannot enforce SSO or individual named accounts
Risk:      R-06 | Compensating: network isolation plus daily log review
Owner:     operations lead | Approver: clinic director
Start:     2027-01-15 | Expires: 2027-03-31 | Review: 2027-03-15
Closure:   server retired or SSO proxy installed and tested
```

Three rules keep the record honest. First, expiry is short: ninety days or the next review cycle, whichever is sooner. Second, the compensating control has evidence and a test, just like any other control. Third, the person who owns the risk does not approve their own exception; approval sits one level up.

When the expiry arrives without closure, the exception does not renew itself. It escalates to the approver with three options: extend with a new date and a reason, accept the risk explicitly, or remove the service. An exception with no expiry is a policy change wearing a disguise.

## Build

1. Create `exceptions/EXC-2026-001.md` for the legacy booking server.
2. Fill in the control and risk IDs, scope, reason, owner, approver, start date, expiry within 90 days, review date, compensating control with evidence, and closure criteria.
3. Write the approval as a decision: approved, approved with conditions, or rejected — with the role, date, and conditions.
4. Write the compensating control test: what you would inspect, how often, and what result counts as failure.
5. Create `exceptions/EXC-2026-002-rejected.md` for a request that says "permanent exception, no owner, no compensating control". Write the rejection note naming each missing element; do not give it an expiry.
6. Put the review date two weeks before expiry and name the person who escalates if closure slips.

## Stretch

Add a second exception for the same control with a different scope, then write the one-paragraph rule you would use to decide when two exceptions should become one risk-acceptance decision.

## Traps

> [!WARNING]
> An exception with no expiry becomes a new policy by accident. Nobody revisits it, the compensating control decays, and the deviation outlives the system that justified it.

> [!WARNING]
> A compensating control that is never tested is a promise, not a control. If the daily log review has no owner and no record, the exception is approved on fiction.
