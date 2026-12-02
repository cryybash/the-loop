---
day: 37
title: Reliability drills
minutes: 90
type: build
objective: Inject a failure and prove the service degrades in a documented way.
done_when:
- each drill records hypothesis, observation, and the change made
- an alert fires for the user-visible symptom, not only the cause
- recovery happens inside the stated objective, or the gap is written down
sources:
- title: Google SRE Workbook — postmortem culture
  url: https://sre.google/workbook/postmortem-culture/
  kind: primary
- title: OpenTelemetry documentation
  url: https://opentelemetry.io/docs/
  kind: primary
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
---

## Why this matters

You do not know how the service fails until you break it on purpose. A drill turns a
guess into an observation: kill the worker, fill the disk, add latency to a
dependency, and watch what the user sees, what alerts, and how long recovery takes.
Done with a written hypothesis, it finds the gap between what you believe and what
the system does — before a customer finds it for you.

## The idea

A drill has four parts: a hypothesis, an injection, an observation, and a change.
Write the hypothesis first, in falsifiable terms — "if one of two workers dies, the
remaining worker drains the backlog within five minutes and no job is lost" — because
a drill with no prediction teaches you to rationalise whatever happened.

The injection must be reversible and scoped. Use a feature flag, a proxy that adds
latency, a scratch container that fills a dedicated volume, or a kill signal to a
process you can restart. Write the abort condition before you start: the metric or
message that makes you stop, and who decides.

Alert on the symptom. "Worker process count dropped" is a cause; "jobs are older
than the SLO allows" is the user-visible symptom, and it is the one that should page.
A drill where the cause alert fires and the symptom alert does not is a finding
about your alerting, not a successful drill.

## Build

1. Pick three drills: kill one worker mid-job, fill the data volume to 95%, and add
   300 ms of latency to the database dependency.
2. For each, write the hypothesis, the exact injection command, the expected
   user-visible effect, the expected alert, and the abort condition. One page.
3. Run drill one. Record timestamps from the logs and metrics: injection, first
   error, alert, recovery start, recovery end.
4. Run drill two, then drill three, with the same record-keeping. Between drills,
   confirm the system is back to baseline.
5. For each drill, write what actually happened next to the hypothesis, including
   where they differ.
6. Check the alerts: which fired, how long after the symptom, and whether the
   symptom itself alerted. Fix one alert that fired only on the cause.
7. Make one change per drill finding, and re-run that drill to show the change
   worked. If recovery exceeded the stated objective, write the gap down.
8. Put the three records and the changes in `docs/drills.md`.

## Stretch

Automate one drill as a recurring GameDay job in a staging environment, with the
abort condition encoded as a check. Then decide what has to be true before you would
run the same drill against production.

## Traps

> [!WARNING]
> A drill with no abort condition turns into an incident with no incident commander.
> Write the stop signal and the decision-maker before injection.

> [!WARNING]
> Filling the disk also fills the log volume, so you lose the evidence you need to
> analyse the drill. Cap the fill at a level that leaves room, or ship logs elsewhere
> first.

> [!WARNING]
> An alert that fires on the cause (CPU, process count) while the user-visible
> symptom stays silent means you will page for noise and miss real outages. Test the
> symptom alert explicitly.
