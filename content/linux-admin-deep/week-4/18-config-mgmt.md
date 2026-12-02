---
day: 18
title: Idempotence and configuration management
minutes: 90
type: build
objective: Write a provisioning script that converges and reports what changed.
build: Write a shell or Python provisioner for a package, a config file, a user, and a service. Make each step idempotent and print changed/unchanged. Map each step to the Ansible concept it resembles.
done_when:
- a second run reports no changes
- a deliberately drifted file is corrected and reported
- the mapping to an idempotent configuration tool is accurate
sources:
- title: Ansible documentation
  url: https://docs.ansible.com/
  kind: primary
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
---

## Why this matters

A provisioning script that works once is a script that has never been run twice.
The second run is where "mkdir: file exists", duplicate users, and a service
restart that drops every connection appear. Configuration management is mostly
one idea — converge to a described state and report what changed — and once you
have implemented it by hand, Ansible's modules stop looking like magic and start
looking like the obvious factoring.

## The idea

Every convergent step has four parts: observe the current state, compare it to
the desired state, act only if they differ, and record whether you acted. That
last part is what makes a dry run and a change report possible, and it is what
distinguishes a provisioner from a pile of commands.

The four resources in this lab map directly onto Ansible:

| Step | Hand-written check | Ansible module |
| --- | --- | --- |
| Package | `dpkg-query -W` | `ansible.builtin.package` |
| Config file | hash the rendered content | `ansible.builtin.template` |
| User | `getent passwd` + group membership | `ansible.builtin.user` |
| Service | `systemctl is-enabled` + `is-active` | `ansible.builtin.service` |

The subtle part is the handler: restart the service only when the config changed,
not on every run. That is why Ansible has `notify` and why a hand-written script
needs a `changed` flag per resource.

```bash
dpkg-query -W -f='${Status} ${Version}\n' nginx 2>/dev/null
sha256sum /etc/app/app.conf
id -u svc-app
systemctl is-enabled app.service; systemctl is-active app.service
```

## Build

1. Write `provision.sh` that ensures a package is installed, a config file has
   exact content and mode, a system user exists, and a service is enabled and
   running.
2. Give each step an observe/compare/act shape. Print `changed` or `unchanged`
   per step and a summary line.
3. Track whether the config file changed and restart the service only in that
   case.
4. Run it once on a clean VM and record the output. Run it again and confirm every
   step reports `unchanged`.
5. Change the config file by hand to simulate drift. Run again: the file must be
   corrected, reported as `changed`, and the service restarted.
6. Delete the service user and add a group membership to drift the identity, then
   show both are corrected on the next run.
7. Write `ops/provision.md` with both run outputs and the mapping table.

## Stretch

Add a `--check` mode that observes and reports without changing anything, and
show it reporting drift without fixing it. Then add a `--diff` mode that prints
the exact line that differs.

## Traps

> [!WARNING]
> Writing the file on every run and restarting the service on every run is
> convergent in the loosest sense and destructive in practice: it churns
> restarts, resets uptime, and hides real drift. Compare before you write, and
> restart only when the content or mode actually changed.

> [!WARNING]
> `test -f "$path" || touch "$path"` is a race and a poor check: the file may
> exist with the wrong owner, mode, or content. Compare content hash, owner, and
> mode together, and never treat "exists" as "correct".
