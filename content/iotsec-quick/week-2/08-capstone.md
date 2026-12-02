---
day: 8
title: Write the disclosure report
minutes: 150
type: project
objective: Write a disclosure report that a vendor engineer can reproduce and a lawyer can approve.
done_when:
  - "`08-disclosure/report.md` states the model and firmware version, access required, reproduction from a fresh device, observed versus expected behaviour, impact, and a concrete fix"
  - "every claim cites an artefact from sessions 01-07 by filename and SHA-256, and the report opens with a scope and authorisation statement for the owned device"
  - "the draft is not sent, vendor contact details are placeholders unless written permission exists, and at least one weak finding is rejected or downgraded with a reason"
sources:
  - title: CISA — coordinated vulnerability disclosure program
    url: https://www.cisa.gov/coordinated-vulnerability-disclosure-process
    kind: primary
  - title: OWASP — vulnerability disclosure cheat sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/Vulnerability_Disclosure_Cheat_Sheet.html
    kind: primary
  - title: FIRST — CVSS v4.0 specification
    url: https://www.first.org/cvss/
    kind: practice
---

## Why this matters

A vulnerability nobody can reproduce is a rumour; a report that overstates access
is a liability. This report is the course deliverable and it has legal weight.
Write it for the vendor engineer and the lawyer who approves sending it.

## The idea

A usable report answers six questions in order. What is affected: model, hardware
revision, firmware version. Who can reach it: physical, LAN, or internet, with
preconditions named. How to reproduce it: numbered steps from a fresh device.
What happens: observed versus expected. Why it matters: who gains what. How to
fix it: a specific change plus a compensating control.

```text
Title:    Predictable admin password on <model> firmware <version>
Affected: rev B, firmware 1.4.2 and 1.4.3; LAN, unauthenticated
Repro:    reset, browse /setup, log in admin/admin
Observed: dashboard, no forced change; expected unique credential
Impact:   LAN attacker changes DNS, disables updates
Fix:      per-device secret, forced rotation on first login
Evidence: findings.csv C-03; uart.log sha256:...
```

Separate access from impact: "physical access required" is not the same class as
"unauthenticated from the LAN", even when both end in a root shell. Score what
you demonstrated; a high base score with a physical vector is not a remote bug.

Disclosure is a process, not a megaphone. Vendors publish a security contact or
`security.txt`; CISA and national CERTs coordinate when direct contact fails.
Ninety days is a convention, not a law or a licence to publish early. Never demand
payment or test vendor systems.

## Build

1. Pick the three strongest findings. Reject the rest in `rejected.md` with a reason.
2. Write `report.md` with the six headings, using the exact model, board
   revision, and firmware build string from session 01.
3. Write reproduction from a factory reset with commands and observed output:
   cable, network, browser, account. A stranger must not need to ask you.
4. Add an evidence table: artefact path, SHA-256, and the claim it supports. A
   claim with no artefact is deleted or marked unverified.
5. State impact in user terms: what changes, what is read, what survives a
   reboot. Name the attacker position and the effort.
6. Write the fix as an engineering change: remove the account, force rotation,
   sign updates, disable the debug console, or fuse the boot key. Add a
   compensating control for devices already shipped.
7. Score one remote finding with CVSS and write the vector beside the score.
   Explain any component that depends on configuration you observed.
8. Redact serial numbers, MAC addresses, Wi-Fi names, tokens, and screenshots of
   your network. Replace vendor contacts with placeholders.
9. Write the timeline and open questions. Do not send. Even with written
   permission to contact the vendor, a human reviews the draft first.

## Stretch

Write two summaries: 150 words for a product manager, and a 90-day timeline with
branches for "vendor responds", "vendor disputes", and "no response".

## Traps

> [!WARNING]
> Calling a physical teardown finding "remote" inflates the score and destroys
> trust when the vendor reproduces it. Put the precondition in the title.

> [!WARNING]
> Sending or publishing before the owner and vendor are contacted can breach the
> authorisation you relied on. A draft is the deliverable, not a press release.
