---
day: 4
title: Disks, LVM, and mounts
minutes: 90
type: build
objective: Build a loop-backed volume, format it, mount it by UUID, and survive a remount.
build: Create a loop device, put LVM on it, format the logical volume, mount it, and add an fstab entry by UUID. Reboot or remount and prove the mount is stable.
done_when:
- lsblk and pvs/vgs/lvs show the stack you built
- findmnt reports the mount with the UUID source from fstab
- a reboot or umount/mount cycle restores the mount without manual steps
sources:
- title: Kernel documentation
  url: https://www.kernel.org/doc/html/latest/
  kind: primary
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
- title: Debian Administrator's Handbook
  url: https://www.debian.org/doc/manuals/debian-handbook/
  kind: primary
---

## Why this matters

Storage is the part of a host that fails predictably and hurts most. A volume
that mounts by kernel name may not come back after a reboot because the device
order changed. A file system that mounts only because you ran `mount` manually is
a host that boots into an emergency shell the next time. LVM between the disk and
the file system is what lets you grow a volume on a Tuesday without a reinstall,
and UUIDs are what make the mount survive enumeration.

## The idea

The stack is layered, and each layer only sees the one below it. A block device
(disk, partition, or loop file) becomes a physical volume; physical volumes join
a volume group; the group carves out logical volumes; the logical volume carries
a file system; the file system is mounted at a path. `lsblk` shows the device
stack, `pvs`/`vgs`/`lvs` show the LVM layer, `findmnt` shows the mount.

A UUID is a property of the file system, written when you create it. `/etc/fstab`
is read at boot by `systemd-fstab-generator`, which turns each line into a mount
unit. At runtime `mount -a` exercises the same file, so a mistake is cheap now
and expensive at boot.

```bash
truncate -s 2G /srv/lab.img
losetup --find --show /srv/lab.img     # prints the loop device
pvcreate /dev/loop0
vgcreate labvg /dev/loop0
lvcreate --name lablv --size 1G labvg
mkfs.ext4 -L lab /dev/labvg/lablv
blkid /dev/labvg/lablv                 # copy the UUID
```

## Build

1. Make the image file, attach it with `losetup`, and record the loop device
   name and the underlying image path.
2. Create the physical volume, volume group, and a logical volume smaller than
   the group. Show the stack with `lsblk`, `pvs`, `vgs`, and `lvs`.
3. Format the logical volume with a label. Read the UUID with `blkid`.
4. Create the mount point and add one `/etc/fstab` line using
   `UUID=<uuid> /srv/lab ext4 defaults,nofail 0 2`. Explain why `nofail` is
   appropriate here if the loop device itself is not persistent.
5. Run `findmnt --verify` and then `mount -a`. Confirm with `findmnt /srv/lab`
   that the source is the UUID, not `/dev/loop0`.
6. `umount` and `mount /srv/lab`, then reboot or `systemctl daemon-reload`
   followed by a remount, and show the mount returned without manual steps.
7. Write `ops/storage.md` with the stack diagram, the fstab line, the evidence,
   and the one step that would break after a reboot.

## Stretch

Extend the logical volume by 256M, grow the file system online with
`resize2fs`, and show the new size in `df -h` without unmounting. Then explain
what would have been different with a plain partition and no LVM.

## Traps

> [!WARNING]
> A bad `/etc/fstab` line does not fail at edit time; it fails at boot, often
> into an emergency shell on a host you reach only over the network. Always run
> `findmnt --verify` and `mount -a` before rebooting, and keep a console open
> when you touch fstab.

> [!WARNING]
> The loop device is not part of the file system's identity. `mkfs` UUID and
> fstab survive a reboot, but `/dev/loop0` does not exist until something
> attaches the image again, so the mount unit waits and then gives up. Either
> attach the loop in a unit before the mount or say plainly in your notes that
> this lab mount depends on manual setup.
