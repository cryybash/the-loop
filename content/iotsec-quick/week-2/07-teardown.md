---
day: 7
title: Teardown and reassembly
minutes: 75
type: build
objective: Run a repeatable teardown that preserves evidence and returns the device to its original state.
done_when:
  - "`07-teardown/log.md` records timestamped steps, photo filenames, tools used, and a SHA-256 for every dumped or extracted artefact"
  - "the device or VM disk is restored to its baseline and boots, or the failure is documented with the step that caused it, and the closeout checklist is signed"
  - "a step that voids warranty or breaks a tamper seal is recorded before it is taken, and the authorisation line names the owner"
sources:
  - title: NIST SP 800-86 — integrating forensic techniques into incident response
    url: https://csrc.nist.gov/pubs/sp/800/86/final
    kind: primary
  - title: OWASP FSTM — firmware security testing methodology
    url: https://github.com/scriptingxss/owasp-fstm
    kind: primary
  - title: iFixit — repair guides
    url: https://www.ifixit.com/Guide
    kind: practice
---

## Why this matters

A teardown you cannot reverse is a destructive test, and a finding you cannot
reproduce is an anecdote. The log lets a colleague check your work, and the
reassembly lets you keep using the device when the ticket, warranty claim, or
second look arrives six months later.

## The idea

Treat the device as a scene and as a machine at the same time. As a scene, every
action is recorded before it happens: time, tool, part, observation. As a machine,
every part has a place and an order. The log format is boring on purpose:

```text
2026-05-04T10:12Z  open      plastic spudger  rear cover, 4 clips
2026-05-04T10:14Z  photo     P1040210.jpg     shield and battery
2026-05-04T10:18Z  dump      flashrom         dump1.bin sha256:9f2c...
2026-05-04T10:21Z  note      UART J3 pin 2 is TX at 115200
```

Work from a copy. Photograph before and after each layer. Keep screws in a
labelled tray or tape them to a printed photo of their location. Record the
firmware version and a settings backup before you open anything, because that
backup is your restore point.

The QEMU substitute is a dry run of the same discipline: hash a VM disk image,
snapshot it, change one config file, restore the snapshot, and prove the hash
again. It teaches evidence and rollback, not clip removal. Say that in the log.

## Build

1. Clear a static-safe workspace with a spudger, driver set, tweezers, tray,
   labels, camera, and multimeter. Put on a wrist strap if you have one.
2. Record the baseline: model, serial, firmware version, MAC, visible settings,
   and a configuration backup. For OpenWrt use `sysupgrade -b`; otherwise export
   from the UI and record the file hash.
3. Photograph all six sides and the label. Note tamper seals, warranty stickers,
   and rubber feet that hide screws.
4. Open in the recorded order. Photograph each layer, write down every screw
   length and location, and note clips, glue, foam, and shields. Do not force a
   connector; find the latch.
5. Before touching the board, unplug power and disconnect the battery. Treat
   capacitors as live until measured. Keep metal tools away from the battery and
   the display flex.
6. Do the interface work from sessions 02 to 04, logging each connection and
   each artefact hash in the same file.
7. Reassemble in reverse order from the checklist. Reconnect every flex and
   antenna, hand-tighten screws, and power on before closing the last clip.
8. Restore the settings backup and verify the firmware version, accounts, and
   services. In `closeout.md`, sign off each check or record what no longer works.

If a part breaks, stop and record it. A broken connector documented honestly is
a better outcome than a device that almost works and a report that hides it.

## Stretch

Redo the teardown using only your log. Every hesitation marks a missing step or
photo, so fix the log rather than your memory.

## Traps

> [!WARNING]
> Unplugging power does not discharge capacitors or disconnect a battery.
> Measure before touching, and never pry near a lithium cell or a display flex.

> [!WARNING]
> A settings backup does not restore calibration data, device keys, or the
> bootloader environment. Record what the backup excludes before you rely on it.
