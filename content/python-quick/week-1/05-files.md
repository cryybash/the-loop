---
day: 5
title: Files and paths
minutes: 75
type: build
objective: Read a log file safely, line by line, and report the file you actually opened.
cold_open: 1
done_when:
  - "`readlog.py fixtures/sample.log` prints the path, the line count, and the first malformed line"
  - a missing file exits 2 with a message on stderr and no traceback
  - the reader handles a file without a trailing newline and one invalid UTF-8 byte
sources:
  - title: Python docs — pathlib
    url: https://docs.python.org/3/library/pathlib.html
    kind: primary
  - title: Python docs — reading and writing files
    url: https://docs.python.org/3/tutorial/inputoutput.html#reading-and-writing-files
    kind: primary
  - title: Python Morsels — file handling
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

Every log tool starts with a file. The failures are mundane and expensive: the
wrong relative path because the working directory changed, an encoding guess that
crashes on one byte, a file held open because the write was never closed, or a
reader that loads a gigabyte into memory to count lines. A small reader with
explicit paths and errors saves hours later.

## The idea

`pathlib.Path` represents a path as a value. `read_text` loads the whole file;
iterating the file object reads line by line. `with open(...)` closes the file even
when an exception is raised. Specify `encoding="utf-8"` and decide what to do with
bad bytes: fail, replace, or skip the line.

```python
from pathlib import Path

path = Path("fixtures/sample.log")
with path.open(encoding="utf-8", errors="replace") as handle:
    for number, line in enumerate(handle, start=1):
        if not line.strip():
            continue
        print(number, line.rstrip("\n"))
```

`Path.exists()`, `is_file()`, and `resolve()` answer different questions. Check
`is_file()` before opening if you want a clean error; still handle `OSError` because
the file can disappear between the check and the open.

## Build

1. Create `fixtures/sample.log` with ten lines, one blank line, one line without a
   trailing newline, and one line containing a non-ASCII character.
2. Write `readlog.py` that takes a path, prints the resolved path, iterates the file
   line by line, and counts non-blank lines.
3. Catch `FileNotFoundError` and `PermissionError` separately. Print one line to
   stderr and exit 2; do not print a traceback.
4. Open with `errors="replace"` and count replacement characters. Explain what you
   would do differently for a binary log.
5. Add a `--head N` option that stops after N lines without reading the rest.
6. Create a file with an invalid UTF-8 byte and show the difference between
   `errors="strict"` and `errors="replace"`.
7. Add a self-test that runs the reader against the fixture and asserts the count.

Do not write to the fixture. Treat input files as read-only.

## Stretch

Read from `sys.stdin` when the path is `-`, so the tool works in a pipeline. Make
sure the error handling still produces a useful message and exit code.

## Traps

> [!WARNING]
> `open(path)` without an encoding uses the platform default. The same file can
> decode differently on another machine; specify UTF-8.

> [!WARNING]
> `Path("data") / "x.log"` is not the same as the shell's `~`. Expand a user path
> explicitly with `Path.home()` or `expanduser()`.

> [!WARNING]
> Reading a whole file with `read_text().splitlines()` uses memory proportional to
> the file. Iterate the handle for logs.
