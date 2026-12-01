---
day: 1
title: Hardware recon
minutes: 90
type: build
objective: Identify the debug header on a board you own and get an interactive console.
cold_open: 1
done_when:
  - The pinout is verified with continuity and a multimeter, not guessed
  - The boot log is saved and readable
  - You can name the SoC family and bootloader from the log
sources:
  - title: Bootlin — free embedded Linux training
    url: https://bootlin.com/docs/
    kind: primary
  - title: Bootlin embedded Linux slides — boot and console
    url: https://bootlin.com/doc/training/embedded-linux/embedded-linux-slides.pdf
    kind: primary
  - title: DVRF — a router firmware target for later sessions
    url: https://github.com/praetorian-inc/DVRF
    kind: practice
---

## Why this matters

The cheapest win in embedded security is not a exploit. It is four pins and a
USB adapter: a UART console that prints the boot log and often drops you into
U-Boot, or straight into a root shell with no password at all. Vendors leave
these pads on the board because they used them in the factory, and they rarely
remove them for production.

A console also makes everything later in this course possible. You need it to
interrupt boot, read the kernel command line, see which filesystem is mounted,
and recover the device after you inevitably break something. Do this session on
hardware you own. A second-hand router from a thrift shop is the best fifteen
dollars you will spend in this path.

## The idea

A board is a datasheet puzzle with solder on it. You are looking for a row of
three to six plated holes or bare pads near the SoC, usually labelled `J1`,
`CON1`, `TP3`, or nothing at all. Four of them are almost always UART: ground,
power, transmit, receive.

Do not guess the order. Measure it:

- **Ground** has continuity to the USB shell, the shield can, or the ground ring
  of the power jack. A multimeter in continuity mode beeps.
- **VCC** sits at a steady 3.3 V (sometimes 5 V or 1.8 V) against that ground
  while the board is powered.
- **TX** moves. At boot it bursts data; a multimeter shows a fluctuating voltage,
  a scope or logic analyser shows clean square waves. TX is the pin the board
  talks on, so it is the one you connect to your adapter's RX.
- **RX** is quiet until you type. If you have two candidates left after finding
  ground, power, and TX, the other one is RX.

UART here is **3.3 V TTL**, not RS-232. RS-232 swings ±12 V and will destroy the
SoC. Use a USB-TTL adapter with a 3.3 V jumper, never a DB9 serial port.

Baud is usually 115200 8N1. If you get plausible bytes with the high bit set or
garbage that repeats, try 57600, 38400, then 9600. Once you have text, the boot
log tells you the SoC family, the bootloader (U-Boot, CFE, RedBoot), the kernel
command line, the flash layout, and whether the console is `root`.

JTAG and SWD are the other debug interfaces, and they are a different tool: they
halt the CPU and read memory directly. More power, more ways to brick the board,
and usually not needed on day one. Find the pads, photograph them, and leave them
alone until you have a reason.

```bash
dmesg | tail -5                      # which /dev/ttyUSBn appeared
sudo picocom -b 115200 -g boot.log /dev/ttyUSB0
# if it is garbage: try 57600, 38400, 9600
# exit picocom with Ctrl-A then Ctrl-X
```

## Build

Use a board you own, or the lab image and hardware provided with this course.
Never a device you do not own, and never one still under warranty you care about.

1. Unplug power. Photograph both sides of the board at high resolution, then read
   every silkscreen label near the SoC and the headers. Write down candidates
   before touching anything.
2. With the board unpowered, find ground: continuity from each candidate pad to
   the USB shell or a known ground test point. Mark it.
3. Power the board from its normal supply and measure each remaining pad against
   ground. Record voltages. Identify the steady 3.3 V rail and the pin that
   twitches at boot — that twitch is TX.
4. Solder a header, or use a pogo/clip if you do not want to solder. Unplug
   before soldering, and never work on a board with a mains power supply
   connected. If the device has an internal PSU, stop and use a different device.
5. Connect the adapter: adapter RX to board TX, adapter TX to board RX, grounds
   tied together. Do **not** connect the adapter's VCC if the board is already
   powered. Set the adapter to 3.3 V.
6. Open the port at 115200 with logging on (`picocom -g boot.log`), then power
   the board. If you see text, save it before you touch anything. If you see
   nothing, swap TX/RX once and retry; if you see noise, work through the baud
   list.
7. In the log, find the SoC, the bootloader banner, the kernel command line, and
   the console prompt. Try interrupting the bootloader countdown — read the
   prompt first, and do not change a variable until you have written down the
   current value.

Write `recon.md`: board model, SoC, pinout table with measured voltages, baud,
bootloader, and a note on whether you have root. That page is the first artifact
of the assessment.

## Stretch

Put a logic analyser on TX and decode the boot traffic passively — no adapter
transmitting, just listening. Measure the shortest pulse to confirm the baud rate
mathematically, and decode one line by hand. Being able to prove the baud from the
waveform is the difference between "I tried 115200 and it worked" and "I know why
115200 is correct".

## Traps

> [!WARNING]
> RS-232 is not TTL. A real serial port swings ±12 V and will kill a 3.3 V UART.
> Use a USB-TTL adapter, check its voltage jumper, and never connect a DB9 port
> to a header you have not identified.

> [!WARNING]
> No common ground, no console. And if both the board and the adapter supply
> power, you have two regulators fighting each other. Tie grounds, leave the
> adapter's VCC disconnected on a self-powered board, and swap TX/RX only after
> checking the ground.

> [!WARNING]
> Read before you write. The bootloader will happily let you erase the environment
> or the flash, and there is often no recovery header. Dump and record the current
> values first, keep a copy of the firmware, and assume every write is permanent
> until you have proved otherwise.
