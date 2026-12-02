---
day: 9
title: Logging and detection
minutes: 90
type: build
objective: Write three detections for things you actually did in this course.
build: >-
  Take one action from sessions 2–8, find its traces in `auth.log`, the web server log, and auditd,
  then write three Sigma-style rules with the false-positive case you observed in the lab.
done_when:
  - "each rule names its log source, the fields, and the exact event that fires it"
  - "each rule has a false positive you reproduced, and a filter that removes it"
  - "replaying the action makes all three fire and the baseline run makes none"
sources:
  - title: "SigmaHQ — vendor-neutral detection rules"
    url: https://github.com/SigmaHQ/sigma
    kind: primary
  - title: "detection.fyi — searchable Sigma rules"
    url: https://detection.fyi/
    kind: practice
  - title: "Atomic Red Team — generate the telemetry you want to detect"
    url: https://atomicredteam.io/
    kind: practice
---

## Why this matters

You have spent a week making things happen on a host. None of it was visible to a
defender until you look for it in the logs, and that gap — between an action and its
evidence — is the whole of detection work.

The useful output is not "I wrote a rule". It is a rule you have fired on purpose, a
false positive you have reproduced, and a filter that separates them. Anything less is a
guess with YAML syntax.

## The idea

A detection is a claim: *this event, in this log source, with these fields, means that
behaviour — and here is what else looks like it.*

Sigma is a portable way to write that claim. The fields that matter are `logsource`
(which sensor and product), `detection.selection` (the field conditions), `condition`
(how selections combine), and `falsepositives` (your honest list, not a formality).

```yaml
title: New systemd unit file created in /etc/systemd/system
id: 6f1a9c2e-lab-0001
status: experimental
logsource:
  product: linux
  service: auditd
detection:
  selection:
    type: PATH
    name: /etc/systemd/system
    nametype: CREATE
  condition: selection
falsepositives:
  - package installation by the configuration management agent
level: medium
```

The `name` field is a path, so a package upgrade that writes a unit fires it. That is
the false positive you reproduce and then filter: exclude writes whose `exe` is the
package manager, or require the new unit to be started within the same window. The
filter has to come from something you observed, not from imagination.

Three sources, three shapes of evidence. `auth.log` records who authenticated and how.
The web server log records the request line, status, and user agent. `auditd` records
the syscall and the process that made it. An action that touches all three — for
example, a script that logs in over SSH, writes a unit, and calls the app — gives you a
rule per source and a way to correlate them.

## Build

1. Pick one action you actually performed in sessions 2–8: creating a unit, running the
   port checker, forging a JWT, or replaying a web request. Write the action and its
   timestamp range at the top of `detections/README.md`.
2. Confirm telemetry first. On the lab VM, check that `auditd` is running and that your
   rules are loaded with `auditctl -l`; check `auth.log` has entries for your SSH
   sessions; check the web log is writing. No telemetry means no detection, and that
   finding goes in the report.
3. Replay the action in a bounded window and collect the raw lines from all three
   sources. Save them under `evidence/` with the command that produced each file.
4. For each source, write down the exact fields and values that distinguish your action
   from a normal one. If nothing distinguishes them, the detection needs context —
   a count over a window, a sequence, or a rarity baseline.
5. Write rule one against `auth.log`: an authentication event, with the field that
   carries the identity and the field that carries the source. Fire it, then run a
   normal login and confirm it also fires — that is your false positive.
6. Write rule two against the web log: the request pattern or status-code sequence,
   with the field that carries the actor. Use a lab-only user agent or path so you can
   demonstrate the FP and the filter honestly.
7. Write rule three against `auditd`: a `PATH` or `SYSCALL` event with the key you set,
   the `exe`, and the `comm`. This is the rule that catches the action even when the
   attacker avoids the shell.
8. For each rule, reproduce the false positive deliberately, record the raw event, then
   add the filter. Re-run both cases: malicious fires, benign does not. Save the two
   result sets.
9. Run the baseline: no action, thirty minutes of normal lab activity. All three rules
   must stay silent. If one fires, the filter is wrong and you have found it before a
   client did.

## Stretch

Correlate two of the rules into one detection: SSH login followed by a unit write within
five minutes, same user. Then measure how often that sequence happens benignly in your
lab over a day. The number you get is the argument for or against shipping the
correlation instead of the two separate rules.

## Traps

> [!WARNING]
> Detecting your tool instead of the behaviour is the classic brittle rule — a user
> agent, a source port, a filename you chose. The next person changes one string and the
> rule is blind. Detect the effect on the system, and use tool artifacts only as
> supporting context.

> [!WARNING]
> A rule with no baseline has an unknown false-positive rate, and a rule that fires on
> every package install will be muted within a week. Reproduce the benign case in the
> lab before you claim the rule works.

> [!WARNING]
> `auditd` rules added with `auditctl` vanish on reboot, and a service that is not
> running produces silence that looks like "no activity". Check `auditctl -l` and the
> service state, and persist rules under `/etc/audit/rules.d/`.
