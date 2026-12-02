---
day: 30
title: 'Capstone: bare OS to monitored service'
minutes: 120
type: project
objective: Provision a host from a bare image to a monitored, documented service with evidence.
build: "Starting from a fresh VM, provision the host using only your runbook: users, storage, packages, a hardened unit, a firewall, backups, monitoring, and a restore drill. Record every deviation."
done_when:
- the service starts from a fresh VM using only the runbook
- monitoring, backup, and restore evidence are attached with timestamps
- every deviation from the runbook is fixed in the document and re-tested
sources:
- title: NIST SP 800-123 — server security
  url: https://csrc.nist.gov/pubs/sp/800/123/final
  kind: primary
- title: systemd manual
  url: https://www.freedesktop.org/software/systemd/man/latest/
  kind: primary
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
---

## Why this matters

This is the artifact the course points at: a host you can rebuild from a document,
with a service, a firewall, backups, monitoring, and a restore you have actually
performed. The value is not the feature list. It is that someone else can repeat
the result and that every claim has evidence.

## The idea

A handover is a chain of proofs:

1. **Provision.** Users, storage, packages, and time sync from a bare image.
2. **Run.** One service under systemd with a named owner and a restart policy.
3. **Expose.** A firewall that allows exactly one path and a listener that binds
   only where intended.
4. **Protect.** Key-only SSH, a non-login service account, and sandboxing settings.
5. **Recover.** A backup, a restore drill, and a rollback that was tested.
6. **Observe.** A health check, bounded logs, and one alert with an owner.
7. **Hand over.** A runbook with commands and expected results.

A screenshot is not evidence. A command a stranger can rerun is.

## Build

Start from a fresh VM and use only `ops/runbook.md`. Keep a deviation log.

1. Provision the host: hostname, time zone, users, SSH keys, packages, and updates.
2. Create storage and a mount by UUID. Prove it survives a reboot.
3. Deploy the service as a hardened unit with a service account and sandboxing.
4. Apply a default-deny firewall and show the listener with `ss -tulpn`.
5. Configure a backup and run a restore into a new directory. Compare checksums.
6. Add a health check, log rotation or a journal cap, and one alert tested with
   synthetic data.
7. Rebuild the host a second time from the runbook alone. Record every place you
   had to remember something and fix the document.
8. Write `ops/evidence.md`: commands, output, timestamps, and the known limits.

If a step cannot be repeated from the runbook, it is not finished.

## Stretch

Add a second service and a dependency between them. Prove the start order and the
failure behaviour when the dependency is down. Update the runbook with the new
failure mode.

## Traps

> [!WARNING]
> A backup you have not restored is a hypothesis. The restore drill is the test.

> [!WARNING]
> A firewall rule and a bound address are different controls. `ss -tulpn` shows
> what is actually listening; the ruleset shows what is allowed.

> [!WARNING]
> A runbook that depends on your shell history is not a runbook. Copy the commands
> from the document, not from memory.
