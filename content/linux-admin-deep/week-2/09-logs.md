---
day: 9
title: Journald storage and retention
minutes: 90
type: build
objective: Make the journal persistent, bound its size, and prove old entries are vacuumed.
build: Configure persistent storage and a size cap in a VM, restart journald, generate entries, and vacuum by time and size. Record disk usage before and after.
done_when:
- journalctl --disk-usage reports the configured cap
- entries survive a reboot with persistent storage on
- vacuum reduces usage and the oldest retained timestamp is recorded
sources:
- title: systemd manual
  url: https://www.freedesktop.org/software/systemd/man/latest/
  kind: primary
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
- title: Arch Wiki
  url: https://wiki.archlinux.org/
  kind: practice
---

## Why this matters

A journal that lives only in `/run` disappears at reboot, so the one boot you
needed to inspect is the one you cannot read. A journal with no cap grows until
it fills the root file system, and then the host fails in a way that has nothing
to do with logging. Retention is a decision you make on purpose: this much space,
this many days, and an oldest entry you can name out loud.

## The idea

`systemd-journald` writes entries to `/run/log/journal` by default, which is a
tmpfs and therefore volatile. If `/var/log/journal` exists, or
`Storage=persistent` is set in `journald.conf`, it writes to disk instead. Files
are named by machine ID under that directory and are rotated, not appended
forever.

Space control has two layers. Configuration caps (`SystemMaxUse`,
`SystemKeepFree`, `SystemMaxFileSize`, `MaxRetentionSec`) are enforced by journald
as it writes, so they bound growth without a cron job. `journalctl --vacuum-size`
and `--vacuum-time` are manual cleanups of *archived* files, useful when you
inherit a journal that is already too big.

```bash
mkdir -p /var/log/journal
systemctl restart systemd-journald
journalctl --disk-usage
journalctl --vacuum-size=200M
```

Configuration belongs in a drop-in, `/etc/systemd/journald.conf.d/50-cap.conf`,
with a `[Journal]` section. Drop-ins survive package upgrades better than edits
to the main file.

## Build

1. Record `journalctl --disk-usage` and whether `/var/log/journal` exists.
2. Create the persistent directory, add a drop-in with `SystemMaxUse=200M` and
   `SystemKeepFree=500M`, and restart `systemd-journald`.
3. Generate entries with `logger` in a loop on a distinctive tag. Watch usage
   grow with `--disk-usage`.
4. Reboot, then query your tag. Entries must still be there, and `journalctl
   --list-boots` must show more than one boot.
5. Vacuum by size and record usage before and after, then vacuum by time and
   record the oldest retained timestamp with `journalctl --reverse -o short-iso |
   head -1`.
6. Compare the cap in the config with what `--disk-usage` reports, and explain
   any difference (archived versus active files).
7. Write `ops/journal.md` with the config, both usage readings, and the oldest
   retained line.

## Stretch

Point one service at its own journal namespace with `LogNamespace=` and show that
`journalctl --namespace=` reads only those entries. Explain the disk cost of
splitting namespaces.

## Traps

> [!WARNING]
> A vacuum deletes whole archived journal files, so it overshoots: asking for
> 200M can leave you well under it, and the current boot's active file is never
> removed. Do not treat the post-vacuum number as a precise target, and never
> delete files from `/var/log/journal` by hand.

> [!WARNING]
> Changing `journald.conf` does nothing until the service is restarted, and a
> later package upgrade can override a value you edited in the main file. Put the
> cap in a drop-in, restart, and confirm with `systemctl show systemd-journald`
> or a fresh `--disk-usage` that the new bound is in force.
