---
day: 6
title: Memory and disk for responders
minutes: 75
type: build
objective: Acquire a disk image with verified hashes and recover a deleted file without altering the source.
done_when:
  - the image hash in `evidence/acquisition.md` matches a fresh `sha256sum` and a deliberately corrupted copy fails verification
  - the deleted inode is found and the recovered file's hash equals the original file's hash
  - the acquisition log records memory method, UTC time, byte count, hash, and whether coverage is a full image or a partial snapshot
sources:
  - title: NIST SP 800-86 — Guide to Integrating Forensic Techniques into Incident Response
    url: https://csrc.nist.gov/pubs/sp/800/86/final
    kind: primary
  - title: The Volatility Foundation — memory forensics framework
    url: https://www.volatilityfoundation.org/
    kind: primary
  - title: Microsoft AVML — Linux memory acquisition
    url: https://github.com/microsoft/avml
    kind: practice
---

## Why this matters

Disk tells you what persisted; memory tells you what was running. A deleted script
can survive in unallocated disk space, while the process that wrote it may exist
only in RAM. Responders who image first and ask questions later still need to
answer two questions before touching anything: what will disappear, and how will
I prove later that this copy is the copy I took.

## The idea

Acquisition is a chain of custody problem before it is a tool problem. Record the
source, method, UTC start and end, byte count, hash, and handler. A hash proves
the copy is unchanged; it does not prove the image is complete or the source
trustworthy.

Disk and memory answer different questions:

- **Disk** — software, configuration, logs, deleted files in unallocated space,
  timestamps. Stable, but a running system writes to it.
- **Memory** — processes, connections, loaded modules, command lines, sometimes
  keys. Volatile; a full image needs privilege and free space.

A static disk image is the honest place to learn the mechanics: create it, hash
it, recover from it, and prove you did not write to it. A live memory capture is a
separate skill; record exactly how much you captured.

## Build

This lab is rootless on Linux and uses e2fsprogs plus Sleuth Kit. On macOS, run it
in a Linux VM.

1. Create `evidence/` and write the UTC start time. Create `secret.txt` with one
   unique marker line and record its SHA-256.
2. Build a small filesystem image from a blank file:
   `truncate -s 64M disk.img`, `mkfs.ext4 -q disk.img`, then use
   `debugfs -w -R "write secret.txt /secret.txt" disk.img` and
   `debugfs -w -R "rm /secret.txt" disk.img` to simulate a deleted file.
3. Copy the static image to `evidence/disk.img`, hash both, and corrupt a third
   copy with one changed byte to show `sha256sum -c` fails; keep the output.
4. Find the deleted inode with `fls -r -d evidence/disk.img`, or
   `debugfs -R "lsdel" evidence/disk.img` if Sleuth Kit is unavailable. Recover
   the content with `icat` or `debugfs -R "cat <inode>"`, then compare hashes.
5. On your own Linux VM, attempt a memory capture with AVML:
   `sudo avml evidence/mem.raw`, hash it, and record the size. If you cannot
   capture full memory, snapshot one process's `/proc/<pid>/{maps,environ,cmdline}`
   and label the result **partial**, with the reason.
6. Write `evidence/acquisition.md` with one row per artefact: source, method,
   UTC times, bytes, SHA-256, coverage, storage, handler id (a pseudonym).

## Stretch

Add a second deleted file larger than one block and one overwritten after
deletion. Recover what you can and explain why the second result differs.

## Traps

> [!WARNING]
> Mounting an evidence image read-write, or letting a desktop file manager
> auto-mount it, changes access times and can replay the journal. Work from the
> image with read-only forensic tools, and keep the original hash recorded before
> and after every step.

> [!WARNING]
> `dd` on a mounted, busy filesystem produces a torn image: blocks change while
> you copy, and the result can pass a hash check while being internally
> inconsistent. Quiesce or snapshot the source where possible, and state the
> consistency limitation in the acquisition log instead of hiding it.
