---
day: 9
title: Timeline, findings, and evidence handling
minutes: 75
type: build
objective: Assemble a UTC timeline and a findings section where every claim cites an evidence record.
done_when:
  - "`case/timeline.csv` has at least 12 rows sorted by UTC, each with a source and an evidence id"
  - every finding in `case/report.md` cites an evidence id that exists in `case/evidence.csv`
  - one unsupported finding is removed or downgraded to a hypothesis, with the reason recorded
sources:
  - title: NIST SP 800-86 — Guide to Integrating Forensic Techniques into Incident Response
    url: https://csrc.nist.gov/pubs/sp/800/86/final
    kind: primary
  - title: OASIS — STIX 2.1 specification
    url: https://docs.oasis-open.org/cti/stix/v2.1/os/stix-v2.1-os.html
    kind: primary
  - title: The DFIR Report — public intrusion case studies
    url: https://thedfirreport.com/
    kind: practice
---

## Why this matters

A timeline is how an investigator turns a pile of events into a story with
order, gaps, and causes. A report is how that story becomes a decision someone
else can act on. Both fail in the same way: a confident sentence that cannot be
traced back to an artefact. The fix is mechanical, and it is the difference
between an incident report and an anecdote.

## The idea

Separate three things in every sentence:

- **Observation** — what a source records. "Process 4412 wrote `a.sh` at 09:14Z."
- **Inference** — what you conclude. "The shell was used to stage the file."
- **Hypothesis** — what you cannot yet test. "The operator intended to run it."

A finding is an inference with evidence and a confidence. It is not a summary of
everything you read. Each finding gets an id (`F1`), the evidence ids that support
it, what would falsify it, and a confidence of low, medium, or high.

The evidence register is the backbone. One row per artefact: id, description,
source, SHA-256 where applicable, collected at in UTC, method, storage location,
and handler id. A hash proves integrity, not truth; a log can be wrong and still
hash correctly. STIX 2.1 is the standard vocabulary if you need to exchange
indicators with another team, but a CSV register is enough for a local case.

Time is the other backbone. Convert every source to UTC, keep the original
offset, and flag skew rather than silently correcting it. A duplicated event seen
by two sensors is one event with two observations; do not double-count it in a
frequency claim.

## Build

1. Create `case/` from days 2, 7, and 6: normalised logs, beacon frames, and the
   deleted-file recovery. Add `+02:00` and `-05:00` events.
2. Put them in `case/events.csv` with `ts_raw`, `source`, `host`, `event`,
   `detail`; include one duplicate and one event with a two-minute clock skew.
3. Normalise to `case/timeline.csv`: `ts_utc`, `source`, `host`, `event`,
   `detail`, `evidence_id`, sorted ascending. Represent the duplicate one way and
   explain the choice.
4. Create `case/evidence.csv` with at least six items. Hash the files you
   actually have and verify each hash with `sha256sum -c`.
5. Write `case/report.md`: summary, scope, timeline, findings `F1`–`F3`, gaps, and
   recommendations. Every finding cites evidence and states confidence.
6. Write one finding you cannot support, then remove or downgrade it to a
   hypothesis. Record the reason in `case/review.md`.
7. Ask a peer to pick two findings and reproduce them from the evidence register
   alone. Fix whatever they cannot follow.

## Stretch

Write a five-sentence executive summary with no tool names or jargon, supported
only by findings and still explicit about what is unknown.

## Traps

> [!WARNING]
> Sequence is not causation. A login at 09:14 followed by a file write at 09:15
> is an ordering, not proof that the login wrote the file. State the mechanism
> that connects them, or present them as two observations.

> [!WARNING]
> "The attacker" is a conclusion about identity that most evidence does not
> support. A process, an account, or an IP address is what you observed. Use
> those words until you have evidence of a person, and say explicitly when the
> actor is unknown.
