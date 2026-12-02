---
day: 1
title: Boot sequence and targets
minutes: 90
type: build
objective: Trace a host from firmware to the login target and name the file that controls each stage.
build: "Record firmware, bootloader, kernel, initramfs, and init. Find the kernel command line and default target. In a VM, add a temporary kernel argument and verify it after reboot, then remove it."
done_when:
- the boot-chain table cites /proc/cmdline, /proc/1/comm, and systemctl get-default
- systemd-analyze blame top five are recorded with times and one explanation each
- the temporary kernel argument appears after reboot and is removed cleanly
sources:
- title: Kernel documentation
  url: https://www.kernel.org/doc/html/latest/
  kind: primary
- title: systemd manual
  url: https://www.freedesktop.org/software/systemd/man/latest/
  kind: primary
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
---

## Why this matters

When a host does not come back after a change, you need to know which stage failed:
firmware, bootloader, kernel, initramfs, or the first userspace target. Those stages
live in different files and leave different evidence. A boot chain you can draw from
memory turns "it won't boot" into a specific question and a specific log.

## The idea

The firmware selects a boot entry. The bootloader loads a kernel and an initramfs.
The kernel mounts the initramfs, finds the real root, and executes PID 1. On a
systemd host, PID 1 reads units and reaches a target such as `multi-user.target`.
The kernel command line is the contract between the bootloader and the kernel; the
default target is a systemd symlink, not a file you edit in place.

```bash
cat /proc/cmdline                 # what the kernel was told
cat /proc/1/comm                  # PID 1
systemctl get-default             # the target
systemd-analyze                   # firmware, loader, kernel, userspace
systemd-analyze blame | head     # slow units
journalctl -b -p err              # this boot's errors
```

`systemd-analyze critical-chain` shows the dependency path that delayed boot. A slow
unit is not necessarily on the critical path. `journalctl -b -1` reads the previous
boot if persistent storage is enabled.

## Build

Work in a VM you can rebuild.

1. Record the firmware type, bootloader, kernel version, initramfs, and PID 1.
2. Draw the chain and name the file or command that controls each stage.
3. Run `systemd-analyze` and `systemd-analyze blame`. Record the top five and mark
   which are on the critical chain.
4. Add a temporary kernel argument in the bootloader. Reboot, confirm it in
   `/proc/cmdline`, then remove it.
5. Read `journalctl -b -p err` and explain one entry or state that there were none.
6. Write `ops/boot.md` with the chain, the timings, and the rollback step for the
   kernel argument.

Do not edit the bootloader on a host you cannot console into.

## Stretch

Add a custom systemd target that pulls in two services and set it as the default in
a VM. Explain why a target is a grouping, not a script.

## Traps

> [!WARNING]
> `systemctl enable` creates a symlink; it does not start the unit. A boot failure
> can be an enabled unit that cannot start, not a broken kernel.

> [!WARNING]
> A kernel argument added in the running system disappears at reboot. Edit the
> bootloader entry or a persistent config file, and record which one.

> [!WARNING]
> `journalctl` without `-b` mixes boots. Always anchor a boot investigation to a
> boot ID when more than one boot is in the journal.
