---
day: 2
title: Control flow and boolean logic
minutes: 75
type: build
objective: Express branching without nesting yourself into a corner.
cold_open: 1
done_when:
  - invalid input produces a specific message, never a traceback
  - no elif chain in validate.py is deeper than three branches
  - one validation chain is rewritten with match/case and a guard
  - all four validators have at least two reject cases each
sources:
  - title: Python docs — More control flow tools
    url: https://docs.python.org/3/tutorial/controlflow.html
    kind: primary
  - title: PEP 634 — Structural pattern matching
    url: https://peps.python.org/pep-0634/
    kind: primary
  - title: Exercism — Python track
    url: https://exercism.org/tracks/python
    kind: practice
videos:
  - id: py-02-guards
    title: Guard clauses flatten the tree
    src: py-02-guards.mp4
    poster: py-02-guards.jpg
    captions: py-02-guards.vtt
    transcript: py-02-guards.md
    duration: 60
    credit: Pilot concept clip — silent text cards; a produced narrated version is planned
    license: private
---

## Why this matters

Deep nesting is where small scripts go to die. Each level of indentation is a
condition you are holding in your head, and the failure path gets further away
from the check that caused it. Validators are the clearest place to feel this:
a port check, an address check, a leap-year check, and a grade check all want to
say "this is wrong, here is why" and get out. Security tooling is mostly
validation — of input, of assumptions, of scope — so the shape of your branching
is the shape of your error reporting.

## The idea

Guard clauses flatten the tree. Check the failure, return or raise, and let the
happy path continue at the left margin.

```python
def set_port(value: str) -> int:
    if not value.strip().isdigit():
        raise ValueError("port must be digits")
    port = int(value)
    if not 1 <= port <= 65535:
        raise ValueError(f"port out of range: {port}")
    return port
```

`if 1 <= port <= 65535` is a chained comparison; Python evaluates it as
`1 <= port and port <= 65535` without repeating `port`.

`match` is not a prettier `switch`. It is structural pattern matching, and its
real value here is guards:

```python
match value:
    case "":
        raise ValueError("empty input")
    case str() as text if text.isdigit():
        return int(text)
    case _:
        raise ValueError(f"not a port: {value!r}")
```

Prefer `match` when you are dispatching on shape or type. Prefer `if` when you
are checking a range. Do not rewrite every chain just because `match` exists.

## Build

Create `validate.py` with four pure functions and a tiny `main()`:

1. `port(value)` — accepts an integer 1–65535 or a numeric string. Returns an
   `int`. Rejects `"0"`, `"65536"`, `"-1"`, `"http"`, and `""`.
2. `ipv4(text)` — accepts four dot-separated decimal octets, each 0–255. Rejects
   leading-zero forms such as `"010.0.0.1"` and anything with a fifth part. It
   does not need to be a routable address.
3. `leap(year)` — returns a `bool`. Divisible by 4, except centuries, except
   every 400 years.
4. `grade(score)` — returns `A`–`F` with guard clauses. Reject scores outside
   0–100 with a specific message, not a traceback.
5. Rewrite `grade()` once with `match/case` and a guard, then keep whichever
   version reads better. Add a comment saying why.
6. `main()` asks for one value, calls the right validator, prints either the
   result or `error: <message>`, and exits with status 1 on bad input.

The functions must not print. Printing belongs to `main()`. That separation is
what makes them testable next week.

## Stretch

Add `cidr(text)` that accepts `"10.0.0.0/24"` and returns `(network, prefix)`.
Reject prefixes above 32 and host bits set below the mask. You will meet the same
logic in the networking course, so keep the error messages precise.

## Traps

> [!WARNING]
> `and` binds tighter than `or`. `a or b and c` is `a or (b and c)`, which is
> rarely what the sentence in your head meant. Parenthesise when mixing them.

> [!WARNING]
> `match` is not a switch. A bare name in a pattern captures, it does not compare.
> `case port:` matches everything. Use `case str() as port` or a literal.

> [!WARNING]
> `int("07")` is fine, but `int(" 7 ")` is also fine and `int("7.0")` is not.
> Decide what your validator accepts before you write the check, then test the
> boundary on both sides.
