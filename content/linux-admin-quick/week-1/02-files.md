---
day: 2
title: Files, paths, and links
minutes: 75
type: build
objective: Find files by property and explain the difference between a name, a path, and an inode.
cold_open: 1
done_when:
  - "`ops/tree.txt` shows the exact tree you created, including the symlink arrow"
  - "`stat -c '%h %i %n'` shows the hard link at count 2 and the symlink with a different inode"
  - "`ops/findings.txt` lists the three largest files under /var/log with size and mtime"
sources:
  - title: Ubuntu Server documentation — file systems
    url: https://documentation.ubuntu.com/server/explanation/storage/
    kind: primary
  - title: man7 — path_resolution(7)
    url: https://man7.org/linux/man-pages/man7/path_resolution.7.html
    kind: primary
  - title: Linux Journey — filesystem
    url: https://linuxjourney.com/lesson/filesystem-hierarchy
    kind: practice
---

## Why this matters

Most "disk full" and "config not read" incidents are path incidents. The service
read `/etc/app/config.yml`; you edited `/opt/app/config.yml`. A backup job followed
a symlink out of the directory it was meant to copy. A log rotation deleted the
name but the process kept the inode open, so the disk stayed full. You cannot debug
those from a file manager. You need to know what a path resolves to and what a
name actually owns.

## The idea

A directory is a table mapping names to inode numbers. A path is a sequence of
lookups through those tables. A file has one inode and may have many names
(hard links). A symlink is a different inode whose content is a path; following it
is another lookup.

```bash
stat -c '%i %h %n' notes.txt        # inode, link count, name
ln notes.txt notes-hard.txt         # second name, same inode
ln -s notes.txt notes-soft.txt      # new inode whose data is "notes.txt"
readlink -f notes-soft.txt          # the path it resolves to
find /var/log -type f -size +1M     # by property, not by guessing
```

`du` reports space used by files you can see; `df` reports the filesystem.
They disagree when a deleted file is still open, when there are sparse files, or
when you are looking at a different mount. Use `find -xdev` when you mean one
filesystem.

## Build

1. Create `ops/lab/` with `docs/`, `data/`, and `tmp/`.
2. Put a short `README` in `docs/`. Create a hard link to it in `data/` and a
   symlink to it in `tmp/`.
3. Run `stat -c '%h %i %n'` on all three names. Save the output in `ops/tree.txt`
   under a `tree` listing (`tree -a`, or `find` if `tree` is not installed).
4. Run `find /var/log -xdev -type f -printf '%s %TY-%Tm-%Td %p\n' | sort -nr |
   head -3` and save the results to `ops/findings.txt`.
5. Delete the original `docs/README` name and prove the data survives through the
   hard link in `data/`. Explain in one sentence why the symlink now dangles.

## Stretch

Find every file under `/etc` modified in the last 24 hours, excluding directories,
and print the count. Then explain why the count can change between two runs.

## Traps

> [!WARNING]
> `rm` removes a name, not necessarily the data. The inode survives while another
> hard link or an open file descriptor refers to it. That is why `df` can stay
> full after you delete a log file.

> [!WARNING]
> `cp -r` follows symlinks by default in some tools and copies links in others.
> Read the man page for the tool you are using; `cp -a` preserves links and modes.

> [!WARNING]
> A symlink to a relative path is resolved from the link's directory, not from
> your current directory. `ln -s data/file tmp/file` points somewhere different
> from `ln -s ../data/file tmp/file`.
