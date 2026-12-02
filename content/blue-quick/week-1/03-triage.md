---
day: 3
title: Triage and false positives
minutes: 75
type: build
objective: Separate false positives, benign true positives, and unknowns across eight synthetic alerts using the cheapest discriminating check.
done_when:
  - "`triage/notes.md` gives all eight alerts an entity, strongest evidence line, disposition, and confidence"
  - the benign true positive and the true false positive are both present and distinguished in writing
  - one alert with missing telemetry is escalated as inconclusive with the exact question and source needed
sources:
  - title: NIST SP 800-61 — Computer Security Incident Handling Guide
    url: https://csrc.nist.gov/pubs/sp/800/61/r2/final
    kind: primary
  - title: MITRE ATT&CK — adversary tactics and techniques
    url: https://attack.mitre.org/
    kind: primary
  - title: CyberDefenders — blue team challenges
    url: https://cyberdefenders.org/
    kind: practice
---

## Why this matters

Most alerts are not intrusions, and a few are. The expensive mistakes run in both
directions: closing a real intrusion as noise, and spending an afternoon on a
rule that fired on a scheduled task. Triage is the discipline of telling those
apart with the least evidence that settles the question, then writing down why.

## The idea

Four dispositions, and they are not interchangeable:

- **True positive** — the behaviour happened and was not wanted.
- **Benign true positive** — the behaviour happened and was expected. The rule is
  noisy, not broken.
- **False positive** — the rule misfired; the underlying event did not happen as
  described, or the fields were misread.
- **Inconclusive** — the available data cannot separate the stories. Escalate.

The distinction matters because the fixes differ: a benign true positive needs a
filter or a context join, while a false positive needs a rule or parser repair.
Using one label for both hides the repair and trains people to ignore the rule.

For every alert, write the innocent story first, then pick the cheapest check
that can kill it: ownership, parent process, signer, logon type, one DNS lookup.
A full disk scan is not a triage step.

```text
claim:        powershell.exe ran with an encoded command
innocent:     backup wrapper encodes a long argument list
discriminator: decode the command; inspect parent and signature
result:       parent is the signed backup agent, command is a file list
disposition:  benign true positive
```

## Build

1. Create `triage/alerts/` with eight synthetic alert files: rule name, entity,
   two or three event lines, and `sensor_health`. Use lab names only.
2. Include an encoded command from a signed backup agent; a "suspicious login"
   from stale GeoIP; a successful password spray; a scanner's port sweep; a host
   with a dead log forwarder; and a hash match against a known-good installer.
3. Write `triage/notes.md` with one section per alert: claim, innocent story,
   discriminator, result, disposition, confidence, and the next action.
4. Timebox each alert to eight minutes. When the timer ends without a
   discriminator, write inconclusive and name the missing source. Do not fill the
   gap with intuition.
5. For the password spray, record the failures-to-success transition and the
   account's normal working hours; decide whether the success is explainable.
6. For the stale GeoIP case, show the lookup result that contradicts the alert
   and state which database version produced it.

## Stretch

Take the noisiest rule and write a tuning proposal: the added field, the expected
reduction in alerts, and one malicious case it might now miss.

## Traps

> [!WARNING]
> "False positive" is not a synonym for "probably fine". If the login really
> happened and was expected, it is a benign true positive; if the alert's own
> logic was wrong, it is a false positive. Mislabel it and the detection engineer
> fixes the wrong thing.

> [!WARNING]
> The asset owner saying "that was me" is a lead, not evidence. Ask for the
> event on the host, the session, or the change ticket. People are honest and
> still wrong about which machine ran what at 02:00.
