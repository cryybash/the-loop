---
day: 10
title: Threat model and control map
minutes: 120
type: project
objective: Turn a threat model into a control map with owners, evidence, and accepted gaps.
cold_open: 2
done_when:
  - "`sec/control-map.md` maps every in-scope threat to a control, an owner, and a test"
  - each control names the evidence that proves it is working today, not a plan to add it
  - the accepted gaps are listed with a reason and a review date
sources:
  - title: NIST — Cybersecurity Framework 2.0
    url: https://www.nist.gov/cyberframework
    kind: primary
  - title: OWASP ASVS
    url: https://owasp.org/www-project-application-security-verification-standard/
    kind: primary
  - title: MITRE ATT&CK — mitigations
    url: https://attack.mitre.org/mitigations/enterprise/
    kind: practice
---

## Why this matters

A threat model without a control map is a list of worries. A control map without
evidence is a compliance story. The capstone joins them: for every threat you
decided to address, name the control, the owner, the test, and the artifact that
proves it is alive. Then say what you chose not to address. That is the document a
team can actually operate from.

## The idea

A control is a capability with an owner and a test. "We have logging" is not a
control; "auth failures are logged to the central store, retained 30 days, and a
weekly query checks for gaps" is. Map each control to a framework function if that
helps communication (identify, protect, detect, respond, recover), but do not let
the framework become the goal.

```text
threat -> control -> owner -> test -> evidence -> residual risk
```

Evidence is a command, a query, a screenshot with a date, or a report. It must be
reproducible by someone else. A plan to add a control is a roadmap item, not
evidence.

## Build

This is the course capstone. Use the same small system from session 1.

1. Start from `sec/threat-model.md` and `sec/risk-register.md`.
2. Write `sec/control-map.md` as a table: threat, control, type (prevent/detect/
   respond), owner, test, evidence, residual risk.
3. For each control, run or name the test today. If the control does not exist,
   mark it as a gap with an owner and a date. Do not mark it as done.
4. Map the controls to one framework at a high level, if useful, and note where the
   mapping is approximate.
5. List accepted gaps with a reason and a review date.
6. Write a one-page executive summary: the three risks that matter, the controls
   that address them, and the one gap that needs a decision.
7. Ask someone who did not write it to pick a row and reproduce the evidence. Fix
   the rows that fail that test.

Keep the document free of real personal data, credentials, and internal addresses
you are not allowed to share. Use roles and ranges.

## Stretch

Add a detection control for one threat and prove it fires on synthetic evidence,
reusing the detection from session 7. Then explain why prevention and detection
for the same threat are not redundant.

## Traps

> [!WARNING]
> A control mapped to a framework but not to a test is decoration. The test is what
> makes it a control.

> [!WARNING]
> Residual risk is not zero because a control exists. Name what remains and who
> accepts it.

> [!WARNING]
> A gap with no owner and no date is a wish. Either schedule it or accept it in
> writing.
