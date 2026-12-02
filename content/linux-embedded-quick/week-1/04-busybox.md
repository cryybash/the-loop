---
day: 4
title: BusyBox as the userspace
minutes: 75
type: build
objective: Replace the hand-written init with BusyBox and get an interactive shell on the console.
done_when:
  - boot reaches `Please press Enter to activate this console`, Enter gives a `/ #` prompt, and `busybox | head -1` prints the BusyBox version
  - "`busybox --list | wc -l` reports over 300 applets, and `file rootfs/bin/busybox` says statically linked"
  - with an inittab entry naming `/dev/ttyS0`, init respawns a console that cannot open and you never get a prompt; the default console entry restores it
sources:
  - title: BusyBox — project home and applet list
    url: https://busybox.net/
    kind: primary
  - title: BusyBox — command help for every applet
    url: https://busybox.net/downloads/BusyBox.html
    kind: primary
  - title: Buildroot manual — root filesystem and BusyBox
    url: https://buildroot.org/downloads/manual/manual.html
    kind: practice
---

## Why this matters

A root filesystem with one binary is a boot test, not a system. You need `sh`,
`mount`, `ls`, `ps`, `dmesg`, and a hundred small things before you can debug
anything on the target. BusyBox packs all of them into a few hundred kilobytes,
and its `init` is a working implementation of yesterday's contract.

## The idea

BusyBox is one executable that behaves like many programs. It looks at `argv[0]`
— the name it was invoked as — and dispatches to the matching applet. Installation
is therefore just symlinks: `/bin/ls -> busybox`. Call it as `busybox ls` and the
same code runs.

```sh
/etc/inittab
::sysinit:/etc/init.d/rcS     # run once, before anything else
::askfirst:-/bin/sh           # console shell, waits for Enter
::ctrlaltdel:/sbin/reboot
::shutdown:/bin/umount -a -r
```

The second field is the tty, relative to `/dev`. Empty means `/dev/console`, which
is the console the kernel was told about. The leading `-` on the shell makes it a
login shell, so `/etc/profile` is read.

Build it static. The rootfs has no libc, and a dynamic BusyBox fails like the
dynamic `hello` did: `No such file or directory` for a file that exists.

## Build

1. Fetch and unpack `https://busybox.net/downloads/busybox-1.36.1.tar.bz2`, then
   `make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig`.
2. In `make menuconfig` → Settings → *Build static binary*, or set `CONFIG_STATIC=y`
   in `.config` and run `make oldconfig`.
3. Build and install into the session 2 tree: `make -j$(nproc) && make CONFIG_PREFIX=$PWD/../rootfs install`.
4. Delete the old init: `rm rootfs/init`. The kernel tries `/init` before
   `/sbin/init`, so a leftover binary from session 3 silently wins.
5. Write `/etc/inittab` as above and `/etc/init.d/rcS`:

```sh
#!/bin/sh
mount -t proc proc /proc
mount -t sysfs sysfs /sys
hostname leq
echo "leq rootfs up"
```

6. `chmod 0755 rootfs/etc/init.d/rcS`, repack, and boot the same QEMU command.
7. Press Enter at `Please press Enter to activate this console`; `busybox | head
   -1`, `mount`, and `dmesg | tail` should all work.

## Stretch

Add `::respawn:/sbin/getty -L ttyAMA0 115200 vt100` beside the askfirst entry, if
this BusyBox was built with `getty`. Compare `askfirst` and `respawn`: which one
ships on a device, and which leaves a root shell on the console?

## Traps

> [!WARNING]
> A leftover `/init` shadows BusyBox entirely: you edit inittab and see the old
> behaviour forever. The kernel tries `/init` before `/sbin/init`; delete it.

> [!WARNING]
> An inittab console that does not exist — `ttyS0` on a machine with only
> `ttyAMA0` — makes init respawn a console it cannot open. You get an endless
> retry and no prompt, with nothing obviously wrong in the config.
