---
day: 15
title: Risk
minutes: 90
type: build
objective: Score five risks consistently and defend the treatment choice for each.
build: >-
  Build a risk register for a small system with likelihood, impact, owner, treatment, and review date.
  Include one accepted risk with a written reason.
done_when:
  - "the scale anchors are written before scoring"
  - "every risk has an owner and a date"
  - "the accepted risk explains why the cost of treatment is not justified"
sources:
  - title: "NIST — Cybersecurity Framework 2.0"
    url: https://www.nist.gov/cyberframework
    kind: primary
  - title: "NIST SP 800-30 — risk assessment"
    url: https://csrc.nist.gov/pubs/sp/800/30/r1/final
    kind: primary
  - title: "CWE Top 25"
    url: https://cwe.mitre.org/top25/
    kind: practice
---

## Why this matters

Two people can look at the same finding and produce two different scores, both confident,
neither reproducible. The register is what stops that: written anchors, a named owner, a
treatment, and a date to look again.

Risk work is where security stops being a list of bugs and becomes a set of decisions
somebody can fund. If you cannot say what you are accepting and why, you are not managing
risk — you are hoping.

## The idea

Risk is a combination of likelihood and impact, scored against anchors you wrote down
before you looked at the risks. Anchors are the whole trick: "likelihood 3" means
something only if 3 is defined as "plausible within twelve months given the current
controls", and that definition existed before the first score.

Every risk gets one of four treatments:

- **mitigate** — add or change a control, with a date to verify it worked.
- **transfer** — insurance or a contract, which moves the financial consequence, not the
  event.
- **avoid** — stop doing the thing. Often the cheapest and least considered.
- **accept** — do nothing, in writing, with an owner and a review date.

Score inherent risk (before the control) and residual risk (after), because the delta is
the argument for the control. A register where both numbers are identical is a list of
things you have not fixed.

```yaml
- id: R-03
  risk: A stolen laptop with a cached lab credential
  likelihood: 3          # 3 = plausible within 12 months
  impact: 4              # 4 = customer data readable, no integrity loss
  inherent: 12
  control: full-disk encryption plus short-lived tokens
  residual: 4
  treatment: mitigate
  owner: platform-lead
  review: 2027-03-01
```

The owner is a person, not a team. A team cannot be asked why it did not act.

## Build

Pick a small system you know: the lab API, a home router, a container service. Five risks
is enough.

1. Write the scale first. For likelihood, define 1–5 with a time horizon. For impact,
   define 1–5 against concrete consequences: data, money, downtime, obligation. Put the
   anchors at the top of `risk-register.md` before you list a single risk.
2. List five risks as scenarios, not categories. "Ransomware" is a category; "a lab
   workstation with write access to the backup share is encrypted" is a scenario you can
   assess.
3. Score inherent risk for each, using the anchors. If a score feels wrong, change the
   anchor definition and re-score everything — do not silently adjust one row.
4. Choose a treatment for each and write the control or the reason. For mitigate, name
   the control and the date you will verify it. For avoid, name what stops.
5. Pick one risk to accept. Write why the cost of treatment is not justified: the price
   of the control, the operational cost, the low likelihood after existing controls, or
   the fact that the exposure is bounded. This paragraph is the deliverable.
6. Score residual risk for the mitigated rows, referencing the control. If residual equals
   inherent, either the control does not work or you have not thought about it.
7. Assign an owner to every row and a review date. No owner, no register — the risk stays
   on your desk forever.
8. Add a decision log: date, decision, who made it, and what would reopen it. Risk
   registers rot because the reasoning disappears; the log is how you keep it.
9. Cross-check against a known list (CWE Top 25, the CSF categories) to find a risk you
   missed, then decide whether to add it or write down why it does not apply here.

## Stretch

Take one risk and model the treatment cost against the expected loss with two different
assumptions — a cheap control with a 50% effectiveness estimate and an expensive one with
90%. The answer is often "neither, avoid it". Write the paragraph that says so.

## Traps

> [!WARNING]
> Scoring after you know the answer is not scoring. If you decide the control first and
> pick the likelihood to justify it, the register documents a decision you already made
> and gives the next reviewer nothing to check.

> [!WARNING]
> CVSS is severity, not risk. An 8.1 on an isolated lab host with no data can matter less
> than a 5.0 on the identity provider. If the register's numbers are copied from scanner
> output, nobody will be able to defend the ordering.

> [!WARNING]
> "Accept" without an owner, a date, and a cost argument is an unmade decision. It will
> surface again in an audit as an unmanaged risk, and the person who signed it will not
> remember agreeing.
