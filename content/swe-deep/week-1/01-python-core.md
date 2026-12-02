---
day: 1
title: Python for services
minutes: 90
type: build
objective: Use the language features a service needs without turning the code into a framework.
done_when:
- mypy or pyright reports no errors on the package (or every remaining error is explained)
- the pure function has a unit test with a boundary case
- no module performs I/O at import time
sources:
- title: Python Packaging User Guide
  url: https://packaging.python.org/en/latest/
  kind: primary
- title: pytest documentation
  url: https://docs.pytest.org/
  kind: primary
- title: Julia Evans — debugging and systems
  url: https://jvns.ca/
  kind: practice
---

## Why this matters

A service spends most of its life being imported, started, and tested, not being
written. If importing a module opens a database connection or reads the
environment, then every test, every `--help`, and every tool that only wants one
type breaks for reasons unrelated to the code under test. The first habit of this
course is that the package is safe to import and boring to start.

## The idea

Three moves: declare, compose, run. Modules declare types and functions. `main()`
composes them with real resources — paths, connections, clocks. The `__main__`
guard is the only place that composition happens, so importing `svc.models` costs
nothing and has no side effects.

A frozen dataclass is the cheapest way to make a value's shape explicit. It gives
you constructor validation for free (missing fields are a `TypeError` at the call
site, not a `KeyError` three frames later), equality by value rather than
identity, and a repr you can read in a log.

```python
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Window:
    start: int
    size: int

def clamp(value: int, window: Window) -> int:
    return min(max(value, window.start), window.start + window.size - 1)

def main(root: Path = Path("data")) -> int:
    root.mkdir(parents=True, exist_ok=True)
    return 0
```

`pathlib.Path` is not cosmetic: `Path` carries the operator overloads you want
(`root / "records"`), resolves relative paths against a stated base instead of the
process's current directory, and gives you `read_text(encoding="utf-8")` so you
stop writing the encoding argument in five places.

## Build

1. Create a package directory (`svc/` with `__init__.py`, `models.py`, `store.py`,
   `cli.py`) and a `pyproject.toml` that declares it, so `python -m svc` works from
   a clean checkout.
2. Put one frozen dataclass in `models.py` for the thing the service stores: an
   id, a creation timestamp, and a payload.
3. Write one pure function in its own module — normalising untrusted input into
   that dataclass, or clamping a number into a range — with typed arguments and a
   typed return value. No file, network, clock, or environment access.
4. Write `main()` in `cli.py`: resolve the data directory with `Path`, call the
   pure function, print one line, and return an exit code. Guard it with
   `if __name__ == "__main__": raise SystemExit(main())`.
5. Run `mypy svc` (or `pyright svc`). Fix the errors, or annotate each remaining
   one with why it is acceptable. "It runs" is not a type-check pass.
6. Add a pytest test for the pure function with at least one boundary case: the
   smallest valid id, the empty string, or the exact maximum length.
7. Run `grep -n "open(\|connect(\|getenv\|environ" svc/*.py`. Every hit must sit
   inside a function that `main()` calls, never at module level.

## Stretch

Make the pure function total: return a small `Ok`/`Err` result type instead of
raising, then have `main()` translate `Err` into distinct exit codes. Note which
call sites got simpler and which got noisier — that trade-off is the whole argument
about exceptions versus result types, and now you have your own evidence.

## Traps

> [!WARNING]
> `settings = load_config()` at module level looks tidy and makes the module
> unimportable without a real environment. Tests then patch the environment to
> import a helper. Load config in `main()`, pass the values down.

> [!WARNING]
> A dataclass validates shape, not meaning. `Record(id="", payload=b"")`
> constructs fine. If the id must be non-empty, the check belongs in
> `__post_init__` or in a factory function — not in a comment.

> [!WARNING]
> Building paths with `"data/" + name` breaks the moment the process runs from a
> different directory or on Windows. Take a base `Path` as an argument and never
> assume the current working directory.
