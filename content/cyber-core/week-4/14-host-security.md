---
day: 14
title: Host security
minutes: 90
type: build
objective: Reduce a host's exposure and prove the reduction with commands, not a checklist.
build: >-
  Inventory users, services, listening sockets, and kernel settings on a VM. Remove or disable three
  unnecessary exposures and record before/after evidence.
done_when:
  - "ss and systemctl show the reduced surface"
  - "each removed exposure has a before/after command"
  - "the remaining exposures have an owner or a reason"
sources:
  - title: "NIST — Cybersecurity Framework 2.0"
    url: https://www.nist.gov/cyberframework
    kind: primary
  - title: "Microsoft Learn — security"
    url: https://learn.microsoft.com/training/
    kind: practice
  - title: "Blue Team Labs Online"
    url: https://blueteamlabs.online/
    kind: practice
---

## Why this matters

Every listening socket is a promise you made to the network, whether or not you remember
making it. A default install ships with services nobody asked for, and a host that has
been running for a year has accumulated more.

Hardening is not a checklist you paste into a ticket. It is a before/after comparison on
a specific host, with the commands that prove it, and an owner for everything you chose
to keep.

## The idea

Exposure is reachable plus unnecessary. Measure it at the socket, because the socket is
where the network meets a process: `ss -tulpn` gives you the address, port, process, and
owner. Then trace each socket back to the unit that starts it and the package that
installed it.

Removal beats hiding. A firewall rule in front of an unnecessary service reduces
reachability, but the service is still installed, still patched on somebody's schedule,
and still one misconfiguration away from being exposed again. Stop it, disable it, mask
it, and remove the package if nothing depends on it. Record the layer you changed.

Kernel settings are the same argument one level down: an IP forwarding sysctl or an
unrestricted `ptrace_scope` is an exposure without a socket. Change them in
`/etc/sysctl.d/`, not with `sysctl -w`, or the next reboot undoes the work.

## Build

Use the lab VM and take a snapshot first. Work with a second SSH session open so you can
recover from a mistake without the console.

1. Record the baseline in `baseline/`: `ss -tulpn`, `systemctl list-unit-files --state=enabled`,
   `getent passwd`, `getent group sudo`, and `sysctl -a` filtered to the keys you care
   about (forwarding, `ptrace_scope`, `kptr_restrict`, `dmesg_restrict`, ASLR).
2. For every listening socket, write one line: address, port, process, unit, and who
   needs it. Anything bound to `0.0.0.0` or `::` is reachable from the segment; anything
   bound to `127.0.0.1` is local.
3. Choose three exposures to remove. Good candidates are a print or discovery daemon, a
   legacy service with no owner, an unused database listener, or a service bound to all
   interfaces when only localhost needs it.
4. Remove each one explicitly: `systemctl disable --now <unit>`, then `systemctl mask
   <unit>` so socket activation or a dependency cannot bring it back. If the package is
   unused, remove it and record what depended on it.
5. For anything you keep but narrow, change the bind address in the unit or its config,
   reload, and prove the socket moved. A service on `127.0.0.1:5432` is a different
   exposure from one on `0.0.0.0:5432`.
6. Apply one kernel hardening setting persistently: write a file in `/etc/sysctl.d/`,
   run `sysctl --system`, and show the value before and after with `sysctl <key>`.
7. Re-run the inventory and diff it against `baseline/`. The diff is the evidence:
   the socket is gone, the unit is masked, the package is absent, the sysctl changed.
8. Write `hardening.md` with one row per exposure: what it was, why it was unnecessary,
   the before command and output line, the after command and output line, and the
   rollback step.
9. List what remains and why: owner, purpose, or accepted risk with a review date. An
   exposure with no owner is a finding, not a baseline.

## Stretch

Write a check that fails loudly if the disabled services come back — a small script that
asserts `systemctl is-enabled <unit>` returns `masked` and that the port is absent from
`ss`. Run it from cron or a timer, and make it exit non-zero. Then restore the snapshot
and confirm the check fails, which proves it detects drift.

## Traps

> [!WARNING]
> `systemctl disable` alone is not enough. Socket activation, a path unit, or another
> service's dependency can start the unit again on demand. Mask it and re-check `ss` after
> a reboot, or you will report a reduction that lasted until the next boot.

> [!WARNING]
> Changing `sshd` configuration while your only session is the one you are editing is how
> people lock themselves out of a lab. Keep a second session, run `sshd -t` before
> reloading, and know the console or snapshot path.

> [!WARNING]
> `sysctl -w` changes the running kernel and disappears at reboot. Write the setting to
> `/etc/sysctl.d/` and run `sysctl --system`, then verify the value after a reboot. A
> hardening claim that does not survive a restart is a preference.
