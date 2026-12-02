---
day: 10
title: Capstone — lab incident report
minutes: 120
type: project
objective: Produce an evidence-backed incident report for a synthetic lab intrusion that a peer can replay.
done_when:
  - the report has summary, scope, UTC timeline, findings with evidence ids, containment and recovery, detection recommendation, and gaps
  - every factual claim maps to a timeline row or an evidence id, and unsupported statements are labelled as gaps or hypotheses
  - a peer reproduces two findings from the appendix commands against the stored artefacts
sources:
  - title: NIST SP 800-61 — Computer Security Incident Handling Guide
    url: https://csrc.nist.gov/pubs/sp/800/61/r2/final
    kind: primary
  - title: NIST SP 800-86 — Guide to Integrating Forensic Techniques into Incident Response
    url: https://csrc.nist.gov/pubs/sp/800/86/final
    kind: primary
  - title: The DFIR Report — public intrusion case studies
    url: https://thedfirreport.com/
    kind: practice
---

## Why this matters

This is the artefact you show someone: not a certificate, not a screenshot of a
dashboard, but a report that says what happened, how you know, what you did, and
what remains unknown. It is also the document that gets challenged. A reviewer
will pull one finding, ask for the evidence, and decide whether to trust the rest.
The capstone is a test of that chain, not of your prose.

## The idea

A report is an argument with a fixed shape:

1. **Summary** — five sentences: what happened, when, which entities, current
   status, and the main uncertainty.
2. **Scope** — what was examined, what was not, and the time window. Scope is a
   promise; keep it.
3. **Timeline** — UTC, source, evidence id, one event per row. No interpretation
   in this table.
4. **Findings** — `F1`…`Fn`, each with evidence, confidence, and a falsifier.
5. **Containment and recovery** — what was done, when, by which role, and what
   was verified afterwards.
6. **Detection recommendation** — the rule or telemetry gap that would catch this
   earlier, with its expected false positives.
7. **Gaps** — what you could not determine and what access would change that.

The discipline is simple and unforgiving: if a sentence asserts a fact, it
carries a citation to a timeline row or evidence id. If it asserts intent,
identity, or cause, it is a hypothesis until proven, and it is labelled. A report
with honest gaps is more useful than one with invented closure.

## Build

1. Use the `case/` directory built across earlier days: logs, a synthetic PCAP, a
   disk image, a volatile manifest, a timeline, and an evidence register.
   Regenerate a missing piece from its session; do not fabricate output.
2. Write the scenario: `lab-web-01` shows failed logins, then a success from
   `198.51.100.77`, a shell, and a 60-second beacon; a deleted script is recovered.
3. Build the final `case/timeline.csv` with 15+ rows: authentication events, the
   process start, the first beacon, containment, and the recovery check. Use UTC.
4. Write `case/incident-report.md` using the seven sections. Aim for four to six
   pages. Put the timeline and evidence register in appendices, not in the body.
5. Write three findings. At least one must be about detection or logging rather
   than the attacker, for example: "the beacon was invisible because egress DNS
   logging was off." Cite the evidence for that gap.
6. Add an appendix with commands that reproduce two findings, tested from a clean
   shell.
7. Run the claim check: match every factual sentence to a timeline row or evidence
   id, then delete or relabel anything unmatched.
8. Get one peer review. Add the question you could not answer to gaps.

## Stretch

Write a one-page version for a non-technical decision maker with the same evidence
discipline: no unsupported cause or actor, and a clear statement of residual risk.
Then write your recommended detection as a Sigma rule.

## Traps

> [!WARNING]
> The pressure to write a complete story produces invented details: a timestamp
> rounded to the minute, a "likely" initial access vector, a username that was
> never in the logs. Every one of those becomes a false fact in someone else's
> decision. Leave the gap visible.

> [!WARNING]
> Raw evidence can contain personal data even in a lab if you copied real logs by
> accident. Cite evidence ids and pseudonymous lab entities; keep raw artefacts
> local, access-controlled, and out of any portfolio or pastebin.
