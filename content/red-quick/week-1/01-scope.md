---
day: 1
title: Scope and rules of engagement
minutes: 75
type: build
objective: Write an engagement dossier that makes every target, technique, and stop condition checkable before testing begins.
done_when:
  - "`red/01-scope/engagement.md` names the authorising party, the exact lab range, the testing window, and the stop conditions"
  - "`red/01-scope/scope_check.py` accepts an address inside the lab CIDR and rejects an outside address and a lookalike domain"
  - one requested technique is refused in writing because the authorisation does not cover it
sources:
  - title: NIST SP 800-115 — Technical guide to information security testing and assessment
    url: https://csrc.nist.gov/pubs/sp/800/115/final
    kind: primary
  - title: OWASP — Web Security Testing Guide
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
  - title: TryHackMe — legal and scoping rooms
    url: https://tryhackme.com/
    kind: practice
---

## Why this matters

The difference between a security test and a crime is authorisation, not intent.
A tester who "only looked" at a host outside the agreed range has still accessed a
system without permission. The dossier is the first technical artifact of an
engagement: it turns a conversation into a set of boundaries a stranger can check.

## The idea

Authorisation has a chain. The person granting it must own the asset or be able to
bind the owner. Their permission must be written, dated, and specific about the
targets: CIDR ranges, hostnames, accounts, and APIs. The rules of engagement then
say how testing may happen: allowed and denied techniques, the time window, data
handling, who to call, and the conditions that stop the engagement immediately.

"Test our stuff" is not a scope. Neither is a public bug bounty page: it authorises
only the assets it lists, under its own terms, and says nothing about a different
company or a subsidiary. When a target is ambiguous, the safe move is to stop and
ask for a written amendment. That is not bureaucracy; it is the control.

```python
import ipaddress
LAB_NET = ipaddress.ip_network("10.20.30.0/24")
LAB_HOSTS = {"portal.lab.example", "dc01.lab.example"}

def in_scope(target):
    try:
        return ipaddress.ip_address(target) in LAB_NET
    except ValueError:
        return target in LAB_HOSTS
```

The host set is exact on purpose. A suffix check would accept
`portal.lab.example.evil.test`; an exact match will not. Scope checks fail closed.

## Build

1. Create `red/01-scope/engagement.md` with these headings: parties, authority,
   targets, exclusions, window, allowed techniques, denied techniques, contacts,
   data handling, stop conditions, cleanup.
2. Name the authorising party by role, not by a personal name, and record the
   reference for the written permission (a lab platform's terms, or your own
   written statement as the VM owner). State the exact range and the expiry.
3. Add a stop condition for each of: unexpected production data, a real person's
   account, a service becoming unavailable, and any target outside the range.
4. Write `scope_check.py` from the snippet. Accept targets on the command line and
   print `IN SCOPE` or `OUT OF SCOPE`, exiting non-zero on refusal.
5. Add one technique you want but cannot have yet, such as password spraying, and
   record it as denied pending a separate written approval. Say why.
6. Run three checks: an address inside the range, an address one octet outside it,
   and `portal.lab.example.evil.test`. Paste the output into the dossier.
7. Ask someone else to name a target they believe is in scope. Verify it with the
   guard, not with memory.

## Stretch

Add a time-window check to the guard so it refuses to run outside the agreed hours,
and hash the dossier at the start of each session so changes are visible.

## Traps

> [!WARNING]
> "The client said it was fine" is not authorisation. Verbal permission is hard to
> prove, easy to misremember, and usually comes from someone who cannot grant it.

> [!WARNING]
> Scope drift happens one host at a time: a shared CDN, a subsidiary domain, a
> "related" IP. If it is not written down, it is out of scope, even if it responds.
