---
day: 2
title: Control flow and guard clauses
minutes: 75
type: build
objective: Keep the happy path at the left margin and make every branch testable.
cold_open: 1
done_when:
  - "`classify.py` returns one of four labels for every input and never crashes on a string"
  - every guard clause returns early; no branch is deeper than two levels
  - a table of eight inputs and expected labels is in the file as a self-test
sources:
  - title: Python Tutorial — control flow tools
    url: https://docs.python.org/3/tutorial/controlflow.html
    kind: primary
  - title: Python docs — the `if` statement
    url: https://docs.python.org/3/reference/compound_stmts.html#the-if-statement
    kind: primary
  - title: Python Morsels — conditional logic
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

A log parser is a chain of decisions: is this line an error, is the source trusted,
is the timestamp in range, should this be counted or dropped. When those decisions
nest, the happy path moves right and the failure cases hide. Guard clauses put the
normal case first and handle the exceptions at the top. The result is code you can
read at a glance and test one branch at a time.

## The idea

`if` evaluates truthiness, not just `True`/`False`. `elif` stops at the first match.
`for` iterates over a sequence; `while` repeats until a condition changes. Use
`break` to stop and `continue` to skip one item, but prefer a guard clause when the
condition is about the whole function.

```python
def classify(line: str) -> str:
    if not line.strip():
        return "blank"
    if "ERROR" in line:
        return "error"
    if "WARN" in line:
        return "warn"
    return "info"
```

Each branch returns, so there is no `else` ladder to follow. A guard clause is a
refusal: blank, malformed, or out of scope. The happy path is the last line, not a
deeply indented block.

## Build

1. Write `classify.py` with `classify(line: str) -> str` returning `blank`,
   `error`, `warn`, or `info`. Rules: blank means whitespace only; `ERROR` wins over
   `WARN`; matching is case-sensitive for this exercise.
2. Add `severity(line: str) -> int` returning 3, 2, 1, or 0 for the same labels.
   Use a dict lookup, not a chain of `if`s.
3. Make every rejection explicit. Return `blank` for `""` and `"   "`, and do not
   let `None` reach the string methods.
4. Add a self-test table with eight inputs and expected labels, including mixed case
   and a line containing both words.
5. Run the self-test. Then change the rule order and watch one case fail. Restore
   it.

Do not use regular expressions yet. The point is the branch shape, not pattern
matching.

## Stretch

Rewrite `classify` to return a small dataclass with `label`, `severity`, and
`reason`. Keep the guard clauses and add one test per reason. Explain why returning
data is easier to extend than returning a string.

## Traps

> [!WARNING]
> `elif` is not a fallback for an error. If an unexpected value should be rejected,
> return or raise explicitly instead of letting the final `else` swallow it.

> [!WARNING]
> A loop that appends to a list and then checks the list is often a missing
> `any()` or `all()`. Prefer the expression when the intent is a predicate.

> [!WARNING]
> Mutating a list while iterating over it skips elements. Iterate over a copy or
> build a new list.
