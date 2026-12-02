---
day: 9
title: One flashable image
minutes: 75
type: build
objective: Assemble the boot files and root filesystem into one disk image that boots with no -kernel.
done_when:
  - "`file lab.img` reports a DOS/MBR boot sector and `sfdisk -d lab.img` shows partitions at sectors 2048 and 133120"
  - booting with `-bios u-boot.bin` and `-drive file=lab.img`, and no `-kernel`, reaches the console, and `cat /etc/leq-release` prints your string
  - a copy truncated to 100 MiB fails at the root mount with an ext4 superblock error, and you can point at the log line
sources:
  - title: U-Boot documentation — usage and bootstd
    url: https://u-boot.readthedocs.io/en/latest/usage/index.html
    kind: primary
  - title: Buildroot manual — root filesystem images
    url: https://buildroot.org/downloads/manual/manual.html
    kind: practice
  - title: QEMU documentation — disk images
    url: https://www.qemu.org/docs/master/system/images.html
    kind: practice
---

## Why this matters

Everything so far has been assembled by the QEMU command line: kernel here, initramfs
there, device tree by hand. A product ships one file that a factory tool writes to
eMMC or an SD card; if you cannot build it, you cannot reproduce a customer's device.

## The idea

An image is the bytes of a medium, in order. The first sector holds a partition table
and each filesystem starts at the absolute offset recorded there, so writing those
bytes to a card reproduces the disk exactly — no installer, no tools on the target.

The boot chain lives inside the image: U-Boot reads the FAT partition, finds
`extlinux.conf`, loads kernel and tree, and uses its `append` line. Nothing points home.

## Build

1. Add the release marker: `echo "leq 1.0" > rootfs/etc/leq-release`.
2. Build the root filesystem without mounting anything: `mke2fs -q -t ext4 -d rootfs -L leqroot rootfs.ext4 180M`.
3. Build the boot partition and fill it:

```
mkfs.vfat -C -F 32 -n BOOT boot.fat 65536
mcopy -i boot.fat Image qemu-lab.dtb ::
mmd -i boot.fat ::extlinux
mcopy -i boot.fat extlinux.conf ::extlinux/extlinux.conf
```

4. Write `extlinux.conf` with `DEFAULT lab`, `LABEL lab`, `KERNEL /Image`,
   `FDT /qemu-lab.dtb`, `APPEND console=ttyAMA0 root=/dev/vda2 rootwait rw`.
5. Lay out and fill the image. The offsets are the contract:

```
truncate -s 256M lab.img
sfdisk lab.img <<'EOF'
label: dos
start=2048, size=131072, type=c, bootable
start=133120, type=83
EOF
dd if=boot.fat    of=lab.img bs=1M seek=1  conv=notrunc
dd if=rootfs.ext4 of=lab.img bs=1M seek=65 conv=notrunc
```

6. Boot with no `-kernel` and no `-initrd` (run `bootflow scan -lb` if U-Boot stops
   at its prompt):

```
qemu-system-aarch64 -M virt -cpu cortex-a57 -m 512M -nographic \
  -bios /usr/lib/u-boot/qemu_arm64/u-boot.bin -drive file=lab.img,if=virtio
```
7. In the guest, `cat /etc/leq-release` and `cat /proc/device-tree/leq,lab/leq,message`.
   Then boot a copy elsewhere and a copy truncated to 100 MiB; record both results.

## Stretch

Build twice and compare `sha256sum lab.img`: ext4 writes a UUID and timestamps, FAT
its own. Pin `mke2fs -U` and `SOURCE_DATE_EPOCH` and see what you can match.

## Traps

> [!WARNING]
> The `dd of=` target is a whole device, not a partition. `/dev/sdb1` gives a dead
> card, and the wrong disk is destroyed. `lsblk` first, every time.

> [!WARNING]
> Partition offsets are in 512-byte sectors; `dd` uses your `bs`. `seek=1` with
> `bs=1M` is sector 2048. Get it wrong and `sfdisk -d` looks right while the
> filesystem sits somewhere else.
