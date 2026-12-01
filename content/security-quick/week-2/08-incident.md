---
day: 8
title: Incident basics
minutes: 90
type: build
objective: Take a synthetic alert through triage, containment, and an evidence-backed report.
cold_open: 2
done_when:
  - "`sec/incident-report.md` has a timeline, scope, evidence, containment, and open questions"
  - every timeline entry has a timestamp and a source
  - one containment action is rejected because it would destroy evidence
sources:
  - title: NIST SP 800-61 — incident handling guide
    url: https://csrc.nist.gov/pubs/sp/800/61/r2/final
    kind: primary
  - title: CISA — incident response playbooks
    url: https://www.cisa.gov/resources-tools/resources/federal-government-cybersecurity-incident-and-vulnerability-response-playbooks
    kind: primary
  - title: Blue Team Labs Online
    url: https://blueteamlabs.online/
    kind: practice
---

## Why this matters

An incident is a period when decisions have consequences and information is
incomplete. The job is not to know everything; it is to separate what you observed
from what you inferred, contain the damage, and leave a record someone else can
continue. Panic produces two failures: acting on the wrong host, and destroying the
evidence that would have explained it.

## The idea

The loop is prepare, detect, triage, contain, eradicate, recover, and learn. Triage
answers three questions: is this real, how far did it spread, and what is still
exposed? Containment buys time without destroying evidence. Eradication removes the
cause; recovery restores service and confidence. The report is part of the response,
not paperwork after it.

```text
t=14:02Z  alert: 12 failed logins for svc-web from 3 IPs     [auth log]
t=14:04Z  success from 198.51.100.7 after failures           [auth log]
t=14:06Z  new process from /tmp on web-02                    [process log]
```

Use UTC or label the zone. A timeline without a source is an anecdote. A conclusion
without a confidence level is a guess wearing a suit.

## Build

Use a synthetic scenario or a lab you own. Do not investigate a real third party.

1. Pick an alert from the detection session, or build a small scenario with three
   log sources.
2. Write `sec/incident-report.md` with: summary, impact, timeline, scope, evidence,
   containment, eradication, recovery, and open questions.
3. Write each timeline entry as timestamp, event, source, and confidence.
4. Propose two containment actions. Reject one because it would destroy evidence
   or exceed your authority; explain what you would do instead.
5. Add the first three questions you would ask the system owner.
6. Add a "what would have detected this earlier" section with one concrete change.

Keep the scenario fictional and label it as an exercise. Do not attribute it to a
real person, company, or address.

## Stretch

Run the scenario as a 20-minute tabletop with one other person. Give them only the
alert and the log sources. Compare their timeline with yours and note where the
evidence allowed two readings.

## Traps

> [!WARNING]
> Reimaging a host to "clean it" can erase the only evidence of how the attacker
> got in. Capture volatile data and preserve the disk first when policy allows.

> [!WARNING]
> A single log line is not a timeline. Correlate at least two sources before you
> claim scope.

> [!WARNING]
> Containment that takes down a critical service without authorization can be a
> second incident. Know who can approve the action.
