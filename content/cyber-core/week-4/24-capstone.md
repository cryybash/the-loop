---
day: 24
title: Capstone
minutes: 120
type: project
objective: Deliver a threat model, control map, and one tested detection for a small system.
done_when:
- every in-scope threat maps to a control, owner, and test
- the detection fires on the synthetic case and not on the benign one
- the accepted gaps have a reason and a review date
sources:
- title: NIST — Cybersecurity Framework 2.0
  url: https://www.nist.gov/cyberframework
  kind: primary
- title: OWASP ASVS
  url: https://owasp.org/www-project-application-security-verification-standard/
  kind: primary
- title: MITRE ATT&CK
  url: https://attack.mitre.org/
  kind: primary
---

## Why this matters

Security work becomes real when the model, the control, and the evidence point at
the same thing. This capstone is deliberately small: one system, a threat model, a
control map, and one detection you can prove. It is the artifact you can show
someone who asks "what did you actually do?" without handing them a tool logo.

## The idea

The chain is: asset → threat → control → test → evidence → residual risk. Break any
link and the claim is a wish.

- A threat with no boundary is a worry.
- A control with no owner is a plan.
- An owner with no test is a hope.
- A test with no evidence is a story.
- Evidence with no residual risk pretends the problem is solved.

Map each item to a NIST CSF function only if it helps communication. The framework
is a vocabulary, not the work.

## Build

1. Pick a small system you own: a lab API, a home router, a container service.
2. Reuse the threat model and risk register from earlier sessions; update them
   rather than starting over.
3. Write `sec/control-map.md`: threat, control, type, owner, test, evidence,
   residual risk.
4. Run one control test and one detection test. Attach the commands and output.
5. List accepted gaps with a reason and a review date.
6. Write a one-page summary: the three risks that matter, the controls that address
   them, and the one gap that needs a decision.
7. Ask someone who did not build the system to reproduce one row. Fix the rows that
   fail that test.

Use synthetic data and roles, not real personal data or internal addresses.

## Stretch

Add a second detection for the same threat and explain why prevention and detection
are not redundant. Then show what happens when the detection's data source is
missing.

## Traps

> [!WARNING]
> A framework mapping is not evidence. The test and the observed output are.

> [!WARNING]
> Residual risk is never zero. Name what remains and who accepts it.

> [!WARNING]
> A gap with no owner and no date is a wish. Schedule it or accept it in writing.
