---
day: 1
title: The core data model
minutes: 75
type: build
objective: Predict the type, truthiness, and identity of any simple value before you run it.
cold_open: 1
done_when:
  - format_bytes(0) is "0 B", 999 is "999 B", 1500 is "1.5 kB", 1_500_000 is "1.5 MB"
  - parse_quantity("3.5kg") returns (3.5, "kg") and rejects "kg", "", and "3.5"
  - a 12-assert self-test at the bottom of the file prints OK
  - you can explain why 0.1 + 0.2 == 0.3 is False and what to use instead
sources:
  - title: Python docs — Data model
    url: https://docs.python.org/3/reference/datamodel.html
    kind: primary
  - title: Python docs — Built-in types
    url: https://docs.python.org/3/library/stdtypes.html
    kind: primary
  - title: Python Morsels — exercises
    url: https://www.pythonmorsels.com/
    kind: practice
videos:
  - id: py-01-identity
    title: Why `is` is not `==`
    src: py-01-identity.mp4
    poster: py-01-identity.jpg
    captions: py-01-identity.vtt
    transcript: py-01-identity.md
    duration: 60
    credit: Pilot concept clip — silent text cards; a produced narrated version is planned
    license: private
---

## Why this matters

Almost every bug in a small tool is a prediction failure. You thought a value was
a number and it was a string; you thought two things were the same and only their
values matched; you thought an empty list was truthy because it exists. In log
triage and security tooling that class of mistake is expensive: a hash compared
with `is`, a port parsed as text, an indicator that "equals" but is not the same
bytes. Today you rebuild the reflex of asking three questions about a value before
you use it: what type is it, is it true, and is it the same object?

## The idea

Types are contracts. `int` and `float` do arithmetic; `str` and `bytes` are
different worlds that never compare equal; `None` means absence and nothing else.

Truthiness has exactly one rule to memorise: empty and zero are false.

```python
print(bool(0), bool(0.0), bool(""), bool([]), bool({}), bool(set()), bool(None))
# False False False False False False False
print(bool("0"), bool("False"), bool([0]))   # True True True — non-empty containers
print(0 == 0.0, 0 is 0.0)                   # True False
print(b"abc" == "abc")                      # False — bytes vs str
```

`==` asks "same value". `is` asks "same object". Use `is` for `None`, `True`,
`False`, and your own sentinels. Everywhere else use `==`. CPython caches small
integers and interns some strings, so `is` will sometimes appear to work on values.
That is an implementation detail, not a guarantee.

Floats are binary fractions. `0.1` cannot be represented exactly, so adding it to
`0.2` lands a hair away from `0.3`. Compare with `math.isclose()` or store money and
measurements as integers or `Decimal`.

## Build

Create `bytesize.py` from a blank file. It is the first piece of a small ops
toolkit, not a tutorial exercise.

1. Write four assertions first, at the bottom, inside
   `if __name__ == "__main__":`. Start with `assert format_bytes(0) == "0 B"`.
   Run the file. It should fail with `NameError`. That is the point.
2. Implement `format_bytes(n: int) -> str` using SI units (1000, not 1024):
   `B`, `kB`, `MB`, `GB`, `TB`. Values below 1000 print as an integer with ` B`.
   Everything else prints with one decimal place, e.g. `1.5 kB`.
3. Implement `parse_quantity(text: str) -> tuple[float, str]`. It accepts
   `"3.5kg"`, `"3.5 kg"`, and `"12MB"`, returning the number and a lower-cased
   unit. It raises `ValueError` for `"kg"`, `""`, `"3.5"`, and anything with a
   negative number.
4. Add the remaining assertions until there are twelve. Cover `0`, `999`,
   `1000`, `1500`, `1_500_000`, a bad unit, an empty string, and a bare number.
5. Print `OK` only after all twelve pass.

Keep the program under 45 lines. If it grows past that, you are solving a problem
you have not defined yet.

## Stretch

Add a `--binary` flag to a tiny `main()` so `format_bytes(1024, binary=True)`
prints `1.0 KiB`. Use `argparse` and keep the pure function pure: the flag belongs
in `main()`, not in `format_bytes`.

## Traps

> [!WARNING]
> `is` is not `==`. `a is b` can be true for two small integers because CPython
> caches them, and false for two equal strings tomorrow. Use `is` only against
> `None` and sentinels.

> [!WARNING]
> `bool("False")` is `True`. Any non-empty string is truthy. If input arrives as
> text, parse it explicitly — do not lean on truthiness.

> [!WARNING]
> `0.1 + 0.2 == 0.3` is `False`. Use `math.isclose(a, b)` for measurements and
> `Decimal` for money. Keep raw floats out of equality checks.
