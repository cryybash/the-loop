---
day: 17
title: Python for operators
minutes: 90
type: build
objective: Replace a fragile shell loop with a Python check that returns structured results.
build: Write a Python CLI that checks disk, memory, a systemd unit, and a port. Use subprocess without shell=True, return an exit code, and print JSON with --json.
done_when:
- the script works with no third-party packages
- subprocess calls use argument lists and check timeouts
- exit codes distinguish healthy, degraded, and unknown
sources:
- title: Python docs — subprocess
  url: https://docs.python.org/3/library/subprocess.html
  kind: primary
- title: systemd manual
  url: https://www.freedesktop.org/software/systemd/man/latest/
  kind: primary
- title: Linux Journey
  url: https://linuxjourney.com/
  kind: practice
---

## Why this matters

A shell loop that greps `df` output works until a locale changes the decimal
separator or a device name contains a space. Python is worth the extra lines for
one reason: you get structured results, real exit codes, and a program another
tool can consume as JSON. That is the difference between a check that prints
something and a check that a monitoring system can page on.

## The idea

Every check has the same shape: observe, decide, report. Keep the three
separate. Observation shells out to `systemctl`, reads `/proc`, or makes a socket
connection. Decision compares against a threshold and produces one of three
states: healthy, degraded, unknown. Reporting prints human text by default and
JSON with `--json`, then exits with a code that matches the state.

`subprocess.run` takes an argument list, so no shell parses your strings; it can
capture output, decode it, and enforce a timeout. `check=False` is the honest
default for a health check, because a non-zero exit is data, not an exception.

```python
import subprocess

def run(cmd, timeout=5):
    return subprocess.run(
        cmd, capture_output=True, text=True, timeout=timeout, check=False
    )

p = run(["systemctl", "is-active", "ssh.service"])
state = p.stdout.strip()
```

Use `/proc` and `os.statvfs` or `shutil.disk_usage` for numbers. Parse the output
of `df` only when you must, and never parse a human-formatted size when a raw
one is available.

## Build

1. Write `check.py` with four checks: disk usage above a threshold, available
   memory below a threshold, a named systemd unit not active, and a TCP port that
   refuses connections.
2. Implement each observation with `subprocess.run` on an argument list, with a
   timeout, and with `check=False`. No `shell=True`.
3. Map results to exit codes: 0 healthy, 1 degraded, 2 unknown (a command timed
   out or a file was unreadable).
4. Add `--json` that prints one object with a timestamp, each check's state, and
   the observed value. Default output is one line per check.
5. Run it against a healthy host, then stop the unit and fill a scratch file
   system to trigger the degraded path. Record both.
6. Run it with a non-existent unit name and confirm it reports unknown rather
   than crashing.
7. Write `ops/check.md` with the four checks, the three exit paths, and the JSON
   sample.

## Stretch

Add `--timeout` and `--threshold` options with `argparse`, and make a check that
opens a socket with a short timeout instead of calling `nc`. Explain why the
socket check is more portable.

## Traps

> [!WARNING]
> `subprocess.run(timeout=...)` kills the direct child, not its children. A
> wrapper script that spawns a grandchild leaves it running after the timeout.
> Use `start_new_session=True` and kill the process group, or avoid wrappers in
> health checks.

> [!WARNING]
> `systemctl is-active` exits 3 for an inactive unit. With `check=True` that
> raises an exception on the normal "down" case, and your check reports a crash
> instead of a degraded service. Treat exit status as input, and inspect stdout
> for the state string.
