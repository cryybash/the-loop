---
day: 23
title: Incident response
minutes: 90
type: build
objective: Take a synthetic alert through triage, containment, and a report with evidence.
build: >-
  Run a tabletop or lab scenario. Build a timeline from two sources, propose containment, and write the
  report with scope, evidence, and open questions.
done_when:
  - "each timeline entry has a timestamp and a source"
  - "the containment action preserves evidence"
  - "the report names one decision that needs an owner"
sources:
  - title: "NIST SP 800-61 — incident handling"
    url: https://csrc.nist.gov/pubs/sp/800/61/r2/final
    kind: primary
  - title: "MITRE ATT&CK"
    url: https://attack.mitre.org/
    kind: primary
  - title: "Blue Team Labs Online"
    url: https://blueteamlabs.online/
    kind: practice
---

## Why this matters

During an incident, the pressure is to act. Restart the host, disable the account, block
the address — all of which may stop the attacker and destroy the evidence you need to
understand what happened and tell the regulator.

Incident response is the discipline of doing both: containing the damage and preserving the
record. It is also the moment when somebody has to own a decision that has no good option,
and the report is where that decision becomes visible.

## The idea

NIST SP 800-61 gives four phases: preparation; detection and analysis; containment,
eradication, and recovery; and post-incident activity. The phase people skip is analysis,
because acting feels like progress.

The timeline is the spine of the analysis. Every entry is one event with a timestamp, a
source, and a confidence: the authentication log, the web log, the process accounting, the
EDR alert. Two sources agreeing on one event is stronger than one source repeated. Where
they disagree, you have a clock or timezone problem, and that is a finding too.

Containment is a trade-off, not a reflex. Network isolation preserves memory and disk and
stops most spread. Powering off preserves neither, and loses the process list, the network
connections, and the encryption keys in RAM. Deleting the account or the mailbox destroys
the evidence of what it did. Order of volatility decides the sequence: memory, network
state, running processes, disk, remote logs.

```bash
date -u                                   # anchor every command to UTC
ss -tunp > evidence/netstat.txt           # before you touch anything
ps auxwwf > evidence/ps.txt
journalctl --since "2026-11-30 18:00" -u ssh --utc > evidence/auth.txt
cp --preserve=timestamps /var/log/nginx/access.log evidence/
sha256sum evidence/* > evidence/manifest.sha256
```

Collect, hash, then contain. The hash is how you show the copy was not edited while you
worked.

## Build

Run a tabletop with a written scenario, or use a lab host and a synthetic alert. Tabletop
is enough for the timeline and the report, but a lab gives you real logs.

1. Write the scenario in five lines: what alerted, when, which host, what the alert claims.
   Do not add detail you would not have at the start.
2. Triage. Decide whether it is an incident, what the potential scope is, and what you need
   to know first. Write the three questions you would ask before acting.
3. Collect volatile evidence before any containment: network state, processes, logged-in
   users, recent files, and the relevant log window. Hash what you collect.
4. Build the timeline from at least two sources. Each row: UTC timestamp, event, source,
   and which artifact it came from. Mark inferred entries as inferred.
5. Find the contradiction. Two sources will disagree on a time or a sequence, or one will
   have a gap. Write the explanation or the open question — do not smooth it over.
6. Propose containment with the trade-off stated: what it stops, what it preserves, and
   what it costs. Name the alternative you rejected and why.
7. Write the scope section: what you know is affected, what you have ruled out, and what
   you cannot yet see. "Unknown" is a valid entry and much better than a guess.
8. Write the report: summary, timeline, scope, evidence list with hashes, containment
   proposal, open questions, and the decisions needed. One decision must name a role that
   has to make it — reimage or restore, notify or wait, shut the service or keep it up.
9. Add the post-incident section: what detection would have caught this earlier, and what
   would have made the timeline cheaper to build. Hand both to sessions 21 and 22.

## Stretch

Run the same scenario a second time with one source removed — no web logs, or no EDR. Write
the timeline again and compare. The difference between the two reports is the value of that
data source, expressed in something a budget conversation can use.

## Traps

> [!WARNING]
> Powering off or rebooting destroys memory-resident evidence: running processes, network
> connections, and keys. Isolate the host at the network layer, keep it running, and collect
> before you shut anything down.

> [!WARNING]
> Logs from different systems are in different timezones, and a timeline that merges them
> without normalising to UTC will invent an ordering. Convert first, then sort, then check
> the sequence against the story.

> [!WARNING]
> Deleting the compromised account, mailbox, or container is containment that destroys the
> evidence of what it accessed. Disable and preserve, or snapshot first, and only then
> remove.
