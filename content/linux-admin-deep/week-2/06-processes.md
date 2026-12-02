---
day: 6
title: Processes, scheduling, and cgroups
minutes: 90
type: build
objective: Trace a process tree, change its scheduling class, and show the cgroup that contains it.
build: Start a CPU-bound process, inspect its /proc entry and cgroup, renice it, and run it under a systemd scope with a CPU quota. Measure the effect with time or pidstat.
done_when:
- the report shows PID, PPID, state, nice value, and cgroup path
- the scoped process is limited by the CPU quota and the measurement shows it
- SIGTERM stops it and the parent reaps it without a zombie
sources:
- title: Kernel documentation
  url: https://www.kernel.org/doc/html/latest/
  kind: primary
- title: systemd manual
  url: https://www.freedesktop.org/software/systemd/man/latest/
  kind: primary
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
---

## Why this matters

When a host is slow, "which process" is the first question and "what is limiting
it" is the second. `top` answers neither well: it shows a snapshot, hides the
cgroup, and does not tell you whether the process is starved of CPU or merely
being polite. Being able to read `/proc`, name the cgroup a process lives in, and
put a hard ceiling on one workload is the difference between a controlled
experiment and a guess.

## The idea

A process is a task with a PID, a parent, a state, and an address space. Its
`/proc/<pid>` directory is the kernel's view of it: `status` has the state and
credentials, `stat` has the parent and flags, `cmdline` has the argv, and
`cgroup` names the control group it belongs to. Under cgroup v2 there is one
hierarchy, mounted at `/sys/fs/cgroup`, and systemd owns the tree.

Scheduling has two knobs. `nice` is a relative weight in the CFS scheduler: it
changes who wins when there is contention, and does nothing on an idle host.
`CPUQuota` in systemd is a hard ceiling implemented as `cpu.max` in the cgroup,
which throttles regardless of load.

```bash
ps -o pid,ppid,stat,ni,comm -p "$PID"
cat /proc/"$PID"/cgroup
systemd-run --scope --unit=cpu-lab.scope -p CPUQuota=20% \
  -- bash -c 'while :; do :; done'
```

`systemd-run --scope` creates a transient unit and puts the command in it, so the
quota applies to the process and anything it forks. That is why the scope, not
`nice`, is how you prove the limit.

## Build

1. Start a CPU-bound process in the background and record its PID, parent, state,
   and nice value from `/proc` and `ps`.
2. Print its cgroup path. Identify the slice and scope names in the path.
3. `renice` it to 19 and re-read the nice value. Note that this needs privilege
   only to go the other way.
4. Run the same workload under `systemd-run --scope` with `CPUQuota=20%`.
5. Measure both runs with `time` or `pidstat -p PID 1 10`. Compare wall time and
   CPU time; the quota run should take longer in wall time while using less CPU.
6. Send `SIGTERM`, confirm the process is gone, and check with `ps -o
   stat,pid,ppid` that no zombie remains and that the parent reaped it.
7. Write `ops/processes.md` with the table, the two measurements, and one
   sentence on why the quota and the nice value are not interchangeable.

## Stretch

Add `MemoryMax=64M` to the scope and run a workload that allocates past it.
Record where the kill appears (`journalctl -k`) and which process the kernel
chose. Explain why the OOM killer picked that one.

## Traps

> [!WARNING]
> `nice` is not a limit. On an idle host a nice 19 process still gets a full
> core, so "I reniced it and nothing changed" usually means there was no
> contention to arbitrate. Use `CPUQuota` when you need a ceiling and `nice` when
> you need priority.

> [!WARNING]
> A background job started from your shell stays in your session's scope, not in
> a new one. Wrapping only the inner command, or starting the workload first and
> moving it afterwards, gives you a quota that governs the wrong cgroup. Start
> the process *inside* `systemd-run --scope` and verify `cat /proc/PID/cgroup`
> names the transient unit.
