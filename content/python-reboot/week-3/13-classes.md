---
day: 13
title: Classes done properly
minutes: 75
type: build
objective: Model a thing with invariants.
cold_open: 3
done_when:
  - an Indicator with invalid state cannot be constructed
  - repr(indicator) is valid Python that recreates an equal object
  - equality is value-based and hashing agrees with it
  - from_line() constructs an indicator from one log line
sources:
  - title: Python docs — Classes
    url: https://docs.python.org/3/tutorial/classes.html
    kind: primary
  - title: Python docs — Special method names
    url: https://docs.python.org/3/reference/datamodel.html#special-method-names
    kind: primary
  - title: Python Morsels — classes exercises
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

Your OOP so far is `__init__`, `self`, and methods. That is a record with functions
attached. The useful part of a class is the invariant: the thing that must stay
true for the object to mean anything. An indicator with an empty value or an
unknown kind is not an indicator; it is a bug waiting to reach the report. Put the
check at construction and every method downstream can stop re-checking.

## The idea

A class is data plus the operations that preserve its meaning.

```python
class Port(int):
    def __new__(cls, value: int) -> "Port":
        if not 1 <= value <= 65535:
            raise ValueError(f"port out of range: {value}")
        return super().__new__(cls, value)

    def __repr__(self) -> str:
        return f"Port({int(self)})"
```

For ordinary value objects, a dataclass does most of this. The methods that matter:

- `__repr__` — for debugging. Make it unambiguous and copy-pasteable.
- `__eq__` — value equality, returning `NotImplemented` for foreign types.
- `__hash__` — if instances are immutable and equal objects must hash equal.
- `@property` — a computed value or a validated read, not a way to hide a public
  attribute.
- `@classmethod` — an alternate constructor such as `from_line`.

`self` is just the first parameter. A method that never uses `self` is a function
that belongs at module level.

## Build

Build the real `Indicator` class in `src/iocdb/models.py`.

1. Keep the frozen dataclass, but add the invariant in `__post_init__`: kind in a
   known set, non-empty value, value length limit, note length limit.
2. Write `__repr__` as `Indicator(kind='ip', value='10.0.0.1', note='')` — valid
   Python, no angle brackets. Test that `eval(repr(x)) == x` for a simple instance.
3. Write `__eq__` that compares kind and value case-insensitively where that makes
   sense, and returns `NotImplemented` for non-Indicator objects. Add `__hash__`
   consistent with it.
4. Add `@classmethod from_line(cls, line: str)` that parses `kind=value # note`
   and raises a named error on malformed input.
5. Add a `display` property that returns `value` for IPs, lower-cased for domains,
   and the first 12 characters plus `…` for hashes.
6. Add `to_dict()` and `from_dict()` so storage never reaches into attributes.
7. Write tests for every invariant: empty value, bad kind, over-long note,
   equality across case, unequal objects, hash equality.

Do not add inheritance. There is no hierarchy here, only one value type.

## Stretch

Add `__lt__` so indicators sort by kind then value, and use it in the report. Then
add a `Redacted` subclass that overrides `display` — and notice how quickly
inheritance complicates equality. Decide whether composition would be cleaner and
write one sentence saying why.

## Traps

> [!WARNING]
> Defining `__eq__` without `__hash__` makes instances unhashable in Python 3.
> If the object is immutable, define both; if it is mutable, define neither.

> [!WARNING]
> A mutable class attribute is shared by every instance. `tags = []` at class
> level is the same bug as a mutable default argument.

> [!WARNING]
> An anaemic class is a dict with extra steps. If every method is a getter and a
> setter, use a dataclass or a plain dict and put the behaviour in functions.
