---
day: 1
title: Values, types, and truth
minutes: 75
type: build
objective: Predict the type and truthiness of a value before the interpreter tells you.
cold_open: 1
done_when:
  - "`python3 values.py` prints four correct type names and four truth values"
  - the file contains a case where `bool(\"0\")` is True and one where `bool(\" \")` is True
  - "`python3 -c \"import values\"` has no side effects and exits 0"
sources:
  - title: Python Tutorial — using the interpreter
    url: https://docs.python.org/3/tutorial/interpreter.html
    kind: primary
  - title: Python docs — built-in types
    url: https://docs.python.org/3/library/stdtypes.html
    kind: primary
  - title: Python Morsels — exercises
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

Small scripts fail on small assumptions: a number arrives as text, an empty string
is treated as a missing value, a float is compared for exact equality, or `None` is
mistaken for `0`. Those bugs are cheap to prevent and expensive to find in a log
parser at midnight. The first skill is prediction: know what type a value is and
whether it is true before you branch on it.

## The idea

Python has a small set of core types: `int`, `float`, `str`, `bool`, `None`, plus
collections. A value's type decides which operations are legal. Truthiness has one
rule: empty and zero are false. `0`, `0.0`, `""`, `[]`, `{}`, `set()`, and `None`
are falsy; almost everything else is truthy.

```python
print(type(3), type(3.0), type("3"), type(True))   # int float str bool
print(bool(0), bool(""), bool("0"), bool(" "))     # False False True True
print(0 == 0.0, 0 is 0.0)                           # True False
print(int("12"), float("1.5"), str(12))             # 12 1.5 '12'
```

`==` compares values; `is` compares object identity. Use `is` only with `None`,
`True`, `False`, and your own sentinels. Convert at the boundary: if input arrives
as text, parse it once and fail with a useful message rather than letting a string
travel through the program.

## Build

Write `values.py` from a blank file. It is the first module of a log-triage tool.

1. Create four variables: an integer, a float, a string that looks like a number,
   and `None`. Print each value and its type on one line.
2. Print the truthiness of `0`, `""`, `"0"`, `" "`, `[]`, and `None`, labelled.
3. Write `parse_port(text: str) -> int` that accepts `"8080"` and rejects `"http"`,
   `""`, and `"-1"` with `ValueError`. Use `int()` and an explicit range check.
4. Add a self-test at the bottom under `if __name__ == "__main__":` with six
   assertions covering the accepted and rejected cases. Print `OK` only after they
   pass.
5. Import the module from another file and confirm the self-test does not run on
   import.

Keep the file under 40 lines. No external dependencies.

## Stretch

Add `parse_bool(text)` that accepts `true/false`, `yes/no`, and `1/0` case
insensitively, and rejects everything else. Decide whether `"0"` should be false
or an error, and write the reason in a comment.

## Traps

> [!WARNING]
> `bool("False")` is `True`. Any non-empty string is truthy, including the word
> "false". Parse text explicitly; do not branch on the string itself.

> [!WARNING]
> `0.1 + 0.2 == 0.3` is `False`. Use `math.isclose` for measurements and `Decimal`
> for money. Do not compare raw floats for equality.

> [!WARNING]
> `int(" 42 ")` works, but `int("42\n")` also works while `int("4 2")` does not.
> Normalise whitespace deliberately instead of assuming input is clean.
