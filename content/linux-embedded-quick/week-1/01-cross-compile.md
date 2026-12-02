---
day: 1
title: Cross-compiling for aarch64
minutes: 75
type: build
objective: Cross-compile a static aarch64 binary and an arm64 kernel, and prove both on the host.
done_when:
  - "`file hello` reports `ELF 64-bit LSB executable, ARM aarch64 ... statically linked`, and `qemu-aarch64 ./hello` prints its two lines"
  - the same source built without `-static` fails under `qemu-aarch64 ./hello` with `No such file or directory`, and you can name the missing file
  - "`qemu-system-aarch64 -M virt -kernel Image` reaches `Kernel panic - not syncing: VFS: Unable to mount root fs`, which proves the Image loaded"
sources:
  - title: Linux kernel documentation — kernel build system
    url: https://www.kernel.org/doc/html/latest/kbuild/index.html
    kind: primary
  - title: Buildroot manual — cross-compilation toolchain
    url: https://buildroot.org/downloads/manual/manual.html
    kind: primary
  - title: QEMU documentation — Arm system emulation
    url: https://www.qemu.org/docs/master/system/target-arm.html
    kind: practice
---

## Why this matters

Every embedded product is built on one machine to run on another: an x86_64 host
with your compiler, and a board with no compiler and no shell until you put one
there. If you cannot say which half of that pair a file belongs to, you lose days
to failures one flag from working — and this session builds both artefacts.

## The idea

A cross-compiler emits code for a different machine. The triple names it:
`aarch64-linux-gnu` is 64-bit ARM, Linux ABI, GNU userland. `CROSS_COMPILE` is only
a filename prefix, read from the environment by most embedded build systems.

The split that bites is static versus dynamic. A dynamic binary names not its
libraries but an interpreter, `/lib/ld-linux-aarch64.so.1`, which loads them. In a
root filesystem without it the kernel returns `ENOENT`, and the shell reports "No
such file or directory" for a file plainly there.

```make
CC      := aarch64-linux-gnu-gcc
CFLAGS  := -static -O2 -Wall -Wextra
hello: hello.c
	$(CC) $(CFLAGS) -o $@ $<
```

## Build

Work on Linux x86_64; on macOS, run these steps in a Linux container or VM.

1. Install: `sudo apt install build-essential flex bison libssl-dev libelf-dev bc
   device-tree-compiler gcc-aarch64-linux-gnu qemu-system-arm qemu-user-static cpio
   gzip u-boot-qemu mtools dosfstools e2fsprogs`.
2. Write `lab/hello.c` (one line plus `sizeof(void *)`) and the Makefile above; `make` echoes the command that is the concept.
3. `file hello` says `ARM aarch64` and `readelf -l hello` finds no interpreter.
   Run it with `qemu-aarch64 ./hello`, then drop `-static` and read the failure.
4. Build the kernel — start it early, 10–25 minutes:

```
curl -O https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.12.tar.xz && tar xf linux-6.12.tar.xz && cd linux-6.12
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc) Image
```

5. Boot what you built, with nothing attached (`Ctrl-A X` quits QEMU):

```
qemu-system-aarch64 -M virt -cpu cortex-a57 -m 512M -nographic -kernel arch/arm64/boot/Image
```

It prints boot messages on the emulated PL011 console and panics for lack of a
root filesystem — success, and the `Image` is what sessions 2–9 boot.

## Stretch

Add an `arm-linux-gnueabihf` target and build the same source 32-bit. Use `file`,
`readelf -h`, and `qemu-arm` to explain what changed and what did not — or predict
the differences if that compiler is missing.

## Traps

> [!WARNING]
> `CROSS_COMPILE=aarch64-linux-gnu-` is a prefix, not a program, and the trailing
> dash is part of it. Without it the build uses host `gcc` and the Image is x86_64.

> [!WARNING]
> A missing interpreter looks exactly like a missing file. `No such file or
> directory` for a file `ls` shows is the loader talking. Check `readelf -l`
> before you touch permissions.
