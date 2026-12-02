---
day: 10
title: ATT&CK and the kill chain
minutes: 60
type: read
objective: Speak the shared vocabulary — map an intrusion to techniques and tactics.
build: >-
  Take a published walkthrough and build a technique matrix: tactic, technique ID, the observable that
  proves it, and the data source. Then map your own lab chain into the same table.
done_when:
  - "every technique has an ID from attack.mitre.org, not a remembered name"
  - "your own chain covers at least six techniques across four tactics"
  - "each row names the log or sensor that would show it"
sources:
  - title: "MITRE ATT&CK — the enterprise matrix"
    url: https://attack.mitre.org/
    kind: primary
  - title: "ATT&CK Navigator — visualise coverage"
    url: https://mitre-attack.github.io/attack-navigator/
    kind: practice
  - title: "The DFIR Report — real intrusions, end to end"
    url: https://www.thedfirreport.com/
    kind: practice
---

## Why this matters

"Credential dumping" means six different things depending on who is talking. ATT&CK
exists so that a red teamer, a SOC analyst, and a report reviewer can name the same
behaviour and check the same coverage. Without it, every conversation restarts at
definitions.

It is also the cheapest way to find your blind spots. A matrix with six techniques marked
looks like a plan. The same matrix next to a real intrusion shows you the four tactics
where you have nothing at all.

## The idea

ATT&CK is a vocabulary of observed adversary behaviour, organised two ways: by **tactic**
— the goal, such as persistence or credential access — and by **technique** — the method,
identified by a stable ID like `T1053` (Scheduled Task/Job), with sub-techniques like
`T1053.003` (Cron).

The kill chain is a different model: a linear campaign, from reconnaissance to actions on
objective. It is useful for telling a story and for asking where you could have
interrupted. It is not a checklist an intrusion must follow; real campaigns skip, loop,
and run several phases at once. Use the kill chain for narrative, ATT&CK for precision.

```json
{
  "name": "lab-chain",
  "versions": { "attack": "16", "navigator": "5.1" },
  "domain": "enterprise-attack",
  "techniques": [
    { "techniqueID": "T1078", "score": 1 },
    { "techniqueID": "T1053.003", "score": 1 },
    { "techniqueID": "T1059.004", "score": 1 }
  ]
}
```

The layer file is the deliverable because it is checkable: every ID resolves on
attack.mitre.org, and someone else can load it in the Navigator and see the same picture
you do.

## Build

This is a reading session with a written output. Budget an hour and produce one file.

1. Pick a published walkthrough with enough detail to follow — a DFIR Report case or a
   vendor intrusion write-up. Skim it once for the story, then again with a pen.
2. For each distinct behaviour, find the technique page on attack.mitre.org. Copy the ID,
   not the name. If two techniques fit, note both and say which is the better fit.
3. Build `matrix.md` with five columns: tactic, technique ID, technique name, the
   observable in the report, and the data source that would show it. The observable is a
   concrete artifact — a process command line, a file path, an authentication event.
4. Do the same for your own lab chain from sessions 2–8. Use what you actually did: the
   scheduled job you planted, the scan, the forged token, the script. You need at least
   six techniques across four tactics; if you cannot reach that honestly, add a step you
   would have taken and mark it as planned.
5. For every row, name the log or sensor. "Sysmon EID 1" beats "endpoint logs"; `auth.log`
   beats "Linux logs". A row with no data source is a row you cannot detect.
6. Build the Navigator layer from your lab rows and save `lab-chain.json`. Load it and
   check that every ID colours.
7. Write a short paragraph on coverage: which tactic has the most rows, which has none,
   and what that says about where you would look first as a defender.

## Stretch

Add a `comment` to each Navigator entry naming the command or file that produced the
observable, then diff your layer against a public APT group's layer. The interesting
output is not the overlap; it is the technique the group uses that you have no data
source for at all.

## Traps

> [!WARNING]
> Technique names drift and get split into sub-techniques. A remembered name is not an
> ID, and "scheduled tasks" is not a citation. Open attack.mitre.org and copy the ID; if
> you cannot find it, you do not yet know what you saw.

> [!WARNING]
> Mapping your tool to a technique — "I ran nmap, so T1046" — skips the behaviour. The
> row is about what happened on the target, and the same technique can be reached by
> five tools. Map the effect, then name the tool as context.

> [!WARNING]
> A kill chain is a story, not a gate. Intrusions that start with valid credentials skip
> reconnaissance and initial exploitation entirely, and a matrix built as a strict
> sequence will have holes where the attacker simply did not need a step.
