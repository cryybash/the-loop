---
day: 38
title: Incident command and postmortems
minutes: 90
type: build
objective: Run a small incident with a timeline and a blameless postmortem.
done_when:
- the timeline is reconstructed from records, not memory
- contributing factors are systemic, not a single person's error
- every action has an owner and a date
sources:
- title: Google SRE Book — postmortem culture
  url: https://sre.google/sre-book/postmortem-culture/
  kind: primary
- title: PagerDuty — incident response documentation
  url: https://response.pagerduty.com/
  kind: primary
- title: Google SRE Workbook
  url: https://sre.google/workbook/table-of-contents/
  kind: primary
---

## Why this matters

During an incident nobody thinks clearly, and afterwards everyone remembers
differently. The two artefacts that fix this are a timeline built from records and a
postmortem that looks at systems instead of people. Neither is bureaucracy: the
timeline is how you find the change that actually caused the outage, and the
blameless framing is how you get the next engineer to report the mistake quickly.

## The idea

Roles, even in a small incident. The **incident commander** decides and delegates but
does not debug. The **scribe** writes timestamps as they happen. The **communicator**
tells users what is broken and when the next update will be. One person can hold two
roles if the incident is small, but not the commander and the debugger: the person
with their hands in the logs stops seeing the whole system.

The timeline comes from records — alerts, deploy logs, chat, request logs — not from
memory. "Around 14:10" is not a timestamp, and the order of events is usually the
thing that reveals the cause.

A blameless postmortem separates the person from the mechanism. "The deploy
succeeded without a health gate, and the migration was not backward compatible" is
systemic and fixable. "Sam deployed a bad migration" ends the analysis at the first
cause and teaches nobody. Contributing factors, plural: the missing gate, the
unreviewed migration, the alert that watched the wrong signal.

## Build

1. Run a simulated outage — break the service in a scratch environment, or use one
   drill from the previous session as the incident.
2. Assign an incident commander and a scribe, and announce the roles in the channel.
   The commander coordinates, the scribe records; neither debugs alone.
3. Keep a timestamped log as it happens: detection, acknowledgement, hypotheses,
   actions, user-visible changes, resolution. Include who did what.
4. Communicate on a schedule — first update within ten minutes, then at a stated
   interval. Write the exact user-facing wording once.
5. After resolution, reconstruct the timeline from logs and chat only. Reconcile it
   with the scribe's notes and note every discrepancy.
6. Write the postmortem: impact (who, how long, how many requests), timeline,
   contributing factors, what went well, and actions.
7. Make every action systemic, owned, and dated. No "be more careful"; no action
   without a name.
8. Review the postmortem with someone who was not in the incident and fix anything
   they cannot follow.

## Stretch

Run the same scenario with the commander also debugging, and compare the timeline
quality and the time to resolution with the first run. Then write the rule you would
put in the runbook about role separation for small teams.

## Traps

> [!WARNING]
> A postmortem that names a person as the root cause stops the investigation at the
> first convenient answer. Name the mechanism and the missing guard instead.

> [!WARNING]
> Actions without an owner and a date never happen; the same incident recurs with
> the same list. Assign a person and a deadline to every action, even small ones.

> [!WARNING]
> A timeline written from memory after the fact reorders events to fit the story you
> already believe. Build it from logs and chat, and mark anything unverified.
