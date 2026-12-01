---
day: 20
title: "Core logic, test-first"
minutes: 75
type: build
objective: Build the engine with tests as the driver.
cold_open: 4
done_when:
  - every core function had a failing test before its implementation
  - the core package imports no file, network, or CLI modules
  - all 15 spec behaviours have a passing test
  - malformed input is represented as data, not an exception swallowed at the edge
sources:
  - title: pytest docs — Test discovery and layout
    url: https://docs.pytest.org/en/stable/explanation/goodpractices.html
    kind: primary
  - title: Python docs — collections.Counter
    url: https://docs.python.org/3/library/collections.html#collections.Counter
    kind: primary
  - title: Exercism — Python track
    url: https://exercism.org/tracks/python
    kind: practice
---

## Why this matters

This is the day the capstone becomes real. The core is pure: strings in, report
model out. No file reads, no printing, no `argparse`. That boundary is what makes
it possible to write 15 tests in an hour and trust them. It is also the boundary
that lets you reuse the engine later for a different input source without touching
the analysis.

## The idea

Red, green, refactor. Write the smallest failing test, make it pass, then clean up
with the test still green. The test is the first caller of your function, so it
forces the interface to be usable.

```python
def parse_line(line: str) -> Record | None:
    ...

def test_parses_a_well_formed_line():
    rec = parse_line("2026-11-30T10:12:01Z user=bob ip=10.0.0.7 status=fail")
    assert rec == Record("2026-11-30T10:12:01Z", "bob", "10.0.0.7", "fail")

def test_returns_none_for_a_malformed_line():
    assert parse_line("not a record") is None
```

Represent "bad line" as `None` or a `BadLine` value, not as an exception thrown
from the parser. The caller decides whether to count, skip, or fail. Exceptions are
for programmer errors and genuinely exceptional conditions, not for one malformed
line in a log.

Keep the report model explicit: a dataclass with `findings`, `malformed`, and
`totals`. Tests assert on the model, not on printed text.

## Build

Implement the core in `src/triage/core.py`.

1. `Record` — a frozen dataclass with `ts`, `user`, `ip`, `status`.
2. `parse_line(line)` — returns `Record | None`. Test the happy path, missing
   fields, extra fields, empty line, and an over-long line.
3. `aggregate(records)` — returns failures per IP, users, and total counts in one
   pass. Test with zero records, one record, and duplicates.
4. `findings(counts, threshold)` — returns a sorted list of findings above the
   threshold. Test just below, exactly at, and just above.
5. `build_report(records, threshold)` — composes the above into a report model and
   counts malformed lines separately. No I/O.
6. Write tests in the same order as your spec list. Run `pytest -q` after every
   new test. If a test passes before you write the code, it is testing the wrong
   thing.
7. At the end, run `pytest --cov=triage.core --cov-report=term-missing` and fill
   only the branches that represent real behaviour.

The core module must not import `pathlib`, `argparse`, `sys`, or `open`. If it
does, move that code to the I/O layer tomorrow.

## Stretch

Add a `Finding` dataclass with a `severity` derived from the count, and test the
boundaries. Then add a second aggregator for "failures per user per hour" without
changing the existing API.

## Traps

> [!WARNING]
> Writing tests after the code feels faster and proves less. You will unconsciously
> test what you built instead of what the spec asked for.

> [!WARNING]
> Over-mocking turns a test into a description of your implementation. The core is
> pure; it needs no mocks at all.

> [!WARNING]
> If a test needs a 200-line fixture, the input shape is too complicated. Extract
> a builder function and keep the fixture readable.
