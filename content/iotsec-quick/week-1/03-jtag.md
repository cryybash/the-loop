---
day: 3
title: Debug headers and halted CPUs
minutes: 75
type: build
objective: Identify a board's debug header and prove access by halting the CPU and reading memory.
done_when:
  - "`03-debug/debug-map.md` names each candidate header, its pin count and pitch, and the datasheet, continuity, or voltage evidence for every pin it claims"
  - "a saved transcript shows the core halted, registers read, memory read from a named address, and the core resumed"
  - "a header you cannot identify is marked `unknown` with the failed checks, and a locked target is recorded as locked rather than bypassed"
sources:
  - title: OpenOCD — user guide
    url: https://openocd.org/doc/html/index.html
    kind: primary
  - title: Zephyr — debugging host tools
    url: https://docs.zephyrproject.org/latest/develop/flash_debug/host-tools.html
    kind: primary
  - title: QEMU — GDB stub
    url: https://www.qemu.org/docs/master/system/gdb.html
    kind: practice
---

## Why this matters

A debug port is a root shell that survives reinstallation. It can halt the CPU,
read RAM and flash, set breakpoints, and often unlock protected flash. Vendors
leave it on dev boards and forget it on products, which is why "debug interface
accessible" recurs. Proving which pads are which is the work.

## The idea

JTAG is a four-wire scan interface built around a state machine called the TAP.
`TCK` clocks it, `TMS` walks the state machine, `TDI` shifts data in, and `TDO`
shifts data out. Multiple chips can share the chain, each with an ID code. SWD is
the two-wire ARM alternative: `SWCLK`, `SWDIO`, ground, and a reference voltage.
Both stop the core and let you look inside.

```text
JTAG:  TCK  TMS  TDI  TDO  (TRST optional)  GND  VREF
SWD:   SWCLK  SWDIO                        GND  VREF
```

Headers are usually 2.54 mm or 1.27 mm pitch, in 4, 6, 10, or 20 pins. The
10-pin Cortex debug and 20-pin JTAG headers have standard pinouts, so a magnifier
and a datasheet may be enough. Otherwise find ground by continuity, measure VREF,
and look for a pin that toggles or pulls up. Never inject voltage to see what
happens.

The proof is a halt: the core stops and you read a register and a memory word.
If it refuses with a readout-protection error, you found a control working.

## Build

1. Power off and photograph both sides. List every header and pad cluster with
   pin count and pitch, marking those near the SoC and those with a label.
2. Find ground by continuity to the USB shield or a regulator tab. Measure VREF
   on the candidate header. Confirm the logic level before connecting a probe.
3. Look up the SoC and header in the datasheet or schematic. A standard 10-pin
   Cortex header has a known pinout; a row of four unlabelled pads does not.
4. With a probe, run OpenOCD for your SoC:
   `openocd -f interface/cmsis-dap.cfg -f target/stm32f1x.cfg \
   -c "init; scan_chain; shutdown"`. An ID code response is evidence.
5. Connect the server and halt: `telnet localhost 4444`, then `halt`, `reg`,
   `mdw 0x08000000 8`, `resume`, `shutdown`. Save the transcript to
   `03-debug/openocd.txt` with the address and why it is valid. Do not write flash.
6. If the target reports readout protection, record the exact message and stop.
   The control is working; defeating it is a different risk budget.
7. No hardware? Use QEMU as the debug-access substitute: start a machine with
   `-s -S`, connect `gdb-multiarch`, then run `target remote :1234`,
   `info registers`, `x/8xw 0x40000000`, and `detach`. Save the session and say
   that this proves halt-and-read, not header identification.

`debug-map.md` has a row per pin: header, pin, signal, evidence, confidence.
Confidence is `datasheet`, `measured`, or `guess`; a guess cannot ground a finding.

## Stretch

Read the chip's ID code and look up the corresponding part in the datasheet.
Then compare it with the marking on the package. A mismatch means you are on the
wrong header or the wrong target file, and every later conclusion is suspect.

## Traps

> [!WARNING]
> Probe VREF is a reference, not a supply. 5 V into a 1.8 V target, or two
> supplies tied together, can kill the SoC before you learn anything.

> [!WARNING]
> Halting mid-write, or erasing flash to "unlock" it, can leave the device
> unbootable. Read only until you have a tested backup and recovery path.
