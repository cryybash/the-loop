---
day: 10
title: Boot it and explain it
minutes: 120
type: project
objective: Build the whole image from one script and defend each layer with a log line.
done_when:
  - "`./build.sh` in a clean copy of the tree produces `lab.img`, and that image boots with `-bios` and `-drive` and no `-kernel`"
  - a sabotaged copy — `/init` removed, `FDT` pointing at the wrong file, or the image truncated — is traced to the failing layer in under five minutes, and the log line is quoted
  - "`LAYERS.md` names all six layers, the file that implements each, and the exact boot-log line that proves it"
sources:
  - title: Buildroot manual — build systems and root filesystems
    url: https://buildroot.org/downloads/manual/manual.html
    kind: primary
  - title: U-Boot documentation — usage
    url: https://u-boot.readthedocs.io/en/latest/usage/index.html
    kind: primary
  - title: eLinux wiki — device tree reference
    url: https://elinux.org/Device_Tree_Reference
    kind: practice
---

## Why this matters

A device that boots because of commands you remember is not a deliverable. The
difference between a hobby image and a product is that someone else can rebuild it,
and that a failure names a layer instead of a mood. This capstone is that test: one
script, one image, one document, and a log a stranger can follow.

## The idea

The chain has six layers, each with an owner and a signature in the log:

1. **Firmware** — QEMU's ROM or `-bios`; first line is the U-Boot banner.
2. **Bootloader** — U-Boot plus `extlinux.conf`; it reports what it loaded and where.
3. **Kernel** — `Image` plus `append`; `Booting Linux on physical CPU` and
   `Kernel command line:`.
4. **Device tree** — `qemu-lab.dtb`; the machine model line, and `leq,lab` in
   `/proc/device-tree`.
5. **Root filesystem** — the ext4 partition; its mount line names device and journal.
6. **Init and userspace** — BusyBox `inittab`, `rcS`; `Run /sbin/init as init process`.

```sh
# build.sh — every step idempotent, no host state assumed
make -C linux-6.12 ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- Image
make -C busybox-1.36.1 CONFIG_PREFIX=$PWD/rootfs install
mke2fs -q -t ext4 -d rootfs -L leqroot rootfs.ext4 180M
# ... boot.fat, sfdisk, dd, sha256sum
```

## Build

This is the capstone; budget the full two hours. Work in a fresh copy of your
course tree so nothing hidden is doing the work.

1. Write `build.sh` taking an output path and doing the whole chain: kernel, rootfs
   install, initramfs, ext4, FAT, partition table, `dd`, under `set -euo pipefail`.
2. Add `board/` inputs: `lean.cfg`, `qemu-lab.dtb`, `extlinux.conf`. The script
   reads them; it does not generate them silently.
3. Run it twice from a clean copy. The second run must succeed with the previous
   output deleted, not just overwritten.
4. Boot the result with only `-bios` and `-drive`, and capture the log with `tee`.
5. Sabotage, one at a time, and diagnose each from the log before fixing anything:
   remove `/init` from `rootfs/`; point `FDT` at `Image`; truncate the image to
   100 MiB.
6. For each failure, record the first log line that is wrong, the layer it belongs
   to, and the file you changed. Put the table in `LAYERS.md`.
7. Finish `LAYERS.md`: one row per layer, with the implementing file and the exact
   proving line. If you cannot quote a line, the layer is not proven.
8. Time yourself on the last sabotage. Under five minutes, from boot to named layer,
   is the bar.

## Stretch

Add a second `LABEL` in `extlinux.conf` pointing at a rescue rootfs, and make the
default selectable with a file on the FAT partition. Then delete the first rootfs
and show that the device still boots to something that can repair it. Explain what
your update process would have to guarantee for that to be safe.

## Traps

> [!WARNING]
> A script that only works on the tree where you wrote it has hidden state: a
> previous `.config`, a `rootfs/` full of installed applets, an old `boot.fat`.
> Test in a copy with the outputs deleted, or the first clean build is a surprise.

> [!WARNING]
> The log is evidence only if it is the log from this boot. Reusing an old capture,
> or grepping a buffer that scrolled past, produces a confident wrong answer. `tee`
> every boot into a file named for the image hash.
