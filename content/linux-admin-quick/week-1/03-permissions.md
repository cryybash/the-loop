---
day: 3
title: Permissions and ownership
minutes: 75
type: build
objective: Predict access from mode bits and prove the prediction with a second user.
cold_open: 1
done_when:
  - "`stat -c '%a %U:%G %n'` shows 640 on the secret and 2770 on the shared directory"
  - "the second user can read the group file and is refused the secret with Permission denied"
  - "`ops/access.md` records each command, its exit status, and one sentence explaining it"
sources:
  - title: Ubuntu Server documentation — users and groups
    url: https://documentation.ubuntu.com/server/how-to/security/user-management/
    kind: primary
  - title: man7 — chmod(1)
    url: https://man7.org/linux/man-pages/man1/chmod.1.html
    kind: primary
  - title: Linux Journey — permissions
    url: https://linuxjourney.com/lesson/file-permissions
    kind: practice
---

## Why this matters

Permissions are the first security control on a Linux host, and most of the time
they are wrong in a boring way: a key file readable by every user, a web root
writable by the web server, a home directory traversable by strangers. You do not
need a vulnerability scanner to find those. You need to read mode bits and test
them as the user who matters.

## The idea

Every file has an owner, a group, and three permission triads: user, group, other.
`r` is 4, `w` is 2, `x` is 1. Directories use `x` for traversal and `r` for
listing names. The execute bit on a directory is what lets you reach a file inside
it, which is why `chmod 600 dir` can look broken even when the file is fine.

```bash
stat -c '%a %U:%G %n' /etc/shadow      # 640 root:shadow
chmod 640 secret.txt
chgrp ops secret.txt
umask                                   # 0022: new files lose group/other write
```

The setgid bit on a directory (`2770`) makes new files inherit the directory's
group. The sticky bit (`1777`, as on `/tmp`) stops users deleting each other's
files. The setuid bit on a program runs it as the file owner; treat it as a
security decision, not a permission shortcut.

## Build

Use a disposable container or VM. Create a second user so the test is real.

1. Create `ops/lab/shared/` and a user `opsmate` in a group `ops`.
2. Set the directory to `2770` with group `ops`. Create `secret.txt` (`640`,
   owner you, group `ops`) and `readable.txt` (`644`).
3. As `opsmate`, read `readable.txt` (allowed) and `secret.txt` (refused). Capture
   the exact error and the exit status.
4. Change `secret.txt` to `604` and repeat. Explain why the second user still
   cannot read it even though "other" now has read on the file.
5. Write `ops/access.md` with the commands, `$?`, and the explanation. Include one
   case where a directory's `x` bit, not the file's mode, caused the denial.

If you cannot create users, use `sudo -u nobody` and a group you own, and say so
in the report. Do not loosen permissions on real host files to make a test pass.

## Stretch

Add an ACL with `setfacl -m u:opsmate:r secret.txt` and show that `getfacl` now
grants access the mode bits do not. Then remove it and prove the denial returns.

## Traps

> [!WARNING]
> `chmod -R 777` is not a fix. It removes the control you are trying to test and
> makes every future incident harder to reason about.

> [!WARNING]
> `chown` needs root even when you own the file. Owning a file does not let you
> give it away on a normal Linux filesystem.

> [!WARNING]
> A process can keep a file descriptor open after permissions change. The open
> descriptor is checked at open time, not on every read.
