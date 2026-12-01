---
day: 5
title: Functions and the death of script mode
minutes: 75
type: build
objective: Turn a top-to-bottom script into named, testable units.
cold_open: 1
done_when:
  - no logic runs at import time
  - every function is 15 lines or fewer
  - main() reads like a table of contents
  - the program behaves identically to the script it replaced
sources:
  - title: Python docs — Defining functions
    url: https://docs.python.org/3/tutorial/controlflow.html#defining-functions
    kind: primary
  - title: Python docs — __main__ and import
    url: https://docs.python.org/3/library/__main__.html
    kind: primary
  - title: Python Morsels — functions exercises
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

You have five calculators because when a script got messy you started a new file.
The refactor is the skill you skipped. A function is not "code in a box"; it is a
named seam where you can test one behaviour without running the rest. The test
suite in week 2 is impossible until this session lands, and the capstone in week 4
is impossible without it.

## The idea

A pure function takes values, returns a value, and touches nothing else. It is the
easiest thing in programming to test. A procedure does I/O and is allowed to be
awkward. The mistake is mixing them: a function that reads `input()`, computes, and
prints cannot be reused, tested, or called with a different source.

```python
def withdraw(balance: float, amount: float) -> float:
    if amount <= 0:
        raise ValueError("amount must be positive")
    if amount > balance:
        raise ValueError("insufficient funds")
    return balance - amount

def main() -> None:
    balance = float(input("balance: "))
    amount = float(input("amount: "))
    try:
        print(withdraw(balance, amount))
    except ValueError as exc:
        print(f"error: {exc}")
```

`if __name__ == "__main__": main()` is not ceremony. It means importing the file
does not run it, which is what lets a test import `withdraw` without side effects.

## Build

Pick one of your old scripts: `banking.py`, `slotmachine.py`, or a calculator.
Copy it to `refactor.py`; do not edit the original.

1. Read it top to bottom and write a one-line description of each thing it does.
   If you cannot describe a chunk in one line, it is two chunks.
2. For each line that touches `input()`, `print()`, a file, or `random`, mark it
   as a boundary. Everything else should become pure.
3. Extract functions with verb names: `parse_bet`, `spin`, `payout`, `apply_bet`.
   Each takes what it needs as arguments and returns a result. No globals.
4. Write `main()` that wires the boundaries to the pure functions. It should read
   as a table of contents: get input, validate, compute, render, repeat.
5. Delete the original top-level code. Keep behaviour identical.
6. Check: no function over 15 lines; no `print` outside `main()` and render
   helpers; no `global`; no logic at import time.

If the original used `random`, pass a `random.Random` instance or a seed into the
pure function. That single change makes the result reproducible and testable.

## Stretch

Write a second `main()` that runs the same pure functions against a list of
scripted inputs instead of `input()`. No new logic, just a different boundary.
That is the shape every CLI test will take from here on.

## Traps

> [!WARNING]
> A mutable default (`def f(x, acc=[])`) is created once, at definition time, and
> shared by every call. Use `None` and create the list inside.

> [!WARNING]
> `print()` as a return value is a dead end. If a function's only output is
> printed text, you cannot assert on it without capturing stdout. Return the value;
> let the caller render it.

> [!WARNING]
> Globals make functions lie about their inputs. If `spin()` reads `BALANCE` from
> module scope, a reader cannot know what it depends on. Pass it in.
