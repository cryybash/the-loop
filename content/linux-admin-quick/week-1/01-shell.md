---
day: 1
title: The shell is the interface
minutes: 75
type: build
objective: Run a small host survey from a script and know where every value came from.
cold_open: 1
done_when:
  - "`bash -n hostinfo.sh` exits 0 and `bash hostinfo.sh` prints exactly four labelled lines"
  - the script exits 1 with a readable message when a required command is missing
  - "`echo $?` after a successful run prints 0, and after the forced failure prints 1"
sources:
  - title: Ubuntu Server documentation — the command line
    url: https://documentation.ubuntu.com/server/
    kind: primary
  - title: GNU Bash manual — shell scripts
    url: https://www.gnu.org/software/bash/manual/bash.html
    kind: primary
  - title: OverTheWire Bandit — shell practice
    url: https://overthewire.org/wargames/bandit/
    kind: practice
---

## Why this matters

The shell is not a fallback for a GUI. It is the only interface that is the same
on a laptop, a container, and a server you reach at 02:00 with no desktop. When a
service is down, you do not get a settings panel; you get a prompt and four
questions: what is running, what changed, what does it log, and what does it
listen on. This session builds the reflex of answering with commands whose output
you can point at.

## The idea

A shell command is a program plus arguments. The shell adds four things:
expansion, redirection, pipes, and an exit status. The exit status is the part
beginners skip. `0` means success; anything else means failure. `$?` is the status
of the last command, and it is how scripts make decisions.

```bash
hostname                 # a command
printf '%s\n' "$HOME"    # expansion, quoted
uname -r | tr -d '\n'    # a pipe: stdout becomes stdin
command -v curl || echo "curl missing"
echo $?                  # 0 if curl was found
```

Quote variables unless you have a reason not to. `"$HOME"` is one argument;
`$HOME` is re-split on spaces and globbed. Start scripts with
`#!/usr/bin/env bash` and `set -euo pipefail`: stop on error, stop on an unset
variable, and fail a pipeline when any stage fails.

## Build

Create `ops/hostinfo.sh` from a blank file. It is the first piece of an operations
folder you will keep for the rest of the course.

1. Create `ops/` and write the script there.
2. Print four labelled lines: hostname, kernel release, uptime in one line, and
   the percentage used on `/`. Use `hostname`, `uname -r`, `uptime -p`, and
   `df -P /`.
3. Check for each command with `command -v` before using it. If one is missing,
   print `missing: <command>` to stderr and `exit 1`.
4. Run `bash -n ops/hostinfo.sh` to parse it without executing, then run it.
5. Run it again through `bash -x` and read one trace line. You should be able to
   say which command produced each output line.

Keep it under 25 lines. Do not use a library, a framework, or `awk` arithmetic
you cannot explain.

## Stretch

Add a `--json` flag that prints the same four values as one JSON object without
external tools. Use `printf` and escape the strings yourself. Then check the output
with `python3 -m json.tool`.

## Traps

> [!WARNING]
> `set -e` does not fire inside an `if`, a `&&` chain, or a command substitution
> the way you expect. If a failure matters, check it explicitly and `exit 1`.

> [!WARNING]
> Unquoted expansions split on spaces and expand globs. `rm $file` with a filename
> containing `*` is not a deletion of one file. Quote it: `rm -- "$file"`.

> [!WARNING]
> An exit status is not printed by the command. `hostinfo.sh` can look successful
> while returning 1. Always check `$?` or let `set -e` do it.
