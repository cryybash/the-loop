---
day: 2
title: Users, groups, and sudo
minutes: 90
type: build
objective: Create a service account, a shared group, and a sudo policy that grants exactly one command.
build: Create a system user with no login shell, a shared group, and a sudoers drop-in allowing one command. Test allowed and denied commands as the service user and capture the audit trail.
done_when:
- the service account has nologin and no password hash
- the sudoers drop-in allows one command and denies a second
- the denial is visible in the sudo log or auth log
sources:
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
- title: Debian Administrator's Handbook
  url: https://www.debian.org/doc/manuals/debian-handbook/
  kind: primary
---

## Why this matters

Most hosts are lost through a service that ran as the wrong identity. A daemon
running as `root` turns a file-write bug into a root shell; the same bug under a
dedicated service account is a nuisance with a blast radius. Sudo deserves the
same suspicion: a policy that grants `ALL` because it was quicker is a permanent
liability. You want one identity per job and one command per grant, plus a log
that shows both the grant and the attempt.

## The idea

Linux resolves users by numeric UID, not by name. `/etc/passwd` maps a name to a
UID, a home directory, and a login shell; `/etc/shadow` holds the password hash.
A service account needs a UID, a group, no usable shell, and no hash. A `*` or
`!` in the shadow field means no password login, and `nologin` closes the
interactive path. Neither stops `sudo`, `su`, or a unit with `User=svc`. That is
intended: the account still has to own files and run processes.

Sudo policy is compiled from `/etc/sudoers` plus, on Debian and Ubuntu, the
files in `/etc/sudoers.d`. A rule matches on the resolved command path and,
when the rule names arguments, on those arguments too. The last matching rule
wins, and `NOPASSWD` applies only to the command it precedes in that rule.

```bash
sudo -l -U svc-backup                  # the effective policy for that user
sudo -u svc-backup -H /usr/bin/id      # run one command as the account
visudo -cf /etc/sudoers.d/10-svc       # parse-check without installing
```

`visudo -c` proves the file parses. It does not prove the path in the rule is
the binary you meant, which is why the denial test exists.

## Build

Work in a VM with a second console open.

1. Create the account: `useradd --system --shell /usr/sbin/nologin
   --no-create-home --user-group svc-backup`. Confirm with `getent passwd
   svc-backup` and `passwd -S svc-backup` that the shell is nologin and the
   password state is `L` or `NP`.
2. Create `ops-shared` and add your normal user and the service account with
   `usermod -aG ops-shared`. Use `-aG`; a bare `-G` replaces every other group.
3. Write `/etc/sudoers.d/10-svc-backup` as root, mode `0440`, granting one
   command with `NOPASSWD`, for example `/usr/bin/systemctl restart
   backup.service`. Do not add a trailing wildcard.
4. Parse-check with `visudo -cf` and read the result with `sudo -l -U
   svc-backup`. The listing must show the one command and no `ALL`.
5. Run the allowed command as the service user. Then run a second, unlisted
   command and record the exact refusal.
6. Find the refusal in `/var/log/auth.log` or `journalctl -t sudo` and save the
   policy file plus that log line to `ops/sudo.md`.

## Stretch

Add a second drop-in for the same user that allows a command with fixed
arguments, then test a call with different arguments and explain why the match
failed. Then show the same restriction with a `Cmd_ALIAS` and say which form you
would keep in a runbook.

## Traps

> [!WARNING]
> A password prompt is not a denial. If the rule lacks `NOPASSWD`, a
> non-interactive test fails with "a password is required" before policy is
> consulted, and the audit log shows no denial. Read the message, not the exit
> code.

> [!WARNING]
> sudo silently ignores drop-ins whose names contain a dot or end in `~`, and it
> refuses the whole file if the mode is group- or world-writable. A policy that
> "does nothing" is usually a filename or permission problem; `visudo -c` names
> the file it rejected.
