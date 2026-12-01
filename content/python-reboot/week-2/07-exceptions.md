---
day: 7
title: Exceptions as design
minutes: 75
type: build
objective: Fail loudly, specifically, and recoverably.
cold_open: 2
done_when:
  - each bad input raises a named exception, not a bare ValueError
  - there is no bare except and no silent pass in the program
  - the CLI prints a clean message and exits non-zero on bad input
  - the original traceback is preserved with raise ... from where relevant
sources:
  - title: Python docs — Errors and exceptions
    url: https://docs.python.org/3/tutorial/errors.html
    kind: primary
  - title: Python docs — Built-in exceptions
    url: https://docs.python.org/3/library/exceptions.html
    kind: primary
  - title: Python Morsels — exceptions exercises
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

Your old validation style was `if`-based: check, print, continue. That works until
one bad record is silently skipped and the report is subtly wrong. Exceptions are
how a function says "I could not do the thing, and here is exactly why" without
printing or exiting. In a tool that will parse hostile input, the error path is not
an afterthought — it is the part an operator reads at 3 a.m.

## The idea

An exception is a value with a type, a message, and a traceback. The type is the
contract; the message is for humans. Define your own types when callers need to
distinguish causes.

```python
class ParseError(ValueError):
    """Input did not match the expected shape."""

class RangeError(ParseError):
    """Input was well-formed but out of range."""

def port(value: str) -> int:
    if not value.isdigit():
        raise ParseError(f"not a number: {value!r}")
    n = int(value)
    if not 1 <= n <= 65535:
        raise RangeError(f"port out of range: {n}")
    return n
```

`try/except/else/finally` separates the happy path, the failure path, and cleanup.
`else` runs only if no exception was raised; `finally` always runs. `raise X from
exc` keeps the original cause attached instead of hiding it.

Catch the narrowest thing you can handle. Let everything else propagate. A bare
`except:` catches `KeyboardInterrupt` and `SystemExit`, which is almost never what
you want.

## Build

Harden the tools you already wrote.

1. In `bytesize.py`, create `UnitError(ValueError)` and raise it from
   `parse_quantity` for a missing unit, an unknown unit, and a negative value.
   Each message names the offending text with `!r`.
2. In `validate.py`, create `PortError`, `AddressError`, and `ScoreError`, all
   subclassing `ValueError`. Keep the messages specific.
3. Add a `main()` that catches only your own exceptions, prints
   `error: <message>` to stderr, and exits 1. Any other exception should still
   traceback — that is a bug in your code, not bad input.
4. Add one `finally` that closes a file handle, even when parsing fails halfway.
5. Add one case where you re-raise with `from`, and write a comment explaining
   what cause is being preserved.
6. Grep your files for `except:` and `except Exception:`. Remove or narrow every
   one. No `pass` in an except block.

Run the program with valid input, invalid input, and a missing file. Three
different behaviours, all intentional.

## Stretch

Add a `--debug` flag. Without it, expected errors print one line. With it, the full
traceback prints. That is the difference between an operator-facing tool and a
developer-facing one, and it belongs behind a flag.

## Traps

> [!WARNING]
> A bare `except:` catches `KeyboardInterrupt`, so Ctrl-C stops working. Catch the
> specific exception you can actually recover from.

> [!WARNING]
> `except Exception as e: print(e)` loses the traceback and hides bugs. If you are
> not recovering, do not catch.

> [!WARNING]
> Raising inside an `except` without `from` replaces the cause. Use
> `raise NewError(...) from exc` when the lower-level error is still useful.
