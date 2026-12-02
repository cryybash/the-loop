---
day: 23
title: Host incident response
minutes: 90
type: build
objective: Preserve evidence, contain a compromised lab host, and write the first-hour timeline.
build: 'Run a synthetic compromise in a VM: an unexpected process and a modified file. Capture volatile data, isolate the host, and write a timeline with sources and confidence.'
done_when:
- the timeline cites commands and timestamps, not assumptions
- the containment action preserves the disk and volatile evidence
- the report names one question you could not answer
sources:
- title: NIST SP 800-123 — server security
  url: https://csrc.nist.gov/pubs/sp/800/123/final
  kind: primary
- title: Linux audit documentation
  url: https://github.com/linux-audit/audit-documentation/wiki
  kind: primary
- title: SadServers — Linux troubleshooting
  url: https://sadservers.com/
  kind: practice
---

## Why this matters

The first hour of a host incident decides what you will be able to prove later.
Reboot and the process table, the network connections, and the deleted binary are
gone; kill the process and you lose its memory and its open files. Most responders
destroy evidence by trying to help. The discipline is to capture volatile state
first, contain without wiping, and write a timeline where every line cites a
command and a timestamp rather than a hunch.

## The idea

Order of volatility: registers and memory, then running processes and network
state, then temporary files, then disk. Capture in that order, because each step
is destroyed by the next reboot or by ordinary system activity. On a Linux host the
volatile sources are `/proc`, `ss`, `lsof`, and the audit log; the disk holds
`/var/log`, package state, and file metadata.

Containment is a trade: cutting the network stops exfiltration and also stops your
own access. Prefer a firewall rule that drops everything except your management
path over a shutdown, and prefer a snapshot of the disk before any cleanup.

```bash
date -u; uptime; ps -eo pid,ppid,user,lstart,args --forest
ss -tupn; lsof -p "$PID" 2>/dev/null
readlink /proc/"$PID"/exe; cat /proc/"$PID"/cgroup
sha256sum /etc/passwd /etc/cron.d/* 2>/dev/null
ausearch -m execve -ts recent 2>/dev/null
```

A timeline entry is `time | source command | observation | confidence`. If you
inferred something, say so and mark it low confidence; an honest gap is worth more
than a confident guess.

## Build

1. In a lab VM, create the synthetic compromise: a process started from `/tmp`
   with a plausible name, and a modified file in `/etc` with a changed mtime.
2. Capture volatile state to a directory outside the host or on a mounted
   read-only medium: process tree, sockets, the process's open files, its
   executable path, its cgroup, and the current UTC time.
3. Record file metadata for the modified file — `stat`, hash, and the mtime — and
   find other files changed in the same window.
4. Contain without rebooting: add a default-drop rule that keeps your management
   access, and record the rule you applied and when.
5. Build the timeline from the captured data only. Cite the command that produced
   each line.
6. Write a short report: what you know, what you infer, the containment action,
   and at least one question you could not answer with the evidence you have.
7. Save everything to `ops/incident.md` with the raw captures alongside.

## Stretch

Add an auditd rule for `execve` and file writes under `/etc`, trigger the
synthetic compromise again, and show that `ausearch` gives you the event with a
PID and a timestamp that your timeline can cite.

## Traps

> [!WARNING]
> Rebooting "to clear it" destroys the process table, network state, and any
> deleted-but-running binary, which is often the only copy of the malware. Capture
> first, snapshot the disk if you can, and reboot only as a deliberate last
> containment step that you record.

> [!WARNING]
> `ps` shows the argv the process chose, and an attacker can name a process
> `[kworker/0:1]` to blend in. Corroborate with `/proc/PID/exe`, `/proc/PID/maps`,
> and the cgroup, and treat the command name alone as weak evidence.
