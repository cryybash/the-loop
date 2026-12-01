---
day: 9
title: Legal and ethical scope
minutes: 75
type: build
objective: Write a rules-of-engagement document that says what is allowed, what is not, and who can stop the work.
cold_open: 2
done_when:
  - "`sec/scope.md` names the target, time window, techniques, data handling, and emergency contact"
  - one technique you might want is excluded explicitly and the exclusion is explained
  - the document says who can authorize, who can pause, and what happens to collected data
sources:
  - title: NIST SP 800-115 — technical security testing
    url: https://csrc.nist.gov/pubs/sp/800/115/final
    kind: primary
  - title: CISA — vulnerability disclosure
    url: https://www.cisa.gov/vulnerability-disclosure-policy-template
    kind: primary
  - title: PortSwigger — testing checklist
    url: https://portswigger.net/web-security
    kind: practice
---

## Why this matters

The difference between a security test and a crime is authorization, and the
difference between a professional and a liability is scope. A verbal "go ahead"
does not survive an outage, a leaked record, or a lawyer. A written scope protects
the tester, the target, and the person who asked for the work.

This session is not legal advice. Laws and contracts vary by jurisdiction and
organisation; get local review before testing anything you do not own.

## The idea

A rules-of-engagement document answers:

- **Who** authorizes the work, and who can pause or stop it?
- **What** systems, accounts, and data are in scope? What is explicitly out?
- **When** may testing happen, and are there blackout windows?
- **How** may you test? Which techniques are allowed, and which are forbidden?
- **What** happens to evidence and data: storage, encryption, retention, deletion?
- **What** if something breaks, or you find a real compromise?

Authorization must come from someone who can actually grant it. A staging server
you found is not in scope because it is reachable. A production database is not in
scope because the app is. Emergency stop is a feature, not an insult.

## Build

Write `sec/scope.md` for a lab you own. It should be usable as a template.

1. Parties: client, tester, approver, emergency contact. Use roles, not real names
   if this will be shared.
2. Targets: hostnames, IP ranges, accounts, and a clear "out of scope" list.
3. Window: start, end, blackout periods, and the time zone.
4. Techniques: allowed, allowed with approval, forbidden. Include social
   engineering, denial of service, data exfiltration, and production writes.
5. Data: what you may collect, where it is stored, who can read it, retention, and
   deletion. No real personal data in a training report.
6. Stop conditions: what triggers a pause, who decides, and how you communicate.
7. Disclosure: who is told, in what order, and what you will not publish.

Then add one paragraph explaining a technique you excluded and why. If you cannot
name a reason, the scope is too vague.

## Stretch

Compare your document with a public vulnerability disclosure policy. List three
clauses you would add to a paid engagement and one you would remove for a
low-risk internal test.

## Traps

> [!WARNING]
> "It's just a lab" is not authorization for a host you do not own. Ownership or a
> signed permission is the boundary.

> [!WARNING]
> A scope that lists only targets but not techniques invites an argument after an
> outage. Name the forbidden actions.

> [!WARNING]
> Collected evidence can contain personal data. Encrypt it, limit access, and
> delete it on the agreed schedule; do not paste it into a report.
