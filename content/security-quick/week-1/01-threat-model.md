---
day: 1
title: Threat modeling
minutes: 90
type: build
objective: Draw a small system's trust boundaries and name the threats at each one.
cold_open: 1
done_when:
  - "`sec/threat-model.md` lists assets, actors, trust boundaries, and five threats"
  - each threat names the boundary it crosses and the control that would reduce it
  - one threat is rejected as out of scope with a written reason
sources:
  - title: OWASP — threat modeling
    url: https://owasp.org/www-community/Threat_Modeling
    kind: primary
  - title: NIST — Cybersecurity Framework 2.0
    url: https://www.nist.gov/cyberframework
    kind: primary
  - title: OWASP Threat Dragon
    url: https://owasp.org/www-project-threat-dragon/
    kind: practice
---

## Why this matters

Security work without a model becomes a list of tools: a scanner here, a firewall
there, a policy nobody reads. A threat model is the smallest artifact that keeps
the work honest. It says what you are protecting, from whom, across which boundary,
and what you decided not to defend. That last part is what most lists omit.

## The idea

A threat model has four nouns and one verb. Assets are the things whose loss
matters. Actors are the people or programs that can act on them. Trust boundaries
are the places where data or authority changes hands. Threats are the ways an actor
can cross a boundary to harm an asset. The verb is *decide*, because a model that
does not change a control is a diagram.

```text
browser --HTTPS--> web app --SQL--> database
   |                  |
 public            internal
 boundary          boundary
```

Ask four questions at each boundary: what can go wrong, what would it cost, what
makes it easier or harder, and what will we do about it. STRIDE is a checklist for
the first question: spoofing, tampering, repudiation, information disclosure,
denial of service, elevation of privilege.

## Build

Pick a small system you can describe on one page: a notes app, a home router, a
lab service, or the course site itself.

1. Write `sec/threat-model.md` with assets (data, availability, reputation),
   actors (anonymous user, logged-in user, admin, operator, insider), and a
   one-page diagram with every trust boundary marked.
2. For each boundary, write at least one threat. Use STRIDE as a prompt, then
   discard categories that do not apply.
3. For each threat, name one preventive or detective control. If the control is
   "none", say so and explain the accepted risk.
4. Reject one threat explicitly: out of scope, already mitigated, or cheaper to
   accept than to fix. Write the reason.
5. Hand the model to someone who did not build the system and ask them to find one
   boundary you missed. Add it.

Do not list every CVE in the news. Five threats you understand beat fifty you
copied.

## Stretch

Add a data-flow line for a backup or an admin console. Explain which boundary it
crosses and why the same control that protects the web tier may not protect it.

## Traps

> [!WARNING]
> A threat model with no trust boundaries is a component diagram. The boundary is
> where the interesting failures happen.

> [!WARNING]
> "The attacker" is not an actor. Name the capability: anonymous internet user,
> authenticated customer, compromised dependency, or insider with database access.

> [!WARNING]
> A control you cannot test is a hope. Write how you would observe that it works.
