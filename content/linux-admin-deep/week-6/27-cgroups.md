---
day: 27
title: cgroups and resource limits
minutes: 90
type: build
objective: Put a process under a memory and CPU limit, hit the limit, and read the evidence.
build: Create a systemd slice or scope with MemoryMax and CPUQuota. Run a workload that exceeds memory and observe the OOM kill or throttling in the journal and cgroup files.
done_when:
- the cgroup path and limits are shown from the process
- the memory event or CPU throttling is visible in the evidence
- the system recovers after the workload is stopped
sources:
- title: Kernel documentation
  url: https://www.kernel.org/doc/html/latest/
  kind: primary
- title: systemd manual
  url: https://www.freedesktop.org/software/systemd/man/latest/
  kind: primary
- title: Brendan Gregg — Linux performance
  url: https://www.brendangregg.com/linuxperf.html
  kind: practice
---

## Why this matters

A service that leaks memory will take the whole host down unless something stops
it, and "it got OOM killed" is a diagnosis, not an explanation. cgroups are where
the kernel enforces the boundary and where it leaves the evidence: which cgroup,
which limit, how much was charged, and which process died. Reading those files is
how you tell a memory leak from a runaway cache, and throttling from a genuinely
slow workload.

## The idea

cgroup v2 has a single hierarchy mounted at `/sys/fs/cgroup`. Controllers
(memory, cpu, io, pids) are enabled per subtree, and systemd builds the tree:
slices group units, scopes wrap processes that were not started by a unit, and
services get their own cgroup. Every process's `/proc/PID/cgroup` names its place
in that tree.

The memory controller charges pages to the cgroup. `memory.current` is what is
charged now; `memory.max` is the ceiling; `memory.events` counts `high`, `max`,
and `oom_kill` occurrences. When reclaim cannot get below `max`, the kernel OOM
killer picks a process *inside that cgroup*, which is why the host survives and
one process does not. The CPU controller throttles through `cpu.max`; `cpu.stat`
counts `nr_throttled` and `throttled_usec`.

```bash
systemd-run --unit=memlab.scope --scope -p MemoryMax=100M -p MemorySwapMax=0 \
  -- python3 -c 'b = bytearray(200 * 1024 * 1024)'
systemctl show memlab.scope -p ControlGroup -p MemoryMax -p CPUQuotaPerSecUSec
cat "/sys/fs/cgroup$(systemctl show -p ControlGroup --value memlab.scope)/memory.events"
```

## Build

1. Create a scope with `MemoryMax=100M` and no swap, running a Python process that
   allocates 200M. Record what happens to the process and what the shell sees.
2. Read `memory.events` in the scope's cgroup and show `oom_kill` incremented.
3. Find the OOM message in `journalctl -k` and identify the cgroup and the process
   the kernel chose.
4. Show the cgroup path and the limit from inside the process itself, via
   `/proc/PID/cgroup` and the `memory.max` file.
5. Create a second scope with `CPUQuota=10%` running a busy loop. Measure wall time
   and read `cpu.stat` for `nr_throttled` and `throttled_usec`.
6. Stop both workloads, confirm the scopes are gone, and show the host is healthy:
   memory back to baseline, no failed units.
7. Write `ops/cgroups.md` with the two limits, the evidence files, and one sentence
   on why the host survived the OOM.

## Stretch

Add `MemoryHigh=64M` alongside `MemoryMax=100M` and show the difference: throttled
reclaim before the kill. Explain why `MemoryHigh` is the better first control for
a cache-heavy service.

## Traps

> [!WARNING]
> Exceeding `MemoryMax` kills a process inside the cgroup, not the cgroup itself.
> With `Restart=always` the service restarts into the same limit and crash-loops,
> which looks like an application bug. Check `memory.events` for `oom_kill` before
> you read the application log.

> [!WARNING]
> `CPUQuota=50%` means half of one CPU; `200%` means two cores. A quota is also
> only enforced for processes in that cgroup, so a service that daemonizes into
> another scope, or a child started by a different unit, is not limited at all.
> Verify with `/proc/PID/cgroup` that the workload is where you think it is.
