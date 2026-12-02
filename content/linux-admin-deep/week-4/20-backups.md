---
day: 20
title: Backups and restore drills
minutes: 90
type: project
objective: Back up a directory, destroy the original, restore it, and prove the checksum matches.
build: Choose restic or rsync, back up a small tree, record a manifest and checksums, delete the original, restore to a new path, and compare. Add a retention policy and a restore note.
done_when:
- the restored tree matches the manifest and checksums
- the retention policy is recorded with what it deletes
- the restore steps are short enough to follow under stress
sources:
- title: restic documentation
  url: https://restic.readthedocs.io/
  kind: primary
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
---

## Why this matters

A backup is a claim until you restore it. The failure you are protecting against
is rarely "the disk died"; it is "someone deleted the directory", "the upgrade
corrupted the database", or "the ransomware encrypted the share". In all three
cases the original is gone, the backup is the only copy, and the recovery happens
under pressure. That is the wrong time to discover that the archive was empty,
the password is lost, or the restore path was never tested.

## The idea

A backup system has four properties you must be able to state: what it copies,
where the copies live, how long they are kept, and how a restore is performed.
Retention is a policy, not a feeling: "seven daily, four weekly" means exactly
which snapshots get deleted and which survive. Encryption means the repository
password is part of the recovery plan, not a detail.

`restic` stores content-addressed, deduplicated, encrypted chunks in a
repository. A snapshot is a pointer to a tree, so retention deletes snapshots,
not files. `restic check` verifies structure and optionally re-reads a subset of
the data; `restic restore` materialises a snapshot at a target path.

```bash
export RESTIC_REPOSITORY=/srv/backup/restic
restic init
restic backup /srv/app --tag daily
restic snapshots
restic forget --keep-daily 7 --keep-weekly 4 --prune
restic restore latest --target /srv/restore
```

Whatever the tool, record a manifest: paths, sizes, and checksums, so the restore
can be compared rather than eyeballed.

## Build

1. Create a small tree under `/srv/app` with nested directories, a symlink, and a
   file with non-ASCII content. Record its size and file count.
2. Build a sorted checksum manifest: `find /srv/app -type f -exec sha256sum {}
   + | sort -k2 > /srv/app.sha256`.
3. Initialise a restic repository on a separate path or device, set the password
   from a file with `0600`, and run the first backup with a tag.
4. List snapshots and record the snapshot ID and the file count restic reports.
5. Delete `/srv/app` entirely. Then restore the latest snapshot to
   `/srv/restore`.
6. Compare: `sha256sum -c` against the manifest with paths rewritten, `diff -r`
   between the trees, and the symlink target. Record any difference in ownership
   or mode, not just content.
7. Add a retention policy with `forget --keep-daily 7 --keep-weekly 4 --prune`
   and write down what it will delete and when.
8. Write `ops/restore.md`: the commands, the comparison output, the retention
   table, and a five-step restore procedure someone can follow at 03:00.

## Stretch

Run `restic check --read-data-subset=5%` and record the result. Then restore an
older snapshot into a second directory and show how to diff two snapshots with
`restic diff`.

## Traps

> [!WARNING]
> Copying a live database's files gives you a torn image: the data file and the
> log are captured at different instants, and the restore may not start. Dump
> the database or take a file-system snapshot first, then back up the dump,
> because a consistent smaller copy beats an unusable complete one.

> [!WARNING]
> `forget` plus `prune` is irreversible and runs without asking. Run it with
> `--dry-run` first, keep at least one copy of the repository outside the host
> being backed up, and store the repository password somewhere the restore
> operator can reach when the host is gone.
