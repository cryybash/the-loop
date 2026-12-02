---
day: 12
title: Capstone
minutes: 150
type: ship
objective: Run recon, foothold, escalation, and report in one sitting, and hand over the artifact.
build: >-
  Against your own lab, go from an unauthenticated position to root or SYSTEM through at least two
  services, keeping a timestamped command log. Deliver the report, the reconstructed timeline, and the
  three detections that would have caught you.
done_when:
  - "the timeline is rebuilt from log timestamps, not from memory"
  - "there is one finding per weakness used, each with a fix the client can verify"
  - "the lab is restored from snapshot and the report says so, with the snapshot name"
sources:
  - title: "MITRE ATT&CK — technique mapping for the report"
    url: https://attack.mitre.org/
    kind: primary
  - title: "FIRST — CVSS scoring for each finding"
    url: https://www.first.org/cvss/
    kind: primary
  - title: "Hack The Box Academy — end-to-end lab paths"
    url: https://academy.hackthebox.com/
    kind: practice
---

## Why this matters

Everything so far has been one skill at a time. This is the first time you run the whole
thing under a clock, against a host you own, and hand the result to someone who was not
there. That handover is the job.

The difference between a walkthrough and an assessment is not the exploit. It is the
timestamped log, the timeline rebuilt from evidence, and a finding for every weakness
you used — including the boring ones.

## The idea

An assessment is a chain of custody. Every action has a time, every time maps to a log
line, and every log line supports a claim in the report. Break the chain and the report
becomes a story about what you remember doing.

Two services minimum, because real chains pivot. Get in through one service, use what it
gives you to reach the second, and escalate from there. Record the pivot: the credential,
the file, the configuration that made it possible. That transition is usually the most
interesting finding, and it is the one people forget to write down.

```bash
script --timing=timing.log -a session.log
export PROMPT_COMMAND='printf "%s %s\n" "$(date -u +%FT%TZ)" "$(history 1)" >> ~/cmdlog'
```

`script` captures everything the terminal showed, including output. `PROMPT_COMMAND`
gives you a timestamped command line you can join to the target's logs. Use both: the
first is the record, the second is the index.

## Build

Restore the lab from the `clean` snapshot first. If you do not have one, take it now and
name it — the done-when requires a snapshot name in the report.

1. Write the scope block at the top of `report.md`: RoE reference, targets, window, and
   the out-of-scope list. Start the session log before your first command.
2. Recon outside-in, as in sessions 3–6: what is reachable, what is listening, what the
   web surface looks like. Timebox it. Write down the hypothesis you are chasing before
   each probe.
3. Get the first foothold through a service weakness you can explain in one sentence.
   Capture the request or command that worked, and the log line it produced on the
   target.
4. Pivot. Enumerate the host from the foothold (session 2), find the second service or
   the credential that unlocks it, and record the exact artifact that made the pivot
   possible.
5. Escalate to root or SYSTEM. Keep the proof minimal: `id` output is enough. Do not
   leave a new backdoor behind; you already have a snapshot and you do not need one.
6. Rebuild the timeline from the target's logs, not from your shell history. Join
   `auth.log`, the web log, `journalctl`, and `auditd` on UTC timestamps. Every entry
   gets a source and a confidence note; unmatched entries go in an "unexplained" section.
7. Write one finding per weakness used, including initial access, the pivot, and the
   escalation path. Reuse the format from session 11: title, vector, asset, reproduction,
   evidence, impact, remediation with verification.
8. Write the three detections that would have caught you. For each: log source, fields,
   the event, and the false positive you expect. These are designs, not tested rules —
   session 21 is where you test one properly.
9. Export the evidence, then restore the snapshot. Record the snapshot name, the restore
   command, and the post-restore checks in the report. State plainly that the lab was
   restored and when.

## Stretch

Hand the report to somebody who did not watch you work and ask them to reproduce the
initial foothold from the document alone. Time how long it takes and note every question
they ask. Each question is a missing sentence; add them and re-test once.

## Traps

> [!WARNING]
> Restoring the snapshot before exporting logs destroys the evidence the timeline depends
> on. Copy the logs out, hash them, and only then revert. "I can re-run it" is not
> evidence, because the second run will not have the same timestamps.

> [!WARNING]
> Shell history has no timestamps and no output. A timeline built from it is a
> reconstruction of what you think happened, and it will disagree with the target's
> logs at exactly the moment somebody checks. Join on log timestamps.

> [!WARNING]
> Reporting only the escalation step leaves out the weakness that got you in, which is
> usually the cheaper fix and the one the client can actually ship this month. One finding
> per weakness used, including the unglamorous ones.
