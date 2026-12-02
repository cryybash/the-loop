---
day: 7
title: Lateral movement
minutes: 75
type: build
objective: Move between two lab hosts with lab-issued credentials and reconstruct the movement from logs.
done_when:
  - "`red/07-lateral/timeline.md` has five ordered events, each with host, log source, and the field that proves the event"
  - a detection query returns the two lateral events and not the baseline administrator logon
  - one proposed pivot is rejected in writing because the target is outside the authorised lab segment
sources:
  - title: MITRE ATT&CK — Remote Services
    url: https://attack.mitre.org/techniques/T1021/
    kind: primary
  - title: SigmaHQ — detection rule repository
    url: https://github.com/SigmaHQ/sigma
    kind: practice
  - title: TryHackMe — lateral movement and Windows logging rooms
    url: https://tryhackme.com/
    kind: practice
---

## Why this matters

A single compromised workstation is rarely the goal. The value is what it can
reach: file shares, management interfaces, and the accounts that administer them.
Lateral movement is the bridge, and remote logons leave records on both ends. Make
the movement and the record, then explain the difference from normal admin work.

## The idea

Lateral movement uses access on one host to obtain access on another. The mechanisms
are ordinary: SMB, WinRM, RDP, SSH, scheduled tasks, and management tools.
Credentials can be a password, a hash, or a Kerberos ticket. A pivot is a host used
to reach a further segment.

The logs are specific. On Windows Security logs, 4624 records a logon and the
`LogonType` field distinguishes network (3) from remote interactive (10). 4648
records explicit credentials, 4672 records special privileges assigned, and 4688
records process creation. Sysmon adds process and network events. On Linux, sshd
`Accepted` lines, sudo, and auditd carry the same story.

None of those events is malicious on its own. An administrator jumping from a jump
box to a server produces 4624 type 3 followed by 4672 every day. Detection is about
the pair, the source, the account, and the baseline: a new source-destination pair
or a burst of hosts in five minutes is more interesting than the event.

```kusto
SecurityEvent
| where EventID in (4624, 4672)
| summarize logons = countif(EventID == 4624),
            priv   = countif(EventID == 4672)
          by Account, Computer, bin(TimeGenerated, 5m)
| where logons > 0 and priv > 0
```

Run this against your lab baseline first, in Sentinel or your lab SIEM's query language. If it fires on the baseline, tighten the account or source condition before you call it a detection.

## Build

1. Use a lab with two hosts and a jump box: a GOAD range, two VMs, or two Linux
   VMs with SSH. Record both hosts and the segment in the engagement dossier.
2. Capture a baseline: one normal administrator logon from the jump box to host B.
   Save the events and note the time.
3. From host A, move to host B with a lab-issued credential over WinRM or SSH.
   Record the exact command, time, source, and account.
4. Collect logs from A, B, and the jump box. Build `timeline.md` with five ordered
   events, each naming the host, the log file, and the field that proves it.
5. Write the detection query. Test it against the baseline and the movement, then
   tune it until it separates them.
6. Add one more event that a defender would see, such as a new service creation or
   a file share access, and explain why it corroborates the logon.
7. Propose a pivot to a third host outside the lab segment and write the rejection: the target, why it is out of scope, and what you would need.
8. Write three defender actions: tiered administration, local admin password rotation, and restricting remote services to management hosts.

## Stretch

Repeat the movement over SMB instead of WinRM and compare the event sets. Explain
which log source gives the earliest reliable signal for each path.

## Traps

> [!WARNING]
> Using a real domain credential, even "just to test", turns a lab exercise into an
> incident. Lab-issued accounts only, and reset them afterwards.

> [!WARNING]
> 4624 type 3 is produced by ordinary file-share access. A detection that alerts on
> the event alone will drown the analyst and miss the pattern.
