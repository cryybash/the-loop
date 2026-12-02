---
day: 24
title: Host hardening and audit
minutes: 90
type: build
objective: Apply ten controls, prove each with a command, and record the residual exposure.
build: 'Harden a VM: disable unused services, set kernel parameters, enable auditd, restrict SSH, and add systemd sandboxing. Record before/after evidence for each control.'
done_when:
- ten controls each have a command and an observed result
- ss and systemctl list-units show only the services you intend
- the residual risk list has an owner and a review date
sources:
- title: Ubuntu security certifications
  url: https://ubuntu.com/security/certifications
  kind: primary
- title: NIST SP 800-123 — server security
  url: https://csrc.nist.gov/pubs/sp/800/123/final
  kind: primary
- title: Linux audit documentation
  url: https://github.com/linux-audit/audit-documentation/wiki
  kind: primary
---

## Why this matters

Hardening is not a checklist you run once; it is a set of claims each of which
you can demonstrate. "We disabled unused services" is not a control, "`ss -tulpn`
shows only 22 and 8080, and `systemctl list-units --type=service --state=running`
shows these four units" is. The point of the evidence is that it survives you
leaving: the next person can re-run the command and see whether the claim still
holds.

## The idea

Every control has four parts: the threat it addresses, the command that proves
the current state, the change that fixes it, and the residual risk you accept by
not going further. Ten controls is enough to cover the usual host exposure:
running services, listening sockets, kernel parameters, audit rules, SSH access,
unit sandboxing, package surface, time sync, log retention, and account hygiene.

Two mechanisms do most of the work. `sysctl` changes kernel behaviour globally,
and must be written to `/etc/sysctl.d/` to survive a reboot. systemd sandboxing
changes what a *specific* unit can see and write, which is why it is the right
tool for a service and the wrong tool for a user session.

```ini
[Service]
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths=/var/lib/app
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
```

`systemd-analyze security app.service` scores the unit against these directives
and names the ones you have not set. The score is a prompt, not a goal; a
service that needs to write outside its sandbox will fail with `EROFS` and that
trade has to be made deliberately.

## Build

1. Record the starting state: `systemctl list-unit-files --state=enabled`, `ss
   -tulpn`, `getent passwd` filtered to accounts with a shell, and `sysctl` values
   for the parameters you plan to set.
2. Disable at least two services you do not need. For each, check nothing else
   requires it (and `systemctl list-dependencies --reverse`) and stop it as well
   as disabling it.
3. Set four kernel parameters in `/etc/sysctl.d/60-hardening.conf`, apply with
   `sysctl --system`, and read each one back.
4. Add two auditd rules — one for identity file changes, one for a sensitive
   directory — and confirm they load with `auditctl -l`.
5. Tighten SSH further: `AllowUsers`, `MaxAuthTries`, and no agent forwarding for
   the service account.
6. Apply sandboxing to your service unit and show it still starts and serves.
   Run `systemd-analyze security` before and after.
7. For each of the ten controls, write the command, the observed result, and the
   residual risk with an owner and a review date.
8. Save `ops/hardening.md` with the before/after table and the residual list.

## Stretch

Remove a capability from the unit with `CapabilityBoundingSet=` and
`AmbientCapabilities=`, show the service still works, then add back one capability
and explain why the narrower set failed.

## Traps

> [!WARNING]
> `ProtectSystem=strict` makes `/usr`, `/boot`, `/etc`, and `/var` read-only for
> the service. A daemon that writes a PID file or a cache under `/var` dies at
> start with `Read-only file system`. Test the unit, then add the narrowest
> `ReadWritePaths=` that makes it work.

> [!WARNING]
> `sysctl -w` is not persistent, and `systemctl disable` neither stops a running
> unit nor removes socket activation or aliases. A disabled service can still be
> listening; check `ss` and `systemctl list-units` after every change, not just
> the enablement state.
