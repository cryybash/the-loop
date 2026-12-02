---
day: 3
title: Permissions, ACLs, and capabilities
minutes: 90
type: build
objective: Use an ACL and a file capability to grant the minimum access a job needs.
build: Build a shared directory with setgid and a default ACL. Grant one extra user read access with setfacl. Inspect capabilities with getcap and explain why setuid is the last resort.
done_when:
- getfacl shows the extra user and the default ACL
- a file created by one member inherits the group and default ACL
- getcap and capsh output are recorded with one sentence on least privilege
sources:
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Arch Wiki
  url: https://wiki.archlinux.org/
  kind: practice
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
---

## Why this matters

The permission bits you learned first are a coarse tool: one owner, one group,
everyone else. Real hosts need a shared directory where every member of a team
can write and new files land in the right group, plus one auditor who needs read
access to a single file. The usual answers, `chmod 777` and a `setuid` helper,
both hand out far more than the job needs. ACLs and file capabilities exist so
you can grant the narrow thing.

## The idea

A mode is three triples plus three special bits. `setgid` on a directory makes
new entries inherit the directory's group and makes new subdirectories setgid
too. That solves group ownership for a shared tree without a cron job that
re-chowns it.

ACLs extend the model with named users and groups the file system stores per
inode. A directory can also carry a *default* ACL, which is copied into new
children at creation time. Every ACL has a mask that caps the effective rights
of named entries; the `group` field of `ls -l` shows the mask, not the owning
group's rights.

```bash
install -d -m 2770 -g ops /srv/shared
setfacl -m u:alice:r-- /srv/shared/report.csv
setfacl -d -m u::rwx,g::rwx,g:ops:rwx,o::--- /srv/shared
getfacl /srv/shared
```

Capabilities split root's privilege into named units attached to a binary as the
`security.capability` extended attribute. `cap_net_bind_service` lets one program
bind port 443 without giving it the rest of root.

## Build

1. Create `/srv/shared` owned by root with group `ops`, mode `2770`, and a
   default ACL that gives the group `rwx` and others nothing.
2. As a member of `ops`, create a file and a subdirectory. Show with `getfacl`
   that both inherited group `ops`, that the new directory is setgid, and that
   the default ACL carried down.
3. Grant a user outside `ops` read access to one file with `setfacl -m
   u:NAME:r--`. Prove they can read it and cannot write it.
4. Run `getfacl` on the file and identify the mask. Change the file's group
   permission with `chmod` and observe what happens to the named entry.
5. Inspect the host's capabilities: `getcap -r /usr 2>/dev/null` and `capsh
   --print`. Pick one capability, attach it to a copy of a test binary with
   `setcap`, and show the attribute with `getfattr -d -m security.capability`.
6. Write `ops/permissions.md`: the ACL evidence, the capability evidence, and
   three sentences on why setuid root is the last resort rather than the first.

## Stretch

Remove the default ACL, create a file, and compare the resulting mode with the
umask in effect. Then explain why a default ACL makes the process umask
irrelevant for inherited entries.

## Traps

> [!WARNING]
> `chmod` rewrites the ACL mask. Running `chmod g-w` on a file with a named user
> entry can silently strip that user's effective rights, which `ls -l` will not
> show you. Re-read `getfacl` after any `chmod`, or set the mask explicitly with
> `setfacl -m m::rx`.

> [!WARNING]
> Capabilities live in an extended attribute, so they survive neither a plain
> `cp` that drops xattrs nor an editor that replaces the file, and the kernel
> ignores them on a `nosuid` mount. After any upgrade or copy, verify with
> `getcap` before assuming the binary still has its privilege.
