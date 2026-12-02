---
day: 28
title: Performance triage
minutes: 90
type: build
objective: Find a bottleneck with measurement, not guessing, and write the evidence chain.
build: Reproduce a CPU, memory, or I/O bottleneck in a VM. Measure with vmstat, iostat, pidstat, or perf, form one hypothesis, change one thing, and measure again.
done_when:
- the report starts with a symptom and a measurement
- only one variable changes between the two measurements
- the conclusion names the evidence and its limit
sources:
- title: Brendan Gregg — Linux performance
  url: https://www.brendangregg.com/linuxperf.html
  kind: practice
- title: Kernel documentation
  url: https://www.kernel.org/doc/html/latest/
  kind: primary
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
---

## Why this matters

Performance work fails when it starts with a theory. Someone "knows" it is the
database, adds an index, and the latency does not move — because the bottleneck
was I/O on the log device or CPU steal on the hypervisor. Triage is a loop:
measure the symptom, name one hypothesis, change exactly one thing, measure
again. The written record of that loop is what makes the conclusion defensible
and what stops you repeating it next month.

## The idea

Start from the symptom as a user experiences it: a request takes four seconds, a
backup misses its window, a login hangs. Then measure the resource that could
produce it, not the resource you suspect. The USE method gives a checklist per
resource — utilization, saturation, errors — and that vocabulary keeps you from
staring at CPU when the disk queue is the problem.

Each tool measures a layer. `vmstat` shows runnable and blocked tasks plus swap
activity. `iostat -xz` shows per-device queue depth, await, and utilization.
`pidstat` attributes CPU and I/O to a process. `perf` samples where the cycles go.
An average across a minute can hide a four-second stall, so choose the interval
to match the symptom.

```bash
vmstat 1 5
iostat -xz 1 3
pidstat -dru 1 5
```

The conclusion format is fixed: symptom, measurement, hypothesis, the one change,
the second measurement, and the limit of the evidence. "The disk was slow" is not
a conclusion; "`%util` was saturated and `await` rose from 2 ms to 40 ms while
reads stayed constant; after moving the log to a separate device, await fell to
3 ms; this shows the log device was the constraint, but I did not test write
amplification" is.

## Build

1. Pick one bottleneck to reproduce: a CPU-bound loop, a memory-hungry process, or
   random I/O on a loop device with a small queue.
2. Write the symptom down as a number before you start: how long the operation
   takes, or how far behind the schedule it runs.
3. Capture a baseline with `vmstat`, `iostat -xz`, and `pidstat` at an interval
   that matches the symptom. Save the raw output.
4. Form one hypothesis and write it down with the evidence that would confirm or
   refute it.
5. Change one variable — a cgroup quota, an `ionice` class, a block size, a
   process priority — and nothing else.
6. Measure again with the same commands, same interval, same duration. Compare.
7. Write `ops/performance.md` with both measurement windows, the hypothesis, the
   single change, and a conclusion that names what the evidence does not prove.

## Stretch

Repeat the I/O test with a larger block size and show that the same throughput
produces different IOPS and a different `await`. Explain why a single number
cannot characterise the device.

## Traps

> [!WARNING]
> Changing two things between measurements — a quota and a block size, or a
> config and a kernel parameter — leaves you unable to attribute the difference.
> Change one variable, and if you must change a second, start the measurement loop
> over from a new baseline.

> [!WARNING]
> Averages and long intervals hide the stall you are chasing, and `%util` is
> close to meaningless on NVMe and many RAID arrays because it counts busy time
> for a device that serves many requests in parallel. Match the interval to the
> symptom and corroborate with latency and queue depth.
