---
day: 16
title: Robust shell scripts
minutes: 90
type: build
objective: Write an idempotent script with traps, quoting, and a real exit-code contract.
build: Write a backup script with set -euo pipefail, a trap for cleanup, argument parsing, and a lock. Run it twice and prove the second run is safe.
done_when:
- shellcheck reports no errors (or every remaining warning is explained)
- a failed step triggers cleanup and a non-zero exit
- the second run does not duplicate files or fail on existing state
sources:
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Arch Wiki
  url: https://wiki.archlinux.org/
  kind: practice
- title: Linux Foundation — Introduction to Linux
  url: https://training.linuxfoundation.org/training/introduction-to-linux/
  kind: practice
---

## Why this matters

The script that runs at 03:00 and deletes the wrong thing is usually a quoting
bug, a failed step nobody noticed, or a second copy of itself racing the first.
`set -euo pipefail` catches more than people think and less than people assume,
and a trap is the only reliable way to clean up when the script dies halfway
through. A backup script is the canonical case: it must fail loudly, leave no
partial state, and be safe to run twice.

## The idea

Three settings do most of the work. `set -e` exits on a command that fails.
`set -u` errors on an unset variable. `pipefail` makes a pipeline return the
rightmost non-zero status instead of the last command's. Their gaps are precise:
`-e` is ignored for commands in a condition (`if`, `while`, `||`, `&&`) and for
the command substitution context in some shells, which is why you test explicitly.

A trap runs a handler on a signal or at exit. `trap ... EXIT` runs on every exit
path, including failure, so the handler must be idempotent and must preserve the
status. A lock via `flock` on a file descriptor prevents overlap.

```bash
set -euo pipefail
tmp=$(mktemp -d)
cleanup() { rc=$?; rm -rf "$tmp"; exit "$rc"; }
trap cleanup EXIT
exec 9>/run/lock/lab-backup.lock
flock -n 9 || { echo "already running" >&2; exit 75; }
```

Exit codes are an interface. Pick a small set and document them: 0 success, 1
failure, 2 usage, 75 already running.

## Build

1. Write `backup.sh` with a usage function, `getopts`, and an explicit check that
   the source directory exists.
2. Start with `set -euo pipefail` and a temporary directory created by `mktemp
   -d`. Quote every expansion, including `"$@"`.
3. Add a `trap` on `EXIT` that removes the temporary directory and preserves the
   exit status, plus a `trap` on `INT`/`TERM` that exits with a non-zero code
   after cleanup.
4. Add a `flock` guard so a second run exits 75 immediately instead of
   interleaving.
5. Archive the source with `tar` into the temporary directory, then move it into
   place only after the archive succeeded. Verify with `tar -tf`.
6. Run it twice. The second run must either skip cleanly or produce the same
   result without duplicate files, and must not fail because the destination
   exists.
7. Run `shellcheck backup.sh` and fix or justify every finding. Write
   `ops/backup-script.md` with the script, the second-run output, and the exit
   code table.

## Stretch

Make the script resume: if the destination archive already exists, verify its
checksum and skip. Then make a step fail deliberately with `exit 3` inside a
pipeline and show that `pipefail` surfaces it.

## Traps

> [!WARNING]
> `set -e` does not fire inside `if`, `while`, `||`, `&&`, or a command
> substitution used as an argument. A `result=$(failing_cmd)` at the top level
> may exit; the same call inside `if result=$(...)` will not. Check `$?`
> explicitly where it matters.

> [!WARNING]
> A `trap ... EXIT` handler that ends with `rm -rf` and no `exit` replaces the
> script's status with the handler's, so a failed run reports success. Capture
> `$?` first and exit with it, and keep the handler safe to run when the
> temporary directory was never created.
