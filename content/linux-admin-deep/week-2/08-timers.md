---
day: 8
title: Timers and scheduled work
minutes: 90
type: build
objective: Replace a cron job with a timer that catches up after downtime and does not stampede.
build: Create a oneshot service and a timer with OnCalendar and Persistent=true, add RandomizedDelaySec, and verify the next run with systemctl list-timers. Simulate downtime and show the catch-up run.
done_when:
- the timer is enabled and list-timers shows the next and last run
- Persistent=true produces a catch-up run after the VM was off
- the randomized delay is visible in the timer properties
sources:
- title: systemd manual
  url: https://www.freedesktop.org/software/systemd/man/latest/
  kind: primary
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Arch Wiki
  url: https://wiki.archlinux.org/
  kind: practice
---

## Why this matters

Cron runs on wall-clock time and has no memory: miss a window because the VM was
off and the job simply does not happen, with no record and no retry. Timers put
the schedule under the same manager that runs the work, so the last run, the next
run, and the exit status sit in one place. On a fleet, a timer with a randomised
delay also stops fifty hosts from hitting the same backup server at 02:00.

## The idea

A timer is a unit that activates another unit, normally a service with the same
name: `backup.timer` activates `backup.service`. The service should be
`Type=oneshot`, because the timer's job is to start it and walk away, not to
supervise it.

`OnCalendar=` is realtime, expressed in the system's local time zone.
`OnUnitActiveSec=` and `OnBootSec=` are monotonic, relative to events rather than
the clock. `Persistent=true` makes an `OnCalendar=` timer remember the last
trigger in `/var/lib/systemd/timers` and fire once on the next boot if a window
was missed. `RandomizedDelaySec=` spreads triggers across a window.
`AccuracySec=` is the slack systemd may take to batch wakeups and defaults to one
minute.

```bash
systemd-analyze calendar '*-*-* 03:30:00' --iterations=3
systemctl enable --now backup.timer
systemctl list-timers --all
systemctl show backup.timer -p NextElapseUSecRealtime -p Persistent -p RandomizedDelaySec
```

A timer does not stack runs: if the service is still active when the next trigger
arrives, the trigger is skipped rather than queued.

## Build

1. Write `backup.service` as `Type=oneshot` running a short script that appends a
   timestamped line to `/var/log/lab-backup.log`.
2. Write `backup.timer` with `OnCalendar=*-*-* *:00:00` for the lab, plus
   `Persistent=true` and `RandomizedDelaySec=30s`.
3. `daemon-reload`, then `systemctl enable --now backup.timer`. Note that you
   enable the timer, not the service.
4. Show the next and last run with `systemctl list-timers`, and the properties
   with `systemctl show`.
5. Wait for two triggers, then stop the VM or the timer long enough to miss a
   window. Start again and show the catch-up run in the log, with only one
   catch-up entry.
6. Record how the randomised delay appears in the timer's properties and in
   `list-timers`.
7. Write `ops/timers.md` with the unit files, the two `list-timers` snapshots, and
   the log lines that prove the catch-up.

## Stretch

Convert the schedule to `OnUnitActiveSec=1h` and explain why `Persistent=true`
has no effect there. Then add `OnFailure=notify@%n.service` and prove it fires by
making the script exit non-zero.

## Traps

> [!WARNING]
> Enabling the `.service` does not schedule anything, and enabling the `.timer`
> does not start the service now. `systemctl enable --now backup.timer` is the
> pair you want; a service enabled at boot runs once at boot, which looks like a
> working schedule until the second day.

> [!WARNING]
> `Persistent=true` gives you one catch-up run, not a replay of every missed
> window, and it applies only to realtime `OnCalendar=` timers. If you need every
> missed run, the schedule is the wrong shape and the job needs to work through a
> queue instead.
