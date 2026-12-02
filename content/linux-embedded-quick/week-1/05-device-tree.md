---
day: 5
title: The device tree QEMU hands you
minutes: 75
type: build
objective: Dump the generated device tree, add a node, and prove the kernel read your version.
done_when:
  - "`dtc -I dtb -O dts qemu.dtb` shows a `memory` node, a `psci` node, `pl011@9000000`, and `chosen` with `stdout-path`"
  - booting with `-dtb qemu-lab.dtb` makes `cat /proc/device-tree/leq,lab/leq,message` print your text
  - booting the same kernel and initramfs with the unmodified `qemu.dtb` makes that path disappear, proving the kernel used the file you passed
sources:
  - title: Devicetree specification
    url: https://www.devicetree.org/specifications/
    kind: primary
  - title: Linux kernel documentation — device tree usage model
    url: https://www.kernel.org/doc/html/latest/devicetree/usage-model.html
    kind: primary
  - title: eLinux wiki — device tree reference
    url: https://elinux.org/Device_Tree_Reference
    kind: practice
---

## Why this matters

On a PC the kernel asks the firmware what hardware exists. On an ARM board the
bootloader hands over a data structure that says where the RAM is, which interrupt
controller exists, and which driver owns each device. That is the device tree, and
half of "the kernel doesn't see my hardware" bugs are a wrong node. Dumping,
reading, and changing one property is the difference between guessing and knowing.

## The idea

A device tree is a tree of nodes with properties. Nodes name hardware; the
`compatible` property is the string a driver matches. Properties are typed byte
strings — `reg` is address/length pairs, big-endian in the encoded blob.

QEMU's `virt` machine fabricates a tree at startup and passes its address in `x0`.
That is the tree the kernel actually uses, so it is the one worth editing.
`-machine dumpdtb=file` writes it out; `dtc` converts both ways.

```
/ {
    memory@40000000 { reg = <0x0 0x40000000 0x0 0x20000000>; };
    cpus { ... };
    psci { method = "hvc"; };
    pl011@9000000 { compatible = "arm,pl011"; ... };
    chosen { stdout-path = "/pl011@9000000"; };
};
```

`/chosen/stdout-path` is why every boot since session 1 had console output with no
`console=` argument: the kernel reads it and prefers that UART.

## Build

1. Dump the tree QEMU builds for the machine you have been booting:
   `qemu-system-aarch64 -M virt,dumpdtb=qemu.dtb -cpu cortex-a57 -m 512M -nographic`.
   It writes the file and exits, with no kernel involved.
2. Decompile with `dtc -I dtb -O dts -o qemu.dts qemu.dtb`; find the `reg` matching `-m 512M`.
3. Add a node inside the root node:

```
    leq,lab {
        compatible = "leq,lab";
        leq,message = "hello from the device tree";
    };
```

4. Recompile: `dtc -I dts -O dtb -o qemu-lab.dtb qemu.dts`. Read every warning —
   `unit_address_vs_reg` means you used `@` without a `reg`.
5. Boot the session 4 image with `-dtb qemu-lab.dtb` added to the usual command.
6. In the guest, `cat /proc/device-tree/leq,lab/leq,message`. The string has no
   trailing newline; `hexdump -C` shows the terminating NUL.
7. Reboot with `-dtb qemu.dtb`. `cat` now says no such file: the kernel reads
   whichever blob it is given, and `/proc/device-tree` is that blob.

## Stretch

Change the `memory` node's `reg` to 256 MiB while still passing `-m 512M`, boot,
and compare `dmesg | grep -i "Memory:"`. Explain why the kernel believes the tree.

## Traps

> [!WARNING]
> Break the `reg` or interrupts of the GIC, timer, or UART and the kernel hangs
> before it can print anything. Keep `qemu.dtb` and boot it when an edit goes silent.

> [!WARNING]
> `dtc` compiles almost anything, including addresses that do not exist. Success
> proves syntax, never hardware; only a boot and a probe prove the node.
