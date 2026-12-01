---
day: 18
title: argparse + week 3 retest
minutes: 90
type: review
objective: Build a tool a stranger can use.
cold_open: 3
done_when:
  - "--help is readable without reading the source"
  - "bad arguments exit 2 and print to stderr"
  - "piping --json output to jq works with no extra text"
  - "a fourth subcommand is added from a written spec in 45 minutes"
sources:
  - title: Python docs — argparse
    url: https://docs.python.org/3/library/argparse.html
    kind: primary
  - title: Command Line Interface Guidelines
    url: https://clig.dev/
    kind: practice
  - title: Python docs — sys.exit
    url: https://docs.python.org/3/library/sys.html#sys.exit
    kind: primary
---

## Why this matters

A tool you cannot explain in `--help` is a tool only you can use. The CLI is the
interface: exit codes let scripts compose it, stderr keeps errors out of data,
and `--json` makes it usable by another program. This session also closes week 3
with a timed addition, because adding a subcommand from a spec is the exact skill
the capstone requires.

## The idea

`argparse` builds a parser, then subparsers for commands. Each subparser gets its
own arguments and its own handler function.

```python
import argparse, json, sys

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="triage", description="Triage auth logs.")
    p.add_argument("--verbose", action="store_true")
    sub = p.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="parse a log file")
    scan.add_argument("path")
    scan.add_argument("--json", action="store_true")
    scan.set_defaults(func=cmd_scan)
    return p

def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)
```

Exit codes are a contract: `0` success, `1` expected failure (file missing, bad
data), `2` usage error (argparse already does this). Data goes to stdout; logs,
warnings, and progress go to stderr. If `--json` is set, stdout contains JSON and
nothing else.

`parse_args` raises `SystemExit`, which is why `main()` should return an int and
`__main__` should `raise SystemExit(main())`.

## Build

Turn `triage.py` into a subcommand CLI.

1. `scan PATH` — parse the file, print a summary. `--json` prints one JSON object.
2. `report PATH` — print the top offenders and a short narrative. `--limit N`.
3. `stats PATH` — print counts by status and by hour. `--json` supported.
4. Global `--verbose` and `--version`. Version comes from package metadata, not a
   hand-edited string.
5. `main(argv=None) -> int` for testability. `if __name__ == "__main__":
   raise SystemExit(main())`.
6. Tests: `main(["scan", missing])` returns 1; `main(["nope"])` raises
   `SystemExit` with code 2; `--json` output parses with `json.loads`.
7. Run `triage scan auth.log --json | jq .` and confirm it works.

Then the retest: 45 minutes, from a written spec, add `top PATH --n 5` that prints
the five IPs with the most failures. Write the spec first — inputs, output format,
exit codes, one failure mode — then implement and test it.

## Stretch

Add shell completion generation with `argparse`'s `shtab` integration, or a
`--config FILE` that loads defaults from TOML. Keep precedence obvious: flags beat
config beat defaults.

## Traps

> [!WARNING]
> `print()` debugging inside a `--json` path corrupts the output. Send every
> non-data message to `sys.stderr`.

> [!WARNING]
> `argparse` exits 2 on bad usage automatically. Do not catch `SystemExit` in
> `main()` unless you are re-emitting a clean message; you will break the code.

> [!WARNING]
> Parsing arguments inside business logic makes the logic untestable. Parse once
> at the boundary, pass plain values inward.
