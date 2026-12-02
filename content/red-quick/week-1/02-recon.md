---
day: 2
title: Passive reconnaissance
minutes: 75
type: build
objective: Build a passive reconnaissance dossier that separates verified exposure from guesses without sending traffic to the target.
done_when:
  - "`red/02-recon/dossier.md` lists eight exposures, each with a source URL, collection date, confidence, and defender action"
  - a packet capture or lab firewall log shows no connection from the engagement host to the target during collection
  - one candidate is rejected for lack of corroboration or because it identifies a private individual, with the reason written down
sources:
  - title: MITRE ATT&CK — Reconnaissance
    url: https://attack.mitre.org/tactics/TA0043/
    kind: primary
  - title: OWASP — Web Security Testing Guide, information gathering
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
  - title: HackTricks — OSINT and reconnaissance
    url: https://book.hacktricks.wiki/
    kind: practice
---

## Why this matters

Most engagements start with what the organisation already published: DNS records,
certificates, code, job posts, and metadata. An attacker can build a target list for
weeks without touching the network. A defender can remove exposure before it is
used, and a tester arrives at the scan with a map instead of a guess.

## The idea

Passive reconnaissance uses data someone else already collected or published.
Certificate transparency logs, RDAP registration data, search-engine indexes, public
code repositories, and archived pages are examples. The target sees nothing
because the request never goes to the target. Active reconnaissance, by contrast,
sends packets and is a different phase with different permissions.

Passive does not mean harmless. You are often handling personal data: a name in a
commit, an email in a certificate, a profile linked to an internal system. Collect
only what the engagement needs, keep it in the lab, and never publish a dossier that
identifies a person. Record the source, date, and confidence for every item.

```bash
# Query a third-party log, not the target. Save first, analyse second.
curl -s 'https://crt.sh/?q=lab.example&output=json' > crt.json
python3 - <<'PY'
import json
for row in json.load(open("crt.json")):
    for name in row["name_value"].splitlines():
        print(name)
PY
```

`lab.example` is a reserved name. Substitute a domain you own or one the lab
explicitly provides. If the query returns nothing, that is a result, not a failure.

## Build

1. Choose a target you own or a lab domain named in `engagement.md`. Passive only:
   no port scans, no requests to the target's web server, no DNS brute force.
2. Collect from at least three independent sources: certificate transparency,
   registration data, and public search or code. Save the raw response before you
   parse it.
3. Write `red/02-recon/dossier.md` as a table: asset, type, source URL, collected
   date, confidence (`confirmed`, `likely`, `unverified`), what it reveals, and the
   defender action that would remove or reduce it.
4. Corroborate each `confirmed` item with a second source that does not derive from
   the first. Downgrade anything you cannot corroborate.
5. Reject one candidate. Good reasons: it is a lookalike domain not owned by the
   target, it names a private individual, or only one weak source supports it.
6. Prove passivity. Start a capture on the engagement host filtered to the target,
   run the collection, and show zero packets. Save the capture summary.
7. Pick the three exposures that matter most and write one sentence each on what an
   attacker would do next.

## Stretch

Compare the dossier with the target's own asset inventory. Every asset in the
dossier but not the inventory is a shadow-IT candidate; explain how you would
confirm ownership without touching it.

## Traps

> [!WARNING]
> Visiting a profile, opening a repository, or resolving a host from the target's
> own infrastructure is not passive. Your source IP and timing are visible in logs.

> [!WARNING]
> A certificate in a transparency log proves a name existed, not that a service is
> live or owned by the organisation. Treat it as a lead until corroborated.
