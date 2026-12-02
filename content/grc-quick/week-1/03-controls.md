---
day: 3
title: Controls that actually control
minutes: 75
type: build
objective: Map three risks to preventive, detective, and corrective controls, each with an owner, evidence, and a test.
done_when:
  - "`controls/control-matrix.md` has at least eight rows covering three risk IDs, every row naming an owner, evidence, and test method, with at least one preventive, one detective, and one corrective control"
  - "the legacy server row names a compensating control and residual risk, and one rejected row names the unobtainable evidence and its replacement"
  - "one test method is rehearsed on a system you own, with the actual observation and date, kept separate from the fictional design"
sources:
  - title: NIST SP 800-53 — Security and privacy controls
    url: https://csrc.nist.gov/pubs/sp/800/53/r5/final
    kind: primary
  - title: NIST — Cybersecurity Framework 2.0
    url: https://www.nist.gov/cyberframework
    kind: primary
  - title: CIS — Controls list
    url: https://www.cisecurity.org/controls/cis-controls-list
    kind: practice
---

## Why this matters

A control is where a risk decision becomes a mechanism. Fernbank says "we train staff", but there are no completion records, no owner, and no way to tell whether anyone finished the module. That is a claim, not a control. The gap is not malice; it is the absence of an evidence design.

The control matrix is how you make the claim checkable before an auditor asks. It also stops the opposite failure: buying a tool and calling it a control, as if the licence did the work.

## The idea

Controls come in three useful types. **Preventive** controls stop an event — MFA, a unique account, an allow-list. **Detective** controls find one that happened — a quarterly access review, a log alert, a reconciliation. **Corrective** controls reduce the damage afterwards — restore from backup, revoke sessions, notify.

A control needs five attributes: a mechanism, an owner, a frequency, the evidence it produces, and a test. Evidence is the control's exhaust: a ticket, a log line, a signed review, a configuration export. "We reviewed access" is not evidence; the review record is.

```text
Risk:      R-01 shared reception login
Control:   C-03 named accounts plus C-04 quarterly access review
Type:      preventive (C-03) + detective (C-04)
Owner:     IT lead | Frequency: quarterly
Evidence:  account export, reviewer sign-off, removal tickets
Test:      sample ten leavers; check disabled within one business day
```

Test methods are inspect, observe, re-perform, and sample. A design review tells you the control exists on paper. Operating effectiveness tells you it ran, every time, in the period you care about. Those are different claims and need different evidence.

A compensating control is what you use when the preferred control is impossible — a legacy booking server that cannot do single sign-on. It reduces risk; it does not erase it. Record the residual risk and the retirement date.

## Build

1. Create `controls/control-matrix.md` with columns: risk ID, control ID, statement, type, frequency, owner, evidence, test method, last result.
2. Use three risk IDs from your statement file, or invent R-01 to R-03. Cover each with at least two controls.
3. Fill eight rows. Label at least one preventive, one detective, and one corrective control.
4. Add the legacy booking server: it cannot enforce SSO, so add a compensating control (network isolation plus daily log review), the residual risk, and a retirement date.
5. Add one rejected row: a control whose evidence you cannot obtain. Explain why, then replace it with something testable.
6. Rehearse one test method on a system you own — screen lock, MFA on a personal repository, or a restore of a file you can afford to lose. Record the exact observation, the date, and pass or fail. Label it "rehearsal", not Fernbank evidence.

## Stretch

Convert one preventive control into a detective monitor with an alert owner and a response time. Explain what you gain in coverage and what you lose in prevention.

## Traps

> [!WARNING]
> A tool is not a control. Buying a log platform creates the ability to detect; it does not create an owner who reads the alert, a response time, or a record of what happened.

> [!WARNING]
> A detective control with no response path is theatre. If the quarterly review finds a problem and nothing defines who fixes it, the control produces evidence of a known gap and no change.
