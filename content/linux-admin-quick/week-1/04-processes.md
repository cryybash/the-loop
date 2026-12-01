---
day: 4
title: Processes and signals
minutes: 75
type: build
objective: Trace a process to its parent, stop it with a signal, and explain the exit status.
cold_open: 1
done_when:
  - "`ops/proc-report.md` records the PID, PPID, state, and command of the process you started"
  - the process is gone after SIGTERM and `kill -0 <pid>` exits non-zero
  - the report explains why a shell `wait` reports 143 rather than 0
sources:
  - title: man7 — proc(5)
    url: https://man7.org/linux/man-pages/man5/proc.5.html
    kind: primary
  - title: man7 — signal(7)
    url: https://man7.org/linux/man-pages/man7/signal.7.html
    kind: primary
  - title: Linux Journey — processes
    url: https://linuxjourney.com/lesson/monitor-processes-ps-command
    kind: practice
---

## Why this matters

"The service is running" is a claim about a process, not about a name in a config
file. Before you restart anything, you should know which PID is serving traffic,
who its parent is, whether it is sleeping or stuck, and whether it handles SIGTERM
cleanly. Restarting the wrong process, or sending SIGKILL to something that needed
to flush, turns a small incident into data loss.

## The idea

A process is a running program with a PID, a parent PID, an owner, a state, and a
set of open file descriptors. `/proc/<pid>/` exposes all of it as files. Signals
are asynchronous notifications: `SIGTERM` asks the program to exit, `SIGKILL`
cannot be caught, and `SIGHUP` traditionally means "reload". A well-behaved
service handles SIGTERM, stops accepting work, finishes in-flight requests, and
exits 0. A shell reports a child killed by signal *n* as `128 + n`, so SIGTERM
(15) becomes 143.

```bash
sleep 300 &                 # start in the background
pid=$!
ps -o pid,ppid,stat,cmd -p "$pid"
grep -E 'State|PPid' "/proc/$pid/status"
kill -TERM "$pid"
wait "$pid"                 # status 143 if the shell saw the signal
```

`ps aux` is a snapshot; `top` is a sampler. For one process, `/proc` is the
source. State `S` is sleeping, `R` is runnable, `D` is uninterruptible I/O wait,
`Z` is a zombie waiting for its parent to reap it.

## Build

1. Start `sleep 300` in the background and capture its PID with `$!`.
2. Write `ops/proc-report.md` with the PID, PPID, state, owner, and full command
   from `ps` and `/proc`. Name the parent process.
3. Send `SIGTERM`. Prove it is gone with `kill -0` and record the exit status from
   `wait`.
4. Start another `sleep 300`, send `SIGKILL`, and record the difference in how the
   shell reports the status.
5. Find the process listening on a port you own with `ss -tulpn` (or
   `ss -tulpn | grep <port>`) and add its PID and unit to the report.

Do not kill processes you did not start and cannot name. If `ss` shows a service
you need, record it and move on.

## Stretch

Start a process with `nice -n 10 sleep 300`, read its nice value from `/proc`, and
explain when the scheduler will prefer another runnable task. Then find a zombie
with `ps -eo pid,ppid,stat,cmd | awk '$3 ~ /Z/'` and explain why killing the
zombie is not the fix.

## Traps

> [!WARNING]
> `kill` with no signal sends SIGTERM, but many init scripts and supervisors send
> it to a process group. Signalling only the parent can leave children running.

> [!WARNING]
> `SIGKILL` cannot be caught, so a database or log writer gets no chance to flush.
> Use it only after SIGTERM and a bounded wait.

> [!WARNING]
> A high load average can come from `D`-state I/O wait. More CPU will not fix it.
> Check `ps -eo stat,pid,cmd` before you resize anything.
