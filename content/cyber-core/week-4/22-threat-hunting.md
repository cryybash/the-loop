---
day: 22
title: Threat hunting
minutes: 90
type: build
objective: Form one hypothesis, query for it, and write a negative result you can defend.
build: >-
  Choose a hypothesis about your lab, write the query, run it against a bounded data set, and record
  what you found or why the data cannot answer it.
done_when:
  - "the hypothesis is falsifiable and time-bounded"
  - "the query and data window are reproducible"
  - "a negative result names the data gap that limits it"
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

Detection waits for something you already thought of. Hunting goes looking for what you
did not. It is the part of blue team work that produces new detections and uncomfortable
answers, and it is the part most often done badly — by staring at a dashboard and calling
it investigation.

The discipline is the same as any experiment: one hypothesis, one bounded data set, one
query, and a result you can defend even when it is empty.

## The idea

A hypothesis is a falsifiable statement about behaviour in a time range: "Between 24
November and 1 December, at least one lab host made outbound DNS queries for domains
registered in the previous 30 days." It names the behaviour, the population, and the
window. You can be wrong about it, which is the point.

Then it is reproducible: the query text, the data source, the time window, and the commit
or export of the data. Somebody else should be able to run the same thing and get the same
answer, including "the data cannot answer this".

That last case is common and valuable. If DNS logs were not collected for the window, the
honest result is "unknown, gap: no DNS telemetry before 26 November". A negative result
with a named gap improves the programme; "nothing found" with no gap analysis is a story.

```sql
-- H: a lab host resolved a newly registered domain in the window.
SELECT ts, host, query
FROM dns_events
WHERE ts BETWEEN '2026-11-24' AND '2026-12-01'
  AND query IN (SELECT domain FROM newly_registered WHERE first_seen > '2026-11-01');
```

The query is deliberately narrow. Hunting is not "search everything for anything"; it is
one question, answered well, then the next question.

## Build

Work against the lab logs you collected in sessions 9 and 21. If you have no DNS data, pick
a hypothesis your data can actually test — that constraint is part of the exercise.

1. Write the hypothesis in one sentence with a time range, a population, and a behaviour.
   Put it at the top of `hunt.md` before you write any query.
2. Write the null: what you would see if the hypothesis is false. If you cannot state it,
   the hypothesis is not falsifiable yet.
3. Inventory the data: which sources exist for the window, which fields, and what is
   missing. Record the gaps now, not after the query returns nothing.
4. Write the query and run it against a bounded export. Save the query text, the data file
   hash, and the window. If the query is long, split it and record the intermediate counts.
5. Examine every hit. For each, decide: benign with a reason, suspicious with a reason, or
   unknown. Unknown is allowed; it becomes a follow-up question, not a conclusion.
6. If the result is empty, check the pipeline before you believe it. Was the collector
   running? Did the time window have data at all? Query a known-present event as a control.
7. Write the result with three parts: what you found, what you could not see, and what you
   would need to see it. The second and third parts are the deliverable when the first is
   empty.
8. Turn one finding into a detection candidate with a data source and a condition, and hand
   it to session 21's format. A hunt that produces no detection and no gap is a hunt that
   did not finish.
9. Record the time spent and the data volume. Hunting has a cost, and the next person
   deciding whether to run this again needs the number.

## Stretch

Run the same hypothesis against a longer window and compare the hit rate per day. If the
answer changes, the behaviour is time-dependent and the detection window should reflect
that. Write the sentence that explains the difference.

## Traps

> [!WARNING]
> Querying everything for a week and reading the output is fishing, not hunting. Without a
> hypothesis you cannot tell a hit from noise, and you cannot report a negative result
> because you never stated what you were looking for.

> [!WARNING]
> Silence is not absence. An empty result from a collector that stopped, a time window in
> the wrong timezone, or an index that rolled over looks exactly like "no activity". Run a
> control query for an event you know happened.

> [!WARNING]
> Moving the hypothesis to fit the data after the fact turns a hunt into a narrative. If
> the first question was wrong, say so, write the new one, and run it separately — do not
> edit the original.
