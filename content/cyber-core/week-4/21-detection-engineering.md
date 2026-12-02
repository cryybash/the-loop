---
day: 21
title: Detection engineering
minutes: 90
type: build
objective: Write a detection, test it with synthetic evidence, and measure its false positives.
build: >-
  Pick one ATT&CK technique relevant to your lab. Write the data source, condition, window, and response.
  Test with benign and malicious synthetic events.
done_when:
  - "the rule names the technique and the data source"
  - "the benign burst does not fire and the malicious one does"
  - "the false-positive rate or a bounded estimate is recorded"
sources:
  - title: "MITRE ATT&CK"
    url: https://attack.mitre.org/
    kind: primary
  - title: "NIST SP 800-92 — log management"
    url: https://csrc.nist.gov/pubs/sp/800/92/final
    kind: primary
  - title: "Blue Team Labs Online"
    url: https://blueteamlabs.online/
    kind: practice
---

## Why this matters

A detection that nobody has tested is a hypothesis with a cron job. It fires on the wrong
things, misses the right ones, and by the time it matters the analyst has muted it.

This session is the difference between writing a rule and engineering one: you state the
data source, define the window, test both classes of event, and record what the noise
costs. That record is what lets somebody else decide whether to ship it.

## The idea

A detection is an experiment with five parts:

1. **Technique** — the behaviour, with an ATT&CK ID, not a tool name.
2. **Data source** — the log, the fields, and the fact that it is actually collected.
3. **Condition** — the field values and the aggregation, with a threshold if it needs one.
4. **Window** — how much time the condition looks across, and how often it evaluates.
5. **Response** — what an analyst does when it fires, and who owns that action.

The window is where most tuning happens. A single failed login means nothing; ten from one
source in five minutes is a signal; ten across an hour may be a user with a stale password.
Widening the window lowers false positives and delays detection. That trade is a decision,
so write it down.

Measure the noise on a benign corpus, not on imagination: replay a normal day of lab
activity, count fires, and compute a rate — fires per day, or fires per thousand events.
A bounded estimate from a small corpus is honest if you state the corpus size.

```sql
SELECT src_ip, count(*) AS failures
FROM auth_events
WHERE event = 'ssh_login_failed'
  AND ts > now() - INTERVAL '5 minutes'
GROUP BY src_ip
HAVING count(*) >= 10;
```

Then add the response: who triages, what they check first, and what they are allowed to
block. A rule with no response is an alert that trains people to ignore alerts.

## Build

Pick one technique you can actually exercise in the lab — SSH brute force, a new systemd
unit, or a shell spawned by a web server are all good.

1. Write the detection spec first, in `detection/spec.md`: technique ID, data source,
   fields, condition, window, threshold, response, owner. No query yet.
2. Confirm the data source exists and has the fields. If `auth.log` does not record the
   source address you need, the rule is not buildable; fix collection first.
3. Generate the malicious events. Use a lab target you own and a small, bounded burst —
   ten attempts, not ten thousand. Record the exact commands.
4. Generate the benign events: a normal login, a mistyped password, a configuration
   management run, a package upgrade. These are your false-positive candidates.
5. Write the query or Sigma rule and run it against both sets. Record fires, misses, and
   the events that caused them.
6. Tune. Add the filter that removes the benign case, or raise the threshold, or narrow
   the window. Re-run both sets after every change; record the before/after counts.
7. Estimate the false-positive rate. Use a day of normal lab logs if you have them, or a
   bounded sample with the size stated. Write the number and the method.
8. Add the response section: what the analyst sees, what they check, what they may do
   without asking, and who they escalate to. Name a role, not "the team".
9. Version the rule: ID, author, date, test evidence, and the last time it was tuned. A
   rule without a date is a rule nobody owns.

## Stretch

Take the rule and make it fail silently: delete one field from the log source, or stop the
collector for an hour. Prove that your monitoring notices the missing data, not just the
missing alerts. Then add a health check for the pipeline itself — a detection that cannot
tell silence from absence is not finished.

## Traps

> [!WARNING]
> Tuning only on the malicious sample produces a rule that matches your test and nothing
> else. The benign corpus is the harder half of the work, and it is the half that decides
> whether the rule survives a week in production.

> [!WARNING]
> A rule without a response action and an owner is a dashboard, not a detection. If nobody
> knows what to do at 3am, the alert will be acknowledged and closed, and the next real
> one will be too.

> [!WARNING]
> Clock skew and ingestion delay make a five-minute window miss events that arrive late.
> Compare event time with ingest time, and widen the window or key on event time if the
> pipeline is slow.
