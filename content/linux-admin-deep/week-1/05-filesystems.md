---
day: 5
title: Filesystems and inodes
minutes: 90
type: project
objective: Exhaust inodes on a scratch filesystem, diagnose it, and choose the right repair.
build: Create a small ext4 filesystem on a loop device. Fill it with tiny files until df -i is full, diagnose with df -h versus df -i, then remove the files and run a read-only fsck.
done_when:
- df -h and df -i disagree and the report explains why
- the failing write names 'No space left on device' while blocks remain
- fsck -n reports clean after cleanup and no data was lost
sources:
- title: Kernel documentation
  url: https://www.kernel.org/doc/html/latest/
  kind: primary
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Arch Wiki
  url: https://wiki.archlinux.org/
  kind: practice
---

## Why this matters

"No space left on device" with half the disk free is the error that teaches
people what an inode is. It happens on mail spools, session directories, package
caches, and any workload that creates many tiny files. The wrong response,
reformatting or deleting a directory at random, turns a full file system into a
lost one. The right response is to read two numbers, find what consumed the
inodes, and clean up without touching the data you still need.

## The idea

An inode is a fixed-size record holding a file's metadata and its block
pointers. A name is a directory entry pointing at an inode. Every file consumes
exactly one inode whether it is 0 bytes or 4 GB, and the inode table is sized
when the file system is created. ext4 picks a ratio of one inode per 16 KiB of
space by default and accepts `-i` (bytes per inode) or `-N` (total inodes) at
`mkfs` time. Once the table is full, a create fails with ENOSPC even though
blocks remain.

```bash
mkfs.ext4 -N 1024 /srv/inodes.img     # deliberately tiny inode table
df -h /mnt/lab                        # blocks, percent of space
df -i /mnt/lab                        # inodes, percent of table
```

That is the whole diagnosis: `df -h` reports block exhaustion, `df -i` reports
inode exhaustion, and they can disagree. A file system that is 40% full by
blocks and 100% full by inodes is not corrupt and not out of space.

## Build

1. Create a 64 MB image file and format it with `ext4 -N 1024`, then mount it on
   `/mnt/lab`. Record `df -h` and `df -i` while it is empty.
2. Fill it with tiny files in a loop, for example 20 batches of 60 using `touch
   /mnt/lab/f$i-$j`. Stop when a create fails.
3. Record the exact error. Confirm with `df -h` that blocks are still free and
   with `df -i` that inodes are at 100%.
4. Explain the disagreement in one paragraph, naming the inode table and the
   block count separately.
5. Delete the files in batches, watch `df -i` fall, and confirm `df -h` barely
   moves.
6. `umount /mnt/lab`, then run `fsck -n` (or `e2fsck -n`) on the image and
   record that it reports clean with no data loss.
7. Write `ops/inodes.md` with both `df` outputs, the error text, and the
   cleanup commands.

## Stretch

Repeat the experiment with a directory of 200,000 empty files on a normal ext4
and measure how long `rm -rf` takes versus deleting the whole directory with
`find -delete`. Then explain why a directory with too many entries also slows
lookups.

## Traps

> [!WARNING]
> `fsck -n` is read-only, but running `e2fsck -y` on a mounted file system
> rewrites metadata another process is using and can destroy the file system.
> Unmount first, or work on the image file while it is detached.

> [!WARNING]
> Deleting files does not always return space. If a process still holds a
> deleted file open, the inode and its blocks stay allocated and `df` does not
> move. Find it with `lsof +L1` and restart or truncate the holder; otherwise you
> will keep deleting good data while the counter stays flat.
