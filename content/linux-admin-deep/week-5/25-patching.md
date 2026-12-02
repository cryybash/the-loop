---
day: 25
title: Patching and rollback
minutes: 90
type: build
objective: Plan a patch window, apply security updates, and prove a rollback path.
build: Enable unattended security upgrades, run a dry run, snapshot or back up the VM, apply updates, and record the kernel and package changes. Write the rollback and reboot decision.
done_when:
- the dry run and the applied run are both recorded
- the before/after package and kernel versions are in the report
- the rollback or snapshot step is tested, not just described
sources:
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
- title: Debian Administrator's Handbook
  url: https://www.debian.org/doc/manuals/debian-handbook/
  kind: primary
- title: NIST SP 800-123 — server security
  url: https://csrc.nist.gov/pubs/sp/800/123/final
  kind: primary
---

## Why this matters

Patching is the control that closes known vulnerabilities, and the reboot is the
part that takes the service down. The failure modes are boring and expensive: a
held package silently blocks a security fix, `upgrade` refuses to install a new
kernel because it needs a dependency change, the host reboots into a kernel whose
modules are missing, or the snapshot you were counting on was taken while the
database was writing. A patch window is a plan with a rollback that was tested.

## The idea

A patch run has six steps: know the current state, simulate, protect, apply,
verify, decide about the reboot. Each produces an artifact. "Simulate" is
`apt-get -s`; "protect" is a snapshot or a backup; "apply" is the real
transaction; "verify" compares versions and checks `/var/run/reboot-required`;
"decide" is a written sentence about rebooting now, later, or never, with the
reason.

Security updates are a subset of updates. Unattended upgrades on Ubuntu install
from configured origins, which by default are the security pocket and the ESM
channels; everything else waits for a human. A package on hold is invisible to
that process and will stay vulnerable indefinitely.

```bash
apt-get update
apt-get -s dist-upgrade | grep -E '^(Inst|Conf)' | head -40
unattended-upgrade --dry-run -d
cat /var/run/reboot-required 2>/dev/null
apt-mark showhold
```

`dist-upgrade` (or `full-upgrade`) is the honest simulation, because a security
update frequently adds or removes a package, and plain `upgrade` will refuse the
whole change rather than resolve it.

## Build

1. Record the baseline: `uname -r`, `dpkg -l | wc -l`, and `apt list
   --upgradable`.
2. Configure `unattended-upgrades` for security origins, then run
   `unattended-upgrade --dry-run -d` and save the output.
3. Take a snapshot or a backup that you can actually restore, and record how long
   it took.
4. Apply updates with `apt-get dist-upgrade`. Keep the full output.
5. Verify: compare kernel and package versions before and after, check
   `/var/run/reboot-required` and `needrestart -r l`, and list services still
   running against old libraries.
6. Write the reboot decision with a reason and a window, then reboot and confirm
   the host and service come back.
7. Test the rollback: revert the snapshot on a scratch clone of the VM and show
   the pre-patch state returns. Record the wall-clock time.
8. Write `ops/patching.md` with the before/after table, the decision, and the
   tested rollback.

## Stretch

Hold one security package with `apt-mark hold`, show that unattended-upgrades
skips it, then reason about the exposure in the residual-risk format from the
hardening session.

## Traps

> [!WARNING]
> `apt-get upgrade` will not install a new kernel when that requires a new
> dependency, and it exits successfully having done nothing for that package.
> Simulate with `dist-upgrade`, read the list, and do not treat "0 upgraded" as
> "patched".

> [!WARNING]
> A snapshot taken with a database running is crash-consistent at best: the data
> file and the journal are captured at different instants, so the rollback may
> not start. Quiesce the service or dump the database before the snapshot, and
> prove the rollback on a clone rather than on the production host.
