---
day: 1
title: SOC workflow and the alert lifecycle
minutes: 75
type: build
objective: Move one synthetic alert through a documented lifecycle and leave a triage note a reviewer can replay.
done_when:
  - "`soc/triage-001.md` records the alert id, entity, UTC open time, disposition, and one evidence pointer"
  - "`soc/lifecycle.md` shows every transition from new to closed or escalated with a timestamp and a role, not a name"
  - an alert whose sensor stopped forwarding is dispositioned inconclusive with a telemetry-gap note, not false positive
sources:
  - title: NIST SP 800-61 — Computer Security Incident Handling Guide
    url: https://csrc.nist.gov/pubs/sp/800/61/r2/final
    kind: primary
  - title: CISA — Federal incident and vulnerability response playbooks
    url: https://www.cisa.gov/resources-tools/resources/federal-government-cybersecurity-incident-and-vulnerability-response-playbooks
    kind: primary
  - title: Blue Team Labs Online — analyst challenges
    url: https://blueteamlabs.online/
    kind: practice
---

## Why this matters

A tier-one analyst sees more alerts before lunch than can be investigated
properly. The job is not to clear the queue; it is to make a defensible decision
about each alert quickly, and to leave a record that survives a shift change. The
record is the product. A closed alert with no evidence is a guess with a
timestamp.

## The idea

An alert is a claim: a rule saw a pattern and asserted something about an entity.
Triage tests the claim. The lifecycle makes the test visible to the next person.

A workable vocabulary is small: **new**, **triaged**, **dispositioned**, and
**closed** or **escalated**. Each transition needs a timestamp and the role that
made it. In a small team one person wears several hats; record the hat, not the
name.

The disposition is equally closed: true positive (malicious), benign true
positive (the behaviour happened and was expected), false positive (the rule
misfired), or inconclusive (you cannot separate the stories with the data you
have).

```yaml
alert: 4471
entity: lab-host-03 / svc-backup / powershell.exe
opened_utc: 2026-04-02T08:14:09Z
benign_story: backup wrapper encodes a long argument list
discriminator: decode the script block; check parent and signer
evidence: ev-02 (script block 4104, record 884213)
disposition: escalated
```

## Build

1. Create `soc/` and write `soc/queue.jsonl` with four synthetic alerts using
   documentation addresses (`192.0.2.0/24` and peers) and lab host names. Give
   one alert a `sensor_last_seen` three days stale.
2. Run `date -u` and open alert 001. Before reading any telemetry, write the
   restatement and the most likely benign story — this is your prior.
3. Create `soc/evidence.jsonl` with six synthetic events and cite by file:line,
   for example `ev-02 = evidence.jsonl:4`.
4. Walk the alert through the lifecycle in `soc/lifecycle.md`. Add the role for
   each transition. Do not skip from new to closed.
5. Write `soc/triage-001.md` using the shape above. Keep the timer visible; stop
   at fifteen minutes even if the answer is "need more data".
6. Review alert 004, the one with the stale sensor. Record the gap, the exact
   source that is missing, and what you would need to decide. Do not call it
   benign because nothing fired.

## Stretch

Add a fifth alert that touches two hosts and one service account. Write the
escalation as one sentence plus the question the next tier must answer, then name
the roles that own the account and host isolation decisions.

## Traps

> [!WARNING]
> The queue rewards speed, so the tempting move is to close an alert as benign
> because the rule is noisy. A benign true positive still needs the innocent
> explanation tied to an event. "Probably a backup" is a hypothesis, not a
> disposition.

> [!WARNING]
> A quiet sensor looks exactly like a quiet host. If the last event from the
> entity predates the alert window, absence proves nothing. Check forwarding
> health before the suspect, and record the gap as the reason for inconclusive.
