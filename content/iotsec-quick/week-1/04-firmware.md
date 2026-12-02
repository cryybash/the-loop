---
day: 4
title: Extract the firmware
minutes: 75
type: build
objective: Extract a firmware image from an owned device or its official update file and log every step with hashes.
done_when:
  - "`04-firmware/extract.md` records the source, byte size, SHA-256, tool versions, every command, and the offset each artefact came from"
  - "at least one filesystem or archive is extracted, and the log ties its offset to the `binwalk` line that found it"
  - "a flash dump read twice matches, or the update file matches the published or second-download hash, and an encrypted or high-entropy region is marked not extracted"
sources:
  - title: binwalk — firmware analysis tool
    url: https://github.com/ReFirmLabs/binwalk
    kind: primary
  - title: OpenWrt — flash layout
    url: https://openwrt.org/docs/techref/flash.layout
    kind: primary
  - title: firmware-analysis-toolkit — emulation lab
    url: https://github.com/attify/firmware-analysis-toolkit
    kind: practice
---

## Why this matters

Firmware holds the device's secrets: keys, accounts, update logic, and the web
server you see as a black box. Extracting it turns a sealed product into files
you can read. The log matters as much as the files: a finding is credible only if
someone can repeat it from the same bytes.

## The idea

Flash is laid out in regions: bootloader, environment, kernel, root filesystem,
and often a vendor data area. An update file is a container with a header,
checksums, and the same regions packed together. Both are bytes with signatures,
which is what `binwalk` scans for.

```text
0x000000  U-Boot             (raw code)
0x080000  uImage header      (kernel)
0x280000  SquashFS           (root filesystem)
0xE00000  JFFS2              (writable overlay)
```

The offset tells you where a region starts; entropy tells you whether the contents
are likely compressed or encrypted. Both look random, so high entropy alone does
not prove encryption. It does tell you `binwalk -e` may fail there; say so rather
than invent a filesystem.

Prefer the vendor's official update for your exact model and hardware revision:
same code, no soldering, reproducible. A flash dump is better when you need the
bootloader, environment, or keys that updates omit.

## Build

1. Create `04-firmware/`, take the image, then `chmod a-w` the original. Work on copies.
2. Update path: get the file from the vendor's support page for the exact model
   and revision, and record URL and version. `sha256sum image.bin | tee sha256.txt`.
3. Flash path: identify the chip marking and package. With a SOIC-8 clip and
   `flashrom`, read twice: `flashrom -p linux_spi:dev=/dev/spidev0.0 -r dump1.bin`
   then `dump2.bin`. A hash mismatch means a bad connection or a powered bus; fix
   it and read again. Do not write.
4. Survey: `binwalk image.bin | tee binwalk.txt` and
   `binwalk -E --png entropy.png image.bin`. Note offsets and entropy plateaus.
5. Extract: `binwalk -e -M -d 04-firmware/extracted image.bin`. Binwalk v3 writes
   there; v2 uses `-Me` and writes `_image.bin.extracted/`. Record the version.
6. Identify results with `file` and `unsquashfs -l`. Build a table: offset,
   signature, extractor, output path, size, SHA-256. If an offset produced no
   output, write `not extracted` and why.
7. For an encrypted-looking region, record the entropy plateau and stop. A
   vendor container is a finding about opacity, not a puzzle you must break.
8. Emulator substitute: repeat on an OpenWrt x86 combined image, compare offsets
   with the published layout, and state that the image is a substitute.

A reproducible log names the URL or chip, tool versions (`binwalk --version`,
`flashrom --version`), commands in order, and the hash of every output.

## Stretch

Extract two versions, list files with `find rootfs-a -type f | sort > a.txt`,
repeat for `b`, then `diff -u a.txt b.txt`. Changed binaries are where fixes landed.

## Traps

> [!WARNING]
> `binwalk -e` writes files named by an untrusted image, and extractors have had
> path-traversal bugs. Run it unprivileged in a disposable VM, never as root.

> [!WARNING]
> A firmware file for a different hardware revision can flash cleanly and leave
> the device unbootable. Match the model, board revision, and flash region.
