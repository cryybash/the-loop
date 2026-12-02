---
day: 21
title: Monitoring a host
minutes: 90
type: build
objective: Collect the five signals that explain a slow host without installing a platform.
build: Write a collector for load, CPU, memory, disk, and the listening sockets. Emit one line per sample and store a short history. Read it during a synthetic load.
done_when:
- the collector reports all five signals with timestamps
- the synthetic load is visible in at least two signals
- the storage is bounded and old samples rotate
sources:
- title: Brendan Gregg — Linux performance
  url: https://www.brendangregg.com/linuxperf.html
  kind: practice
- title: Kernel documentation
  url: https://www.kernel.org/doc/html/latest/
  kind: primary
- title: Linux Journey
  url: https://linuxjourney.com/
  kind: practice
---

## Why this matters

You do not need Prometheus to answer "why is this host slow". Five numbers,
sampled on a fixed interval and kept for a short while, explain most incidents:
load, CPU, memory, disk, and what is listening. The value is in the sampling
discipline — same interval, same fields, timestamps — because a one-off `top`
during a spike tells you almost nothing, and a history tells you when it started.

## The idea

Each signal answers a different question. Load average counts runnable *and*
uninterruptible tasks, so it rises for a stuck disk as readily as for a busy CPU.
CPU time needs a delta between two samples, not an instant. Memory has three
numbers that matter: total, available, and swap in use. Disk needs both blocks
and inodes. Listening sockets show what the host is offering, which is not the
same as what the firewall allows.

A collector is a loop with a format. One line per sample, UTC timestamps, fixed
field order, and a bounded store so the collector cannot become the incident.

```bash
while :; do
  printf '%s load=%s mem_avail_kb=%s disk_pct=%s socks=%s\n' \
    "$(date -u +%FT%TZ)" \
    "$(cut -d' ' -f1-3 /proc/loadavg)" \
    "$(awk '/MemAvailable/{print $2}' /proc/meminfo)" \
    "$(df -P / | awk 'NR==2{gsub("%","",$5); print $5}')" \
    "$(ss -H -tuln | wc -l)"
  sleep 60
done >> /var/log/lab-metrics.log
```

That is enough to correlate a report of "slow at 14:05" with a rising load and a
flat CPU, which points at I/O rather than compute.

## Build

1. Write `collect.sh` that prints one line with a timestamp and five fields:
   load, CPU busy percent, memory available, root disk percent plus inode
   percent, and the count of listening TCP sockets.
2. Make CPU busy a delta between two `/proc/stat` reads one second apart, not a
   single read.
3. Write to a file under `/var/log` and cap the file at a fixed number of lines by
   rotating or trimming each cycle. State the cap in the script.
4. Run it for a few minutes on an idle host and record a baseline.
5. Start a synthetic load — CPU in one test, disk writes in another — and show the
   change in at least two signals. Record both windows.
6. Read the history during the load and identify which signal moved first.
7. Write `ops/monitoring.md` with the collector, the baseline, the load window,
   and one paragraph on what the two signals together rule out.

## Stretch

Add a check that the collector itself is fresh: a separate command that fails if
the last line is older than three intervals. Explain why a dead collector that
looks healthy is worse than no collector.

## Traps

> [!WARNING]
> The `free` column in `free -m` excludes reclaimable page cache, so a healthy
> host with a warm cache looks nearly out of memory. Use `available`, and treat
> `MemAvailable` from `/proc/meminfo` as the number that answers "can a new
> process allocate".

> [!WARNING]
> A collector that appends every minute to one file fills the disk it is
> supposed to be watching. Bound the file, rotate it, and put it on a file system
> whose growth you are also monitoring, or the first alert you get will be about
> the collector.
