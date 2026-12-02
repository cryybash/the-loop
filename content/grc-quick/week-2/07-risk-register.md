---
day: 7
title: Build the risk register
minutes: 75
type: build
objective: Build a ten-risk register with consistent scoring, owners, treatments, residual scores, and a review queue.
done_when:
  - "`risk/register.csv` has ten rows, every score equals likelihood times impact, and every row has an owner and a review date"
  - "`risk/register-notes.md` records one duplicate merged and one control gap rejected and rewritten as a risk, each with a reason"
  - "`risk/register-summary.md` lists the top three that match the register, and one score change cites the evidence that moved it"
sources:
  - title: NIST IR 8286 — Integrating cybersecurity and enterprise risk management
    url: https://csrc.nist.gov/pubs/ir/8286/final
    kind: primary
  - title: NIST SP 800-30 — Guide for conducting risk assessments
    url: https://csrc.nist.gov/pubs/sp/800/30/r1/final
    kind: primary
  - title: ENISA — Risk management
    url: https://www.enisa.europa.eu/topics/risk-management
    kind: practice
---

## Why this matters

One risk statement is an argument; a register is a portfolio. Fernbank needs to compare a vendor outage, a phishing wave, a delayed hire in IT, and the legacy booking server. Without one scale and one owner per row, the loudest item wins and the quiet ones never get a date.

The register is also the memory of the programme. It shows what changed after an incident, an audit finding, or a new piece of evidence. A register that looks the same every quarter is not stable; it is dead.

## The idea

A register is a decision log, not a list of fears. Each row records the risk statement, the asset, likelihood, impact, score, existing controls, treatment, residual score, owner, review date, and status. The score uses the same anchors as every other row. Residual risk is what remains after the treatment, and it still needs an owner and a review date.

```text
id,risk,asset,L,I,score,owner,treatment,residual_score,review
R-01,Shared reception login,booking portal,4,4,16,clinic manager,mitigate,6,2027-03-31
R-02,EHR vendor outage,patient records,2,5,10,medical director,transfer,5,2027-06-30
R-03,Phishing at reception,staff mailboxes,4,3,12,operations lead,mitigate,4,2027-04-30
```

This excerpt drops the control and residual-factor columns for width; the build file keeps them.

Three disciplines keep it useful. First, do not let a control gap masquerade as a risk: "no MFA" is a cause, not an event. Second, merge duplicates rather than counting the same exposure twice; a register that inflates its count to look comprehensive is lying with arithmetic. Third, preserve outliers. Averaging or normalising scores to fit the appetite makes the list calm and the organisation fragile.

Risk appetite is the line the organisation will not cross without an explicit decision. If a residual score sits above it, the treatment is not finished, even if the row is complete.

## Build

1. Create `risk/register.csv` with a header and ten risks drawn from the course. Keep one row per risk, not one row per control.
2. Use columns: ID, risk statement, asset, likelihood, impact, score, existing controls, treatment, residual likelihood, residual impact, residual score, owner, review date, status.
3. Score every row on the day-one scale. Make the arithmetic visible: score equals L × I.
4. Write `risk/register-notes.md`. Merge two duplicate phishing entries into one, record the rationale, and reject one control gap ("no MFA") by rewriting it as an event and consequence.
5. Add one piece of evidence that moves a score — an incident, a test result, a vendor report. Record the old score, the new score, and the evidence that justifies the change.
6. Write `risk/register-summary.md` with the top three risks, one sentence of rationale each, and counts by rating. The top three must match the register.

## Stretch

Add an aggregation paragraph: which three medium risks share a dependency, and what the combined exposure would look like if that dependency failed. Then state whether the register should show it as a separate row and why.

## Traps

> [!WARNING]
> A register full of control gaps — "no MFA", "no backups", "no training" — cannot be ranked. Those are causes and treatments. Without an event and a consequence you are sorting solutions, not risks.

> [!WARNING]
> Adjusting scores so the list fits the appetite hides the outliers that need a decision. If a risk breaches the appetite, show it and escalate; do not average it away.
