---
day: 2
title: Packing a root filesystem
minutes: 75
type: build
objective: Assemble a minimal root filesystem and boot it from an initramfs archive.
done_when:
  - "`zcat rootfs.cpio.gz | cpio -itv` lists `init`, `dev/`, `proc/`, `sys/`, and `file rootfs/init` reports a static aarch64 executable"
  - the boot log shows `Run /init as init process`, your program's line, and then `Attempted to kill init!`, which you can explain in one sentence
  - with the exec bit removed from `init`, the same boot ends in `No working init found`; restoring the bit brings the first log back
sources:
  - title: Linux kernel documentation — ramfs, rootfs and initramfs
    url: https://www.kernel.org/doc/html/latest/filesystems/ramfs-rootfs-initramfs.html
    kind: primary
  - title: Linux kernel documentation — initrd
    url: https://www.kernel.org/doc/html/latest/admin-guide/initrd.html
    kind: primary
  - title: QEMU documentation — invocation
    url: https://www.qemu.org/docs/master/system/invocation.html
    kind: practice
---

## Why this matters

Before a board can run your application it needs a filesystem: a `/` with the
directories programs expect and one program the kernel can start. That filesystem
ships inside the firmware image and is the first thing to break when a release is
cut badly. Build one by hand once and you own the fastest debug loop here.

## The idea

The kernel's own root filesystem is `rootfs`, a ramfs that is always mounted. An
initramfs is a compressed `cpio` archive the kernel unpacks into it, then executes
`/init` as PID 1. No block driver, no partition table, no `root=` — the archive
*is* the filesystem, held in RAM.

Two rules: the archive must be `newc` or `crc` cpio, and `/init` must be executable
at the archive root, or the kernel falls through conventional paths and gives up.

```
rootfs/
├── init          # static binary, mode 0755
├── dev/  proc/  sys/  tmp/
└── etc/
```

An empty mount point still matters; device nodes do not, because the kernel
mounts `devtmpfs` at `/dev` when `CONFIG_DEVTMPFS_MOUNT=y`, which arm64 defconfig
sets.

## Build

1. Make `rootfs/` with the five directories above, copy the static `hello` from
   session 1 to `rootfs/init`, and `chmod 0755 rootfs/init`.
2. Pack it from inside the tree, so paths are relative to `/`:

```
cd rootfs && find . -print0 | cpio --null -o -H newc | gzip -9 > ../rootfs.cpio.gz
```

3. List what you packed with `zcat rootfs.cpio.gz | cpio -itv`; every name
   starting with `./` is correct.
4. Boot the kernel from session 1 with the archive and nothing else:

```
qemu-system-aarch64 -M virt -cpu cortex-a57 -m 512M -nographic \
  -kernel linux-6.12/arch/arm64/boot/Image -initrd rootfs.cpio.gz
```

5. The log shows `Unpacking initramfs...`, `Run /init as init process`, your
   program's output, then a panic: PID 1 exiting is a panic by definition.
6. Break it on purpose: `chmod -x rootfs/init`, repack, boot. The kernel falls
   through `/init`, `/sbin/init`, `/etc/init`, `/bin/init`, `/bin/sh` and reports
   `No working init found`. Restore the bit; later sessions keep adding to this tree.

## Stretch

Add `etc/motd` and a program that prints it, then pack twice — with and without
`cpio --owner=0:0`. Compare the uids in `cpio -itv` and explain the difference.

## Traps

> [!WARNING]
> Run `cpio` from the parent directory and the archive holds `rootfs/init`, not
> `./init`. The kernel looks for `/init`, finds nothing, and reports `No working
> init found` while the archive looks perfectly fine in a listing.

> [!WARNING]
> The archive is a build artefact, not a directory. Edit `rootfs/`, forget to
> repack, and you debug the previous boot. Repack in the same command that boots.
