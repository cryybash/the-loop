---
day: 7
title: A command-line interface
minutes: 75
type: build
objective: Give the tool arguments, exit codes, and a help text a stranger can use.
cold_open: 2
done_when:
  - "`python3 triage.py --help` explains every option and the exit codes"
  - a missing required argument exits 2, a bad value exits 2, and a valid run exits 0
  - reading from stdin with `-` works in a pipeline
sources:
  - title: Python docs — argparse
    url: https://docs.python.org/3/library/argparse.html
    kind: primary
  - title: Python docs — sys.exit
    url: https://docs.python.org/3/library/sys.html#sys.exit
    kind: primary
  - title: Command Line Interface Guidelines
    url: https://clig.dev/
    kind: practice
---

## Why this matters

A script becomes a tool when someone else can run it without reading the source.
That means a help text, sensible defaults, clear errors, and exit codes a shell can
act on. `--help` is the interface most users meet first; it should be accurate even
when the tool is small.

## The idea

`argparse` turns arguments into a namespace. Positional arguments are required by
default; options start with `-`. `type=` converts and validates; `choices=` limits
values; `default=` sets the common case. `action="store_true"` makes a flag.

Exit codes are a contract: `0` success, `2` usage error (argparse's default), `1`
runtime failure, and anything else you document. Print errors to stderr, results to
stdout, so a pipe gets only the data.

```python
import argparse, sys

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="triage", description="Summarise a log")
    parser.add_argument("path", help="log file, or - for stdin")
    parser.add_argument("--level", choices=["debug", "info", "warn", "error"], default="error")
    parser.add_argument("--top", type=int, default=3)
    return parser

def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.top < 1:
        print("--top must be >= 1", file=sys.stderr)
        return 2
    return 0
```

Keep `main()` returning an integer and call `raise SystemExit(main())`. That makes
the tool testable: call `main(["--help"])` in a test without exiting the process.

## Build

1. Write `triage.py` with `build_parser()` and `main(argv=None) -> int`.
2. Arguments: a path or `-`, `--level` with the four levels, `--top` with a positive
   integer, and `--json` for machine-readable output.
3. Read from stdin when the path is `-`; otherwise read the file. Reuse the reader
   from the file session.
4. Print a human summary by default and a JSON object with `--json`.
5. Return `0` on success, `2` for usage errors you detect yourself, and `1` for a
   file or parse failure.
6. Add `--help` text that lists the exit codes and one example command.
7. Test three invocations in a shell: `--help`, a missing path, and a valid file.
   Record the exit code with `echo $?` for each.

Do not print a traceback for expected user errors. A traceback is for a bug in the
tool, not a typo in the command line.

## Stretch

Add a `--since` option that accepts an ISO date and filters events. Decide whether
an invalid date is a usage error or a runtime error, and make the exit code match
the documentation.

## Traps

> [!WARNING]
> Printing progress or warnings to stdout corrupts a pipeline. Send diagnostics to
> stderr and keep stdout for the result.

> [!WARNING]
> `argparse` exits the process on a usage error. Test `main()` with valid arguments
> and test the parser separately, or catch `SystemExit` in the test.

> [!WARNING]
> A default that silently changes behaviour (`--top 3` versus all) must be in the
> help text. Hidden defaults are how tools surprise people.
