---
day: 10
title: Harden it and write the runbook
minutes: 120
type: project
objective: Apply five controls to the service you built and leave a runbook a stranger can follow.
cold_open: 2
done_when:
  - "`ops/hardening-checklist.md` lists each control with before, after, and the command that proves it"
  - "`ss -tulpn` shows only the ports you intend to expose, and the service runs as a non-login user"
  - "`ops/runbook.md` lets a stranger start, stop, health-check, and roll back the service without asking you"
  - "`systemd-analyze security` exposure is recorded before and after, with the two biggest changes named"
sources:
  - title: Ubuntu security certifications
    url: https://ubuntu.com/security/certifications
    kind: primary
  - title: systemd manual — systemd.exec sandboxing
    url: https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
    kind: primary
  - title: NIST SP 800-123 — guide to general server security
    url: https://csrc.nist.gov/pubs/sp/800/123/final
    kind: primary
  - title: SadServers — Linux troubleshooting practice
    url: https://sadservers.com/
    kind: practice
---

## Why this matters

A hardened host is not a list of tricks. It is a small set of decisions you can
explain: what runs, as whom, with which files, reachable from where, and what
happens when it fails. The runbook is the proof that the decisions are operable.
If the only person who can restart the service is the person who built it, the
service is not finished.

## The idea

Defence in depth on one host has five layers you can check from a shell:

1. **Identity.** A service account with no login shell and no sudo. Use `User=` in
   the unit or `DynamicUser=yes` when the service does not need persistent state.
2. **Filesystem.** `ProtectSystem=strict`, `ProtectHome=read-only`, `PrivateTmp=yes`,
   and a `StateDirectory=` for the one path it must write. Read the unit back with
   `systemctl cat` and confirm the settings survived.
3. **Network.** Bind loopback unless the service must be public. `ss -tulpn` is the
   truth; `ufw status` is the policy. Both must agree.
4. **Access.** Key-only SSH, no root login, and a firewall that denies inbound by
   default. Test from a second terminal before you close the first.
5. **Maintenance.** Unattended security upgrades, a backup you have restored, and a
   log retention window long enough to explain yesterday.

```bash
systemd-analyze security --user serve.service
ss -tulpn
sudo ufw status verbose
sudo sshd -T | grep -E '^(permitrootlogin|passwordauthentication|pubkeyauthentication)'
sudo unattended-upgrade --dry-run
```

## Build

This is the course capstone. Use a disposable VM you can rebuild.

1. Copy `serve.service` to `serve-lab.service` and run it as a dedicated non-login
   user (`useradd --system --no-create-home --shell /usr/sbin/nologin svc-serve`)
   or with `DynamicUser=yes`. Move any writable state to `StateDirectory=serve`.
2. Apply three sandboxing settings and prove the service still serves. Record the
   `systemd-analyze security` score before and after.
3. Make SSH key-only and disable root login in a test VM. Keep a console open.
   Record `sshd -T` before and after.
4. Set the firewall to deny inbound, allow the one port you need, and prove the
   service is reachable only as intended. Record `ufw status verbose` and `ss -tulpn`.
5. Enable unattended security upgrades and record a dry run.
6. Write `ops/hardening-checklist.md` and `ops/runbook.md`. The runbook needs:
   purpose, owner, start/stop/status commands, health check, where logs live, the
   first five minutes of an incident, and the rollback step.
7. Hand the runbook to someone else, or follow it yourself after a reboot with the
   notes closed. Fix every step that required your memory.

A "before" line with no command that proves it is not evidence. Keep the commands
in the checklist.

## Stretch

Add a `serve-lab.timer` that checks the health endpoint every minute and writes a
failure line to the journal. Then write the journal query that would page you, and
explain why a timer is not a replacement for an external monitor.

## Traps

> [!WARNING]
> `ProtectSystem=strict` makes most of the filesystem read-only for the service.
> A service that writes next to its code will fail until you give it a writable
> `StateDirectory` or `ReadWritePaths`.

> [!WARNING]
> Locking yourself out of SSH is the classic hardening failure. Test the new config
> from a second session and keep a console or recovery path open until it works.

> [!WARNING]
> A firewall rule that allows a port is not the same as a service that should
> listen on every interface. Bind loopback and forward deliberately, or bind the
> one address you mean.
