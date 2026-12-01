---
day: 10
title: Ship the triage tool
minutes: 120
type: project
objective: Deliver a small, tested command that reads a log and prints a summary a stranger can trust.
cold_open: 2
done_when:
  - "`triage fixtures/sample.log --top 3` prints a deterministic summary and exits 0"
  - "`pytest -q` passes, and `triage --help` documents the same behaviour"
  - a malformed line is reported in the summary instead of silently dropped
  - the README shows install, run, and one example output
sources:
  - title: Python docs — argparse
    url: https://docs.python.org/3/library/argparse.html
    kind: primary
  - title: pytest documentation
    url: https://docs.pytest.org/
    kind: primary
  - title: Command Line Interface Guidelines
    url: https://clig.dev/
    kind: practice
---

## Why this matters

This is the artifact the course points at: a tool you can run on a real file, with
a README that explains it and tests that keep it working. It is deliberately small.
The value is in the finish: predictable output, honest errors, a clean install, and
no dependency on your memory.

## The idea

A finished command has five properties:

1. **One job.** Read a log, filter by level, summarise counts by source, report
   malformed lines.
2. **Stable output.** Sorted keys, fixed number formatting, and a documented order.
3. **Honest failure.** Missing file, bad JSON, unknown level, and empty input each
   have a defined message and exit code.
4. **Tests at the boundary.** Pure functions get unit tests; the CLI gets one
   end-to-end test with a fixture.
5. **A handover.** README, example, and a note on what the tool does not do.

```bash
triage fixtures/sample.log --level error --top 3
triage - --json < fixtures/sample.log
triage missing.log; echo $?      # 1, with a one-line error on stderr
```

Do not add features in the capstone. Cut anything you cannot test in the time you
have. A smaller tool with a working install is worth more than a larger one with a
broken README.

## Build

This is the course capstone.

1. Freeze the behaviour: arguments, output format, exit codes, and the JSON shape.
   Write them in `README.md` before you change code.
2. Make the tool work on `fixtures/sample.log` and on stdin with `-`.
3. Ensure malformed lines are counted and reported with line numbers, not dropped.
4. Add an end-to-end test that runs `main([...])` on the fixture and asserts stdout,
   stderr, and the return code.
5. Create a fresh virtual environment, install the package, and run the command from
   outside the source tree.
6. Run `pytest -q` and record the output in `EVIDENCE.md`.
7. Ask someone to run the README steps without your help. Fix every missing step.
8. Add a "known limits" section: one file at a time, no follow mode, no remote
   sources, no structured timestamp parsing beyond the documented format.

Keep the fixture small and free of real log data. Redact hostnames, IPs, and user
names before committing.

## Stretch

Add a `--follow` mode that tails a file and prints new matching lines. Explain why
follow mode is harder to test and what you would do differently for a long-running
process.

## Traps

> [!WARNING]
> A capstone that only works in your activated virtualenv is not installed. Test
> from a clean shell with the installed command.

> [!WARNING]
> Output that changes order between runs looks broken even when the counts are
> right. Sort deterministically and document the tie-break.

> [!WARNING]
> A README with an example that no longer matches the output teaches the wrong
> behaviour. Run the example before you commit the docs.
