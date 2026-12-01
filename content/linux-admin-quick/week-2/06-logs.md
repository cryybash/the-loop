---
day: 6
title: Logs and the journal
minutes: 75
type: build
objective: Ask the journal a bounded question and turn the answer into a short triage report.
cold_open: 2
done_when:
  - "`ops/log-triage.sh <unit> \"1 hour ago\"` prints matching lines and exits 0, including when there are none"
  - an invalid unit exits 2 with a message on stderr
  - "`ops/log-triage.md` answers one real question with timestamps, unit, and the exact filter used"
sources:
  - title: systemd manual — journalctl
    url: https://www.freedesktop.org/software/systemd/man/latest/journalctl.html
    kind: primary
  - title: systemd manual — journald.conf
    url: https://www.freedesktop.org/software/systemd/man/latest/journald.conf.html
    kind: primary
  - title: Ubuntu Server documentation — logs
    url: https://documentation.ubuntu.com/server/explanation/logs/
    kind: practice
---

## Why this matters

An incident is a story told in timestamps. The useful question is never "show me
the logs"; it is "what did this unit say between 14:02 and 14:09, and what changed
just before the first error". Without a time bound and a unit filter you get a wall
of text and a guess. With them you get a timeline you can defend.

## The idea

`journalctl` filters by unit, priority, time, PID, and boot. `-u` selects a unit,
`-p err` selects priority error and worse, `--since` and `--until` bound the
window, and `-o json` gives you fields to script against. Priority is a number:
0 emergency, 3 error, 4 warning, 6 info, 7 debug. `-p err` means "3 and below".

```bash
journalctl -u ssh --since "1 hour ago" -p warning --no-pager
journalctl -u ssh -o json --since today | head -1
logger -p user.err "triage drill"
journalctl --user -p err --since "10 min ago"
```

`journalctl -f` follows. `--no-pager` is required in scripts; otherwise the pager
waits for a keypress that will never come. The journal is binary and indexed; do
not grep `/var/log/journal` by hand. If a service writes to a file instead, the
same discipline applies: bound the time, then count and group.

## Build

1. Write `ops/log-triage.sh` that takes a unit name and a `--since` expression.
2. It prints one header line with the query, then the matching lines, then a count.
   Use `--no-pager` and `set -euo pipefail`.
3. If the unit does not exist (`systemctl status "$unit"` fails), print
   `unknown unit: $unit` to stderr and exit 2.
4. If there are no matches, print `0 lines` and exit 0. An empty answer is a valid
   answer.
5. Use it on `tick.service` or `ssh.service`, then write `ops/log-triage.md`: the
   question, the exact command, the first and last timestamp, and what you conclude.
6. Generate one line with `logger -p user.err "triage drill"` and prove your script
   can find it when the unit filter is removed.

## Stretch

Add `--json` output with one object per line: timestamp, priority, unit, message.
Use `journalctl -o json` and `python3 -c` or `jq` if it is installed. Do not parse
human-formatted output with `awk` when structured output exists.

## Traps

> [!WARNING]
> `journalctl` without `--no-pager` blocks in a script. The process looks hung and
> the cron job silently never finishes.

> [!WARNING]
> `-p err` is a threshold, not an exact match. It includes emergency, alert,
> critical, and error. If you need exactly one priority, filter the field.

> [!WARNING]
> Logs rotate and are vacuumed. A conclusion that depends on a line that no longer
> exists is not evidence. Quote the line and its timestamp in the report.
