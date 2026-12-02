---
day: 8
title: Persistent storage
minutes: 75
type: build
objective: Put a data filesystem on a second disk, mount it by label, and prove it survives a reboot.
done_when:
  - "after two boots `/data/boots` reads `2`, and each boot log prints `storage: boot 1` then `storage: boot 2`"
  - with `blank.img` listed before `data.img`, `mount LABEL=leqdata /data` still succeeds while `mount /dev/vda /data` fails
  - '`blkid data.img` on the host prints `LABEL="leqdata"` and an ext4 type, and the blank image has neither'
sources:
  - title: Linux man-pages — mount(8)
    url: https://man7.org/linux/man-pages/man8/mount.8.html
    kind: primary
  - title: Linux kernel documentation — ext4
    url: https://www.kernel.org/doc/html/latest/filesystems/ext4/index.html
    kind: primary
  - title: QEMU documentation — disk images
    url: https://www.qemu.org/docs/master/system/images.html
    kind: practice
---

## Why this matters

An initramfs lives in RAM and forgets everything on power-off. Every product needs
something that does not: logs, calibration, a device key, the record of which slot
booted. The first version is usually "write to /dev/sda1", which works until a second
disk appears or the kernel enumerates differently.

## The idea

Three layers get confused constantly. A **block device** is a disk or partition. A
**filesystem** is a structure written inside one, with a label and a UUID. A
**mount** attaches it to a directory. `mount /dev/vda1 /data` names the device;
`mount LABEL=leqdata /data` names the filesystem, which is what survives reordering.

ext4 journals metadata, so after an unclean power-off it replays the journal and
usually comes back — with the last writes possibly missing. `sync` flushes dirty
pages; a clean unmount is the only real guarantee.

```sh
mkdir -p /data
if mount LABEL=leqdata /data; then
    n=$(cat /data/boots 2>/dev/null || echo 0)
    echo $((n + 1)) > /data/boots && sync
    echo "storage: boot $((n + 1))"
else
    echo "storage: no data disk"
fi
```

The `|| echo 0` matters: on the first boot the file does not exist, and a strict
script would abort the boot over a missing counter.

## Build

1. Make the filesystem on the host, no root needed:
   `truncate -s 64M data.img && mkfs.ext4 -F -L leqdata data.img`.
2. Make a second, unformatted disk: `truncate -s 16M blank.img`.
3. Add the block above to `rootfs/etc/init.d/rcS`, after the proc and sysfs mounts,
   and repack the initramfs.
4. Boot with **both** disks, blank first, so the data disk is not `vda`:

```
qemu-system-aarch64 -M virt -cpu cortex-a57 -m 512M -nographic \
  -kernel linux-6.12/arch/arm64/boot/Image -initrd rootfs.cpio.gz \
  -drive file=blank.img,if=virtio -drive file=data.img,if=virtio
```

5. In the guest, `ls /data`, `cat /data/boots`, `mount | grep data`. The counter is `1`.
6. Power off with `poweroff`, not `Ctrl-A X`: the inittab shutdown line from session
   4 unmounts. Boot again and read `2`.
7. Prove the device name was never the point: `mount /dev/vda /data` fails, because
   `vda` is the blank disk, while `mount LABEL=leqdata /data` works.

## Stretch

Attach two copies of `data.img`. `blkid` shows two filesystems with the same label
and `mount LABEL=leqdata` silently picks one. Decide what your product should do,
then implement the check in `rcS` or move to `PARTUUID=` and say what earns trust.

## Traps

> [!WARNING]
> Device letters are probe order, not identity. Add a disk and `vda` becomes `vdb`;
> a mount by device name fails, or mounts the wrong filesystem.

> [!WARNING]
> `Ctrl-A X` kills QEMU, not the guest: the filesystem stays dirty and the last
> writes are gone. One corrupted counter is a lesson; one config file is an outage.
