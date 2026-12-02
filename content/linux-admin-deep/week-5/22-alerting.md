---
day: 22
title: Alerts that deserve a page
minutes: 90
type: build
objective: Define two alerts with thresholds, windows, and a runbook link, then test them with synthetic data.
build: 'Write two alert rules: disk above 90% for 10 minutes, and a unit down for 2 minutes. Feed synthetic samples and prove fire and no-fire cases.'
done_when:
- each rule names the signal, threshold, window, and response
- a benign spike does not fire and a sustained breach does
- the runbook link resolves to a real section
sources:
- title: NIST SP 800-123 — server security
  url: https://csrc.nist.gov/pubs/sp/800/123/final
  kind: primary
- title: Brendan Gregg — Linux performance
  url: https://www.brendangregg.com/linuxperf.html
  kind: practice
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
---

## Why this matters

An alert that fires on every transient spike trains the on-call to ignore alerts,
and that is how a real outage gets missed. An alert with no runbook and no owner
is a notification, not an alert. The work is deciding what deserves a page: a
signal, a threshold, a window long enough to exclude noise, and a first action
someone can take at 03:00 without thinking.

## The idea

A rule is a decision over time, not over a single sample. The threshold says what
"bad" means, the window says how long it must stay bad, and the response says
what the human does. `for: 10m` means the condition must hold across the whole
window, so one sample above the line never pages. The flip side is that missing
data does not satisfy the condition, so a dead exporter is silently "healthy"
unless you add a separate no-data alert.

Hysteresis stops flapping: fire at 90%, clear at 85%, so a value oscillating
around the threshold does not produce a page every minute. Severity separates
"wake someone" from "look tomorrow".

```yaml
- name: disk_full
  expr: node_filesystem_used_ratio > 0.90
  for: 10m
  severity: page
  runbook: ops/runbooks/disk.md#recover
- name: unit_down
  expr: systemd_unit_active == 0
  for: 2m
  severity: page
  runbook: ops/runbooks/service.md#restart
```

The runbook link must resolve to a section that exists, because a link to a page
that no longer has that heading is the same as no link.

## Build

1. Write two rules in `ops/alerts.yaml`: disk used ratio above 0.90 for 10
   minutes, and a named unit inactive for 2 minutes. Include severity, owner, and
   a runbook anchor for each.
2. Write `ops/runbooks/disk.md` and `ops/runbooks/service.md` with the matching
   headings and the first three commands for each response.
3. Write a small evaluator — a few lines of Python is enough — that takes a
   timestamped series and returns fire or no-fire using the window.
4. Feed a benign spike: one sample at 95% for one minute, then back to 70%. The
   rule must not fire.
5. Feed a sustained breach: 15 minutes above 90%. The rule must fire once, not
   once per sample.
6. Feed a series with a gap and show that the disk rule does not fire while the
   data is missing. Add a no-data rule and show it does.
7. Write `ops/alerting.md` with both rules, the four series, and the output of
   each evaluation.

## Stretch

Add hysteresis by requiring a clear threshold at 85% and show a value hovering at
90% producing exactly one fire-and-clear pair instead of ten.

## Traps

> [!WARNING]
> A rule with `for: 0` or a single-sample threshold is a pager for normal
> variance. Backups, log rotation, and package installs all spike disk and CPU;
> require a sustained window and record why the window is that length.

> [!WARNING]
> Alerting on `df`'s `Use%` overstates fullness on file systems with reserved
> blocks, so a 90% rule fires when usable space is already exhausted, or worse,
> does not fire when it is. Alert on `used / (used + available)` and say which
> formula the rule uses.
