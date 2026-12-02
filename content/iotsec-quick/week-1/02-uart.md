---
day: 2
title: Find the UART console
minutes: 75
type: build
objective: Locate the UART header on an owned board and capture a readable boot log at the correct baud rate.
done_when:
  - "`02-uart/uart.log` holds a boot log with a shell prompt or a documented stop point, and the file header records the baud rate, adapter, and board"
  - "GND is confirmed by continuity to a known ground before any adapter pin touches the board, and idle voltage is measured rather than assumed"
  - "a pad that stays at 0 V or produces no readable text is marked not-UART with the evidence, instead of being forced"
sources:
  - title: OpenWrt — serial console
    url: https://openwrt.org/docs/techref/hardware/port.serial
    kind: primary
  - title: Linux kernel — serial console
    url: https://www.kernel.org/doc/html/latest/admin-guide/serial-console.html
    kind: primary
  - title: OpenWrt — run OpenWrt in QEMU
    url: https://openwrt.org/docs/guide-user/virtualization/qemu
    kind: practice
---

## Why this matters

The UART console is the cheapest way past a locked web UI. A board that prints
its boot log will usually name the SoC, the bootloader, the flash layout, and
whether it drops to a root shell when you press a key. It is also the recovery
path when a later experiment leaves the device unreachable.

## The idea

UART is asynchronous serial: two data lines, no clock, both sides agree on a baud
rate. An idle line sits at logic high, usually 3.3 V but sometimes 1.8 V. A start
bit pulls it low, eight data bits follow, and a stop bit returns it high. Get the
baud wrong and the framing slips, so you see plausible garbage rather than nothing.

```text
device TX  ──────► adapter RX
device RX  ◄────── adapter TX     (optional for listening)
device GND ─────── adapter GND    (always)
device VCC ─────── leave alone
```

UART pads sit in a cluster of three to five near the SoC, often unpopulated and
sometimes labelled `J1`, `TP4`, `TX`, `RX`, `GND`. TX is an output and idles high;
RX is a pulled-up input, so a voltmeter may show the same voltage on both. Listen
on one candidate at a time instead of trusting the label.

Try 115200 first, then 57600 and 38400. Power-cycle the board and watch for a
coherent line; printable but wrong text means the right pin and the wrong rate.

## Build

1. Power off, unplug, photograph the board, and measure the candidate pad pitch.
2. In continuity mode, find ground: USB shield, regulator tab, or a screw boss
   tied to the plane. Then measure each candidate in voltage mode while powered.
   A steady 3.3 V or 1.8 V is TX or a pull-up; 0 V is likely ground.
3. Connect adapter GND first, then adapter RX to one candidate. Leave adapter TX
   disconnected. Never connect VCC: the board is powered, and two supplies fight.
4. Open and log the port: `picocom -b 115200 -g 02-uart/uart.log /dev/ttyUSB0`.
   Exit with `Ctrl-A Ctrl-X`. Use a level shifter if the adapter is 5 V logic.
5. Power-cycle the board. Readable text means the rate is right. Garbage means
   try 57600 and 38400; silence means the next candidate pad. Record every
   attempt, including failures, in `02-uart/notes.md`.
6. At the bootloader countdown, press a key once and see whether you get a
   prompt. At the kernel banner, note the console device and rootfs. At a login
   prompt, stop: the log is the artifact, and passwords are session 06.
7. Write a header into `uart.log`: board, adapter, pin mapping, baud, date, and
   power-cycle method. A log with no provenance is a rumour.

If you have no board, or refuse to risk the one you have, use the QEMU substitute
from the OpenWrt guide: boot the x86 combined image with
`qemu-system-x86_64 -m 256 -drive file=openwrt.img,format=raw -nographic | tee
02-uart/uart.log`. That captures a real boot log and console; it does not teach
pad identification, so note that limitation in the header.

## Stretch

Interrupt U-Boot and run `printenv` without changing anything. `bootcmd`,
`bootargs`, and `serverip` show how the board boots and whether recovery is open.

## Traps

> [!WARNING]
> Connecting the adapter's VCC back-feeds two power supplies. At best the device
> misbehaves; at worst you kill the SoC. Connect GND, TX, and RX only.

> [!WARNING]
> Garbage on the console does not mean the pad is dead. A single wrong baud rate
> turns every byte into noise. Try the three common rates before moving the probe.
