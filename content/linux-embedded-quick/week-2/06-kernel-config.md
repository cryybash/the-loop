---
day: 6
title: Trimming the kernel config
minutes: 75
type: build
objective: Apply a config fragment, resolve its dependencies, and prove the running kernel matches the file you built.
done_when:
  - after the merge, `.config` contains `# CONFIG_NET is not set` and `# CONFIG_DRM is not set`
  - the rebuilt `Image` is smaller than session 1's, and in the guest `zcat /proc/config.gz | grep CONFIG_NET` shows it unset while `dmesg | grep -c "NET: Registered"` prints 0
  - "`CONFIG_DRM_VIRTIO_GPU=y` from your fragment is absent from the resolved `.config`, and `board/config-notes.md` explains which dependency removed it"
sources:
  - title: Linux kernel documentation — Kconfig language
    url: https://www.kernel.org/doc/html/latest/kbuild/kconfig-language.html
    kind: primary
  - title: Linux kernel documentation — kernel build system
    url: https://www.kernel.org/doc/html/latest/kbuild/index.html
    kind: primary
  - title: Buildroot manual — configuring the kernel
    url: https://buildroot.org/downloads/manual/manual.html
    kind: practice
---

## Why this matters

A defconfig is a maintainer's default for a whole architecture and enables drivers
for boards you will never ship. Every option is flash space, boot time, and attack
surface. On a product you keep a small fragment beside your board files, merge it,
and prove the running kernel came from it — a kernel that boots is not evidence
that it booted with *your* configuration.

## The idea

`.config` is output, not input. Kconfig reads symbol definitions and dependencies,
then resolves your choices into a consistent set. A symbol whose dependency is off
cannot be on, no matter what you wrote. `olddefconfig` fills anything you did not
answer with its default and is the step that makes the file consistent again.

A fragment uses `.config` syntax. `merge_config.sh` appends it and warns on
overrides; it does not resolve dependencies. Hence two steps, and fragments lose
in the second one:

```
scripts/kconfig/merge_config.sh -m .config board/lean.cfg
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
grep -E 'CONFIG_NET|CONFIG_DRM' .config     # the truth
```

`CONFIG_IKCONFIG_PROC` (on in arm64 defconfig) embeds the resolved config in the
kernel, so `/proc/config.gz` in the guest is the same file you compiled. That is
the only honest check that the running kernel is yours.

## Build

1. Save state: `cp .config .config.defconfig`, and record `stat -c %s arch/arm64/boot/Image`.
2. Write `board/lean.cfg`:

```
# CONFIG_NET is not set
# CONFIG_DRM is not set
CONFIG_DRM_VIRTIO_GPU=y
```

3. Merge without building: `scripts/kconfig/merge_config.sh -m .config board/lean.cfg`.
4. Resolve: `make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig`.
5. Grep the three symbols. `DRM_VIRTIO_GPU` is not set: it depends on `DRM`, which
   you just disabled. Write that down in `board/config-notes.md`.
6. Build `Image`, compare sizes, and boot the session 5 command with the new kernel
   and your device tree.
7. In the guest: `/proc/config.gz` exists, `CONFIG_NET` is unset there,
   `dmesg | grep -c "NET: Registered"` is 0, and `ls /sys/class/net` is empty.
8. Boot the old kernel and run the same checks. The difference is the artifact; a
   size number alone is not.

## Stretch

Add `# CONFIG_BLK_DEV_INITRD is not set` in a second fragment, rebuild, and boot
with `-initrd`. Explain the panic, then remove the line: a symbol that is fine for
the final image can be fatal for the one you are debugging with.

## Traps

> [!WARNING]
> `merge_config.sh` and `scripts/config` write what you asked for; the kernel only
> obeys the resolved `.config`. Never trust the fragment — grep the result, and
> grep `/proc/config.gz` on the target.

> [!WARNING]
> Running `make defconfig` again regenerates `.config` from scratch and wipes your
> fragment. If a setting "reverts", check your command history before you debug
> Kconfig.
