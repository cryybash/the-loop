---
day: 2
title: Linux for operators
minutes: 90
type: build
objective: Read a Linux host the way an operator does — identity, privilege, persistence, and proof.
build: >-
  Enumerate a snapshot-backed lab VM with `id`, `sudo -l`, systemd units, timers, cron, and `/proc`,
  and find the two persistence mechanisms planted in it. Write `findings.md` with the command, the
  output line, and the detection for each.
done_when:
  - "both mechanisms are named with the exact file path or unit and the line that gives it away"
  - "every claim cites a command you ran and its output, not a screenshot"
  - "the host is restored from snapshot and `systemctl list-timers` plus `crontab -l` come back clean"
sources:
  - title: "HackTricks — Linux privilege escalation and persistence"
    url: https://book.hacktricks.wiki/
    kind: primary
  - title: "GTFOBins — legitimate binaries that break out"
    url: https://gtfobins.github.io/
    kind: primary
  - title: "OverTheWire — Bandit, for shell fluency under pressure"
    url: https://overthewire.org/wargames/
    kind: practice
---

## Why this matters

On a real engagement the host you are given is never the host in the diagram. Somebody
added a unit file at 2am to restart a broken job, a vendor agent runs as root, and a
stale cron entry points at a script nobody owns. You need to reconstruct what this
machine does without help, and you need each claim to survive a review.

That is the same skill on both sides of the job. The operator who can enumerate
persistence can also find it, and the detection you write today is only as good as
your reading of the mechanism.

## The idea

Persistence is a scheduling decision, not a file. Something on the host has decided to
run code later: a unit, a timer, a cron entry, a shell profile, a kernel module, a
package hook. So enumerate the schedulers, then read `/proc` for what is actually
running right now — the two views disagree, and the disagreement is the finding.

Read for relationships, not names. A unit called `systemd-networkd-helper.service` in
`/etc/systemd/system` is suspicious because of where it lives, who owns it, and what it
executes — not because of its name. The giveaway is usually a shell in `ExecStart`, a
binary in `/tmp` or `/dev/shm`, an owner that is not root, or a schedule that fires far
too often for a maintenance task.

```bash
id; sudo -l -l
systemctl list-unit-files --state=enabled --no-pager
systemctl list-timers --all --no-pager
ls -l /etc/cron.d /etc/crontab /var/spool/cron/crontabs 2>/dev/null
grep -R -n "ExecStart\|OnCalendar" /etc/systemd/system
for p in /proc/[0-9]*; do echo "$p $(tr '\0' ' ' < $p/cmdline)"; done
```

`/proc/<pid>/exe` pointing at a deleted file, or `cwd` sitting in `/tmp`, is an
operator's tell. `environ` is where credentials leak between services. None of this
needs root to read on your own lab VM, and none of it needs a scanner.

## Build

Work inside the snapshot-backed VM from session 1. Restore it, then take a fresh
snapshot named `pre-enum` before you touch anything.

1. Record the baseline: `id`, `groups`, `sudo -l -l`, `getent passwd | awk -F: '$3>=1000'`,
   and `last -n 20`. Put the raw output in `baseline/`, not in your head.
2. Enumerate the unit layer: `systemctl list-unit-files --state=enabled`, then every
   unit in `/etc/systemd/system` with `systemctl cat <unit>`. Note `User=`, `ExecStart=`,
   `Restart=`, and any `EnvironmentFile=` outside `/etc`.
3. Enumerate timers separately. `systemctl list-timers --all` shows next and last
   elapse; a timer with `OnCalendar=*:0/5` and `Persistent=true` is a beacon, not
   housekeeping. Open the matching `.timer` and `.service`.
4. Enumerate cron completely: `crontab -l` for your user, `sudo crontab -l` for root,
   `/etc/crontab`, `/etc/cron.d/`, `/etc/cron.{hourly,daily,weekly,monthly}/`, and the
   spool directory. `@reboot` entries are the ones people forget.
5. Read `/proc`: for each pid, `tr '\0' ' ' < /proc/$p/cmdline` and
   `readlink /proc/$p/exe`. Check for deleted executables and for processes whose
   parent is gone. This is where a memory-only or script-launched implant shows.
6. Write `findings.md` with one section per mechanism you found. Each section carries
   the mechanism, exact path or unit name, the line that gives it away, the command you
   ran, the output line, and the detection that would have caught it.
7. Name the detection concretely: an auditd watch on `/etc/systemd/system` for writes,
   the `systemd` journal entry for the unit start, a `CRON` session in `auth.log`, or a
   new executable in `/tmp` seen by your file-integrity tool. "Monitor logs" is not a
   detection.
8. Add the audit rule that would catch the next one:
   `auditctl -w /etc/systemd/system -p wa -k unit_change`, then make it persistent in
   `/etc/audit/rules.d/`.
9. Restore the snapshot. Prove the host is clean with `systemctl list-timers`,
   `crontab -l`, and a diff of `/etc/systemd/system` against `baseline/`. Put the
   restore command and the clean output in the report.

## Stretch

Plant a third mechanism that survives a reboot without root: a user unit enabled with
`systemctl --user enable`, plus `loginctl enable-linger` for the account. Then write the
detection for it. The lesson is that "no root" is not "no persistence" — user units,
`~/.config/autostart`, and shell rc files all execute in your context.

## Traps

> [!WARNING]
> `ps aux` is a photograph, not a census. A job that runs for 200 milliseconds, or one
> that has been deleted from disk while running, will not appear. Read the unit and
> timer definitions as well as the process table, or you will certify a host as clean
> while its scheduler is still armed.

> [!WARNING]
> `crontab -l` lists your crontab and nothing else. System cron lives in `/etc/crontab`,
> `/etc/cron.d`, the `cron.*` directories, and `/var/spool/cron/crontabs`. Checking one
> of five places and writing "no cron persistence" is how a finding gets missed.

> [!WARNING]
> `id` tells you who you are, not what you can become. `sudo -l` is where `NOPASSWD`
> entries hide, and a single allowed binary that can spawn a shell is a privilege
> escalation path even though your uid never changes.
