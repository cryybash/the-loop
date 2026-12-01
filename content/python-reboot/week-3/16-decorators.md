---
day: 16
title: Decorators and context managers
minutes: 75
type: build
objective: Factor out cross-cutting behaviour.
cold_open: 3
done_when:
  - "@timed, @retry(n, delay), and @cache are implemented and applied to the CLI"
  - functools.wraps is used on every decorator
  - a test proves retry runs exactly n times before succeeding
  - a Timer context manager reports elapsed time even when the body raises
sources:
  - title: Python docs — functools
    url: https://docs.python.org/3/library/functools.html
    kind: primary
  - title: Python docs — contextlib
    url: https://docs.python.org/3/library/contextlib.html
    kind: primary
  - title: Python docs — The with statement
    url: https://docs.python.org/3/reference/compound_stmts.html#the-with-statement
    kind: primary
---

## Why this matters

Timing, retrying, caching, and cleanup are the same code wrapped around different
bodies. Copy-pasting them into every function is how a tool becomes inconsistent:
one command retries, another silently fails, a third forgets to close the file. A
decorator or a context manager puts the behaviour in one place and makes it
visible at the call site.

## The idea

A decorator is a function that takes a function and returns a function.

```python
import functools, time

def timed(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(f"{fn.__name__}: {time.perf_counter() - start:.3f}s")
    return wrapper
```

`functools.wraps` copies the name, docstring, and annotations onto the wrapper.
Without it, every decorated function is called `wrapper`, help text disappears, and
pytest reports the wrong name.

A decorator with arguments is a function returning a decorator:

```python
def retry(times=3, delay=0.1):
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return fn(*args, **kwargs)
                except (OSError, TimeoutError):
                    if attempt == times:
                        raise
                    time.sleep(delay)
        return wrapper
    return decorate
```

A context manager owns setup and teardown. `__exit__` runs even when the body
raises, and returning `True` suppresses the exception — usually a mistake.

## Build

Add the cross-cutting layer to `iocdb`.

1. `@timed` — print elapsed time to stderr, always, even on exception. Apply it to
   the `load` and `save` commands in the CLI.
2. `@retry(times=3, delay=0.1)` — retry only `OSError` and `TimeoutError`, never
   `ValueError`. Use exponential backoff: `delay * 2 ** (attempt - 1)`.
3. `@cache` — a small memo decorator keyed on `(args, tuple(sorted(kwargs.items())))`.
   Use it on a pure function that parses a line. Do not cache anything with I/O.
4. `Timer` — a context manager that stores `.elapsed` and prints on exit. Use it
   around the whole `main()` and around one storage call.
5. Write tests: retry succeeds on the third attempt and the wrapped function was
   called exactly three times; retry re-raises after the last attempt; timer
   records a positive elapsed time even when the body raises.
6. Run the CLI with `--verbose` and confirm the timed output goes to stderr, so
   `--json` output stays pipeable.

## Stretch

Write `@audit(action)` that appends one line to a log file with a timestamp,
function name, and result. Make it safe when the log path is unwritable by
degrading to stderr instead of crashing the command.

## Traps

> [!WARNING]
> A decorator without `functools.wraps` breaks introspection, documentation, and
> test names. Add it every time, including on the inner wrapper.

> [!WARNING]
> Retrying a non-idempotent operation can duplicate writes. Only retry operations
> that are safe to repeat, or make them idempotent first.

> [!WARNING]
> `@cache` on a function that takes a list raises `TypeError: unhashable type`.
> Cache pure functions with hashable arguments, or convert to a tuple at the
> boundary.
