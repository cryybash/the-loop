---
day: 2
title: CIA and risk
minutes: 75
type: build
objective: Score five risks with a stated method and defend the ranking in one page.
cold_open: 1
done_when:
  - "`sec/risk-register.md` has five risks with owner, likelihood, impact, and score"
  - each score uses the same scale and names the evidence behind it
  - one risk is treated differently because its impact is availability, not secrecy
sources:
  - title: NIST — Cybersecurity Framework 2.0
    url: https://www.nist.gov/cyberframework
    kind: primary
  - title: NIST SP 800-30 — risk assessment guide
    url: https://csrc.nist.gov/pubs/sp/800/30/r1/final
    kind: primary
  - title: OWASP — risk rating methodology
    url: https://owasp.org/www-community/OWASP_Risk_Rating_Methodology
    kind: practice
---

## Why this matters

Every security conversation eventually asks "how bad is this?" Without a shared
method the answer is volume: the loudest finding wins. A simple, consistent scale
lets you compare a missing backup with an outdated library and decide which one
gets fixed this week. It also gives you a defensible reason to say no.

## The idea

Confidentiality, integrity, and availability are three different losses. A leaked
read-only dataset is a confidentiality incident. A modified price list is an
integrity incident. A service that cannot serve is an availability incident. The
same control can improve one and worsen another: aggressive rate limiting protects
availability from abuse and can deny legitimate users.

Risk is usually likelihood times impact, with a scale you write down. The number is
less important than the consistency. Record the evidence, the owner, and the date;
a register without an owner is a wish list.

```text
score = likelihood (1-5) x impact (1-5)
1-4 low, 5-9 medium, 10-16 high, 17-25 critical
```

Pick a scale that fits the organisation. A five-point scale with written anchors
("3 = a competent outsider can do it with public tools") is more useful than a
decimal precision nobody can reproduce.

## Build

1. Take the system from the threat model, or a small service you run.
2. Write `sec/risk-register.md` with five risks. For each: description, asset,
   CIA impact, likelihood with evidence, impact with evidence, score, owner, and
   proposed treatment (mitigate, transfer, accept, avoid).
3. Use the same scale for all five and write the anchors at the top.
4. Mark one risk as accepted with a reason and an expiry date. Accepted is a
   decision, not a failure to decide.
5. Mark one risk where availability matters more than confidentiality and explain
   how that changes the control you choose.
6. Re-rank after adding one piece of evidence. Show what moved and why.

Do not use a CVSS score as the whole answer. CVSS describes a vulnerability, not
your asset, exposure, or business impact.

## Stretch

Add a residual-risk column: after the proposed control, what score remains? Then
explain why a control that removes a risk entirely is rare and suspicious.

## Traps

> [!WARNING]
> Multiplying two guesses produces a precise-looking number with no information.
> Write the evidence next to each factor.

> [!WARNING]
> "Likely" means different things to a developer, an operator, and an attacker.
> Define it with an example that the team can check.

> [!WARNING]
> A risk accepted forever is an unowned risk. Put an owner and a review date on it.
