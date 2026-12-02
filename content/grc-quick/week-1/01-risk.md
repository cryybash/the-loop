---
day: 1
title: Risk is a decision
minutes: 75
type: build
objective: Write one risk statement that names an asset, an event, a cause, and a consequence, and score it on a written scale.
done_when:
  - "`risk/risk-statement.md` contains one scored risk with asset, event, cause, consequence, owner, treatment, and review date"
  - "a second entry records the rejected statement \"the cloud is insecure\" and names the missing asset, event, and consequence"
  - "likelihood and impact each cite one piece of evidence and use the anchors written at the top of the file"
sources:
  - title: NIST — Cybersecurity Framework 2.0
    url: https://www.nist.gov/cyberframework
    kind: primary
  - title: NIST SP 800-30 — Guide for conducting risk assessments
    url: https://csrc.nist.gov/pubs/sp/800/30/r1/final
    kind: primary
  - title: OWASP — Risk rating methodology
    url: https://owasp.org/www-community/OWASP_Risk_Rating_Methodology
    kind: practice
---

## Why this matters

Fernbank Community Clinic is fictional: three sites, 140 staff, an online booking portal, a SaaS records system, and a payroll provider. Its leadership does not lack concerns; it lacks a way to compare them. "The cloud worries me" cannot be budgeted, owned, or reviewed, while "a shared reception login lets a leaver read 4,000 appointment records" can.

A risk statement is the smallest unit of that comparison. It turns a feeling into a claim with an owner and a date. Everything later in this course — controls, audits, exceptions, the register — depends on getting this sentence right.

## The idea

A usable risk has four parts: a **cause**, an **event**, an **asset**, and a **consequence**. The cause explains why the event is plausible. The event is what happens. The asset is what loses value. The consequence is the loss in confidentiality, integrity, availability, or obligation.

```text
Cause:       one shared reception login is used by three people
Event:       a leaver signs in with the still-active shared credential
Asset:       booking portal (names, appointment times, contact details)
Consequence: confidentiality loss, notification duty, reputational harm
Likelihood:  4 — no MFA, no leaver checklist, credential unchanged for months
Impact:      4 — about 4,000 records, some health-related
Score:       16 (high) | owner: clinic manager | review: 2027-03-31
```

Score with `likelihood × impact` on a five-point scale, and write the anchors before you score anything. "3 = a motivated outsider with public tools" is reproducible; "medium" is not. The score is a sorting device, not a measurement. Its job is to make disagreement specific: if two people score differently, they can point at the anchor and the evidence.

An owner is a role with the authority and budget to change the outcome. "IT" is a department, not an owner. A treatment is one of mitigate, transfer, accept, or avoid — and each has a different evidence trail.

## Build

1. Create `risk/risk-statement.md` from a blank file.
2. Write the scale at the top: five anchors for likelihood, five for impact, and the bands you will use (for example 1–4 low, 5–9 medium, 10–16 high, 17–25 critical).
3. Write one risk about Fernbank's booking portal using the four-part grammar. Do not name a control as the risk; name the event.
4. Under likelihood and impact, write the evidence or the explicit assumption behind each number. If you are guessing, say so.
5. Add the treatment, the owner role, and a review date no more than 90 days out.
6. Add a second entry titled "Rejected: the cloud is insecure". Name the missing asset, event, and consequence, and leave it unscored.
7. Add a third row with the same event against a different asset — the marketing mailing list instead of the portal. Show why the impact changes while the likelihood does not.

## Stretch

Rewrite the scored risk for a board audience in two sentences, with no jargon and one explicit ask: a decision, a budget, or a date. Then note what you had to drop and whether the ask survived.

## Traps

> [!WARNING]
> A risk statement that is really a control gap — "we do not have MFA" — cannot be ranked. It is a cause and a proposed fix. Write the event and the consequence first, then choose the control.

> [!WARNING]
> Multiplying two guesses produces a precise-looking number with no information. If the evidence column is empty, the score is a preference. Write the assumption and mark it for review.
