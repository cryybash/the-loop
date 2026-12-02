---
day: 7
title: The boot handoff
minutes: 75
type: build
objective: Boot the kernel through U-Boot by hand and annotate the log with the layer each line proves.
done_when:
  - "`boot-log.txt` contains the U-Boot prompt, a `bytes read` line for both loads, `Booting Linux`, and `Run /sbin/init as init process`"
  - six numbered annotations in the log map its lines to firmware, bootloader, kernel, initramfs, init, and userspace
  - loading `rootfs.cpio.gz` as the kernel makes `booti` print `Bad Linux ARM64 Image magic!`, which the log shows and you can explain
sources:
  - title: U-Boot documentation — usage
    url: https://u-boot.readthedocs.io/en/latest/usage/index.html
    kind: primary
  - title: U-Boot documentation — booti command
    url: https://u-boot.readthedocs.io/en/latest/usage/cmd/booti.html
    kind: primary
  - title: Linux kernel documentation — booting arm64
    url: https://www.kernel.org/doc/html/latest/arch/arm64/booting.html
    kind: primary
---

## Why this matters

`-kernel` is a QEMU convenience no product has. On a board, something must find the
kernel on flash, place it in RAM, describe the memory, and jump — and when the device
fails, the log says which step stopped, if you know what each layer prints.

## The idea

arm64 boot is a contract. `Image` is an uncompressed binary with a 64-byte header;
offset 56 holds the magic `ARM\x64`. The bootloader loads it 2 MiB-aligned, leaves
the MMU and caches off, puts the device tree address in `x0`, and jumps.

The kernel does the rest: page tables, tree parse, driver probe, initramfs unpack,
then `/init` or `/sbin/init`. U-Boot exists because board firmware does not train
DRAM, read eMMC or SD, verify a payload, and give you a shell when it fails. QEMU
supplies the same program with `-bios`, and the chain is: load `Image` and the
initrd, put bootargs in the tree, call `booti`.

## Build

1. Make a FAT image with both artefacts on it:

```
mkfs.vfat -C boot.img 65536 && mcopy -i boot.img Image ::Image
mcopy -i boot.img rootfs.cpio.gz ::rootfs.cpio.gz
```

2. Boot it under U-Boot, capture everything, and press a key at the autoboot prompt:

```
qemu-system-aarch64 -M virt -cpu cortex-a57 -m 512M -nographic \
  -bios /usr/lib/u-boot/qemu_arm64/u-boot.bin \
  -drive file=boot.img,if=virtio 2>&1 | tee boot-log.txt
```

3. Check the disk with `part list virtio 0`, then load and boot explicitly:

```
setenv kaddr 0x40400000
setenv raddr 0x48000000
load virtio 0:1 ${kaddr} Image
load virtio 0:1 ${raddr} rootfs.cpio.gz
setenv bootargs console=ttyAMA0
booti ${kaddr} ${raddr} ${fdtcontroladdr}
```

4. The kernel starts, unpacks the initramfs, reaches the session 4 console. Then
   annotate `boot-log.txt` with six layers: the U-Boot banner, the two loads, the
   bootargs, `Booting Linux on physical CPU`, `Run /sbin/init as init process`.
5. Break it: load `rootfs.cpio.gz` to `${kaddr}` and `booti ${kaddr}`. `Bad Linux
   ARM64 Image magic!` is U-Boot checking offset 56 before trusting anything.

## Stretch

Put an `extlinux/extlinux.conf` on the FAT image with the same kernel, initrd, and
append values, let U-Boot autoboot, and compare it with what you typed by hand.

## Traps

> [!WARNING]
> Load addresses are not arbitrary. Overlap the initrd with the kernel or U-Boot and
> you get an LMB reservation error, or a kernel that dies in the decompressor.

> [!WARNING]
> `go` jumps without the boot contract: no header check, no `x0`, no arguments. An
> `Image` started with `go` hangs silently. Use `booti` for a raw arm64 `Image`.
