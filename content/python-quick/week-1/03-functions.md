---
day: 3
title: Functions and boundaries
minutes: 75
type: build
objective: Write functions with explicit inputs, one return value, and no hidden state.
cold_open: 1
done_when:
  - every function in `summary.py` takes its data as an argument and returns a value
  - a mutable default argument is shown broken and then fixed
  - the self-test covers a normal case, an empty input, and a rejected input
sources:
  - title: Python Tutorial — defining functions
    url: https://docs.python.org/3/tutorial/controlflow.html#defining-functions
    kind: primary
  - title: Python docs — default arguments
    url: https://docs.python.org/3/tutorial/controlflow.html#default-argument-values
    kind: primary
  - title: Python Morsels — function design
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

A function is the smallest unit you can test, reuse, and explain. When a script
grows, the failures cluster around functions that read global state, mutate their
arguments, or return different shapes depending on the input. Explicit inputs and
one predictable return value make the rest of the tool easier to reason about.

## The idea

A function has a name, parameters, a body, and a return value. Parameters are
positional, keyword, or both. Default values are evaluated once at definition time,
which is why a mutable default is shared across calls.

```python
def count_levels(lines: list[str], level: str = "ERROR") -> int:
    return sum(1 for line in lines if level in line)

def append_level(level: str, seen: list[str] | None = None) -> list[str]:
    seen = [] if seen is None else seen
    seen.append(level)
    return seen
```

Return one type. If a function can fail, raise a specific exception or return a
result object; do not return `None` for "not found" and `0` for "none found" in the
same function. Keep side effects at the edges: parse, transform, then write.

## Build

1. Write `summary.py` with `count_levels(lines, level="ERROR")`,
   `top_sources(lines, limit=3)`, and `format_summary(counts: dict[str, int])`.
2. `count_levels` is a pure function over a list of strings. It does not read a file
   or a global.
3. `top_sources` returns a list of `(source, count)` pairs sorted by count
   descending, then source ascending. Handle ties deterministically.
4. `format_summary` returns one string with one line per label, sorted. An empty
   dict returns `"no events"`.
5. Show the mutable-default bug in a scratch function, then fix it with
   `None` and a new list.
6. Add a self-test with a normal list, an empty list, and a line that should not
   match. Print `OK` after the assertions.

Keep every function under 15 lines and free of `print` calls except the self-test.

## Stretch

Add keyword-only arguments with `*` and explain why a caller should not be able to
pass `limit` positionally. Then add a type alias for the event tuple.

## Traps

> [!WARNING]
> `def f(items=[])` shares one list across every call. Use `None` and create a new
> list inside the function.

> [!WARNING]
> A function that both computes and prints is hard to test and impossible to reuse
> in a CLI. Return the result; let the caller decide how to display it.

> [!WARNING]
> Returning different shapes (`None`, a string, or a list) forces every caller to
> guess. Pick one shape and document the failure mode.
