---
day: 1
title: SOC workflow and triage
minutes: 75
type: build
objective: Take five lab alerts from queue to a written disposition, each backed by an artifact you can point at.
cold_open: 1
done_when:
  - Five alerts each have a disposition and a linked event, query, or screenshot
  - At least one alert is escalated with a reason a peer could act on
  - Median time per alert is under fifteen minutes, recorded honestly
sources:
  - title: MITRE ATT&CK — the shared vocabulary for what fired
    url: https://attack.mitre.org/
    kind: primary
  - title: Blue Team Labs Online — triage challenges
    url: https://blueteamlabs.online/
    kind: practice
  - title: LetsDefend — SOC alert queue simulator
    url: https://letsdefend.io/
    kind: practice
---

## Why this matters

A tier-one SOC analyst sees a hundred alerts before lunch. The job is not to
investigate all of them; it is to make a defensible decision about each one
quickly, and to leave a trail that survives review. That is a skill, and it is
the skill this whole path is built on. Every later session — memory, disk,
hunting, the incident report — is the same loop with more expensive evidence.

It is also the most available entry point into security work. If you can show a
hiring manager five alerts triaged with timestamps, evidence, and one escalation
that turned out to matter, you have demonstrated more than a certificate does.

## The idea

An alert is a claim, not a fact. A rule saw a pattern and asserted something
about it. Your job is to test the claim against telemetry, not to accept it
because it is red in a queue.

Four questions, in this order:

1. **What fired, and on which entity?** Host, user, process, IP, hash. If you
   cannot name the entity in one sentence, you have not read the alert.
2. **Is the telemetry trustworthy?** A logon alert on a host that stopped
   forwarding logs three days ago is a different problem. Check the sensor before
   the suspect.
3. **What would this look like if it were benign?** Write the innocent story
   down. "Backup service runs an encoded PowerShell command at 02:00" is a
   story. Now the question has a shape.
4. **What is the cheapest check that separates the two stories?** Asset owner,
   parent process, signer, hash reputation, logon type, a single query. Cheap
   first. A full disk scan is not a triage step.

Then decide inside a fifteen-minute box. The dispositions are a small, closed
vocabulary, and using it precisely is half the skill:

- **True positive (malicious)** — the behaviour happened and was not wanted.
- **Benign true positive** — the behaviour happened and was expected. The rule
  is noisy, not wrong.
- **False positive** — the rule misfired; the behaviour did not happen.
- **Inconclusive → escalate** — you cannot separate the stories with the data you
  have. Escalation is not failure; unrecorded guessing is.

Every disposition carries evidence: an event record ID, a query, a timestamp in
UTC, a screenshot of the raw event. If a reviewer cannot re-run your check, you
have written an opinion, not a triage.

```yaml
alert: Suspicious encoded PowerShell
host: WIN-ACCT-03
entity: svc_backup / powershell.exe
fired_at: 2026-03-04T09:12:41Z
telemetry: Sysmon 1 + 4104 present; no network events (gap)
benign_story: backup wrapper encodes a long command line
discriminator: decode 4104, then check parent and signer
evidence: 4104 record 884213; parent 4660 taskeng.exe
disposition: escalated
confidence: medium
next: pull 4624 type 3 for svc_backup over 48h
```

## Build

Work on a lab account only — BTLO, LetsDefend, or a CyberDefenders challenge
with an alert queue. Five alerts, same day, no cherry-picking the easy ones.

1. Create `case/` and one `case/NN-triage.md` per alert. At the top of each,
   paste the alert text verbatim and the time you opened it. `date -u` is your
   clock for the rest of the session.
2. Before you look at any telemetry, write two lines: the alert restated in your
   own words, and the most likely benign explanation. This is your prior, and
   committing to it is what stops you from rationalising later.
3. Pull the triggering event plus every event for that entity within fifteen
   minutes either side. Export it — CSV, JSON, or a saved search URL — so the
   evidence outlives the session.
4. Run discriminators cheapest-first and record each result, including the ones
   that came back empty. Stop when the two stories are separated, or when the
   timer ends.
5. Write the disposition, one evidence pointer, and a confidence of low,
   medium, or high. If you escalate, the escalation names the exact question the
   next tier must answer. "Suspicious" is not a question.
6. When all five are done, fill in the elapsed minutes honestly, then pick the
   noisiest rule you saw and write one tuning note: a threshold, an allowlist, or
   a field the rule should have used.

The artifact is the five records, not a clean desk. A record that says "could not
tell, here is why, here is what I need" is worth more than a confident wrong
close.

## Stretch

Put on the detection engineer's hat for one hour. Take the alert you escalated
and write the rule you wish had fired instead: the fields, the threshold, and the
false-positive cases. Then estimate how many of your other four alerts that rule
would have suppressed, and argue why it would not have suppressed the escalated
one. This is the loop that turns triage experience into better detections.

## Traps

> [!WARNING]
> Work only on lab data or data you are authorised to handle. Real alert queues
> contain personal data; do not paste logs, memory images, or indicators into
> public sandboxes, pastebins, or chat tools. "It was already on the internet" is
> not a data-protection policy.

> [!WARNING]
> "It's always noisy" is how a real intrusion gets closed as benign. If you
> cannot articulate the innocent explanation and the check that confirms it, the
> disposition is inconclusive, not false positive. Alert fatigue is a detection
> bug, not a licence to stop looking.

> [!WARNING]
> Timestamps lie more often than logs do. A SIEM showing local time, an endpoint
> showing UTC, and a firewall showing a different offset will invent an attack
> that never happened. Normalise everything to UTC before you build a sequence,
> and write the offset in your notes.
