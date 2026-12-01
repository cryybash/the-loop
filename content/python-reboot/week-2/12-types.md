---
day: 12
title: Types, dataclasses + week 2 retest
minutes: 90
type: review
objective: Make wrong code hard to write.
cold_open: 2
done_when:
  - zero Any appears in public function signatures
  - a type checker reports no errors on the package
  - models use @dataclass(frozen=True) and modern list[str] syntax
  - iocs is rewritten from memory, tests first, in 45 minutes
sources:
  - title: Python docs — typing
    url: https://docs.python.org/3/library/typing.html
    kind: primary
  - title: Python docs — dataclasses
    url: https://docs.python.org/3/library/dataclasses.html
    kind: primary
  - title: Pyright docs — type checking
    url: https://microsoft.github.io/pyright/
    kind: practice
---

## Why this matters

Annotations are executable documentation that a tool can check. They catch the
"string where a Path was expected" bug before you run the program, and they make
the shape of a function legible at a glance. Dataclasses remove the boilerplate
around small value objects. Together they are how a Python codebase stays readable
after the third month.

## The idea

An annotation is a claim about a value. A checker verifies the claims it can see.

```python
from dataclasses import dataclass, field

@dataclass(frozen=True, slots=True)
class Indicator:
    kind: str
    value: str
    note: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)

def load(path: str | Path) -> dict[str, list[Indicator]]:
    ...
```

`frozen=True` makes instances immutable and hashable when their fields are; it is
the default for values that represent data rather than state. `slots=True` removes
the per-instance `__dict__` and catches typos on assignment. `default_factory`
exists because a mutable default is shared.

Use built-in generics: `list[str]`, `dict[str, int]`, `str | None`. The old
`typing.List` forms are still valid but are noise in new code.

`Any` is an escape hatch that switches the checker off for that value. One `Any`
in a public signature and everything downstream of it is unchecked. Avoid it; if
you cannot express the type, that is information about the design.

## Build

1. Annotate every public function in `iocdb`. Start with `models.py` and
   `storage.py`; leave `cli.py` for last.
2. Convert `Indicator` to `@dataclass(frozen=True, slots=True)`. Keep the
   validation in `__post_init__` so an invalid instance cannot exist.
3. Replace `Optional[X]`, `List[X]`, `Dict[K, V]` with `X | None`, `list[X]`,
   `dict[K, V]` throughout.
4. Run `uv run pyright` (or `uvx pyright`). Fix every error. Suppress none with
   `# type: ignore` without a comment explaining why.
5. Add a `Protocol` for the storage backend you will build in day 14. Do not
   implement it yet; just write the shape.
6. Close the file. In 45 minutes, rewrite `iocs` from memory with tests first:
   write the failing test, run it, implement, run it. Commit whatever you have at
   the buzzer. The gap between memory and code is the week-3 drill list.

## Stretch

Add a `NewType` for a validated IP string and a `Literal` for indicator kinds.
See how far the checker can push validation into the type system before it becomes
ceremony, then keep only the parts that caught a real bug.

## Traps

> [!WARNING]
> Type hints do not enforce anything at runtime. `def f(x: int)` happily accepts
> `"3"` unless you check. Annotate for readers and tools; validate at boundaries.

> [!WARNING]
> `list[str] | None` and `list[str] = []` are different claims. The first says
> absence is possible; the second quietly shares a mutable default if you are not
> using a dataclass factory.

> [!WARNING]
> `# type: ignore` without a code or comment hides future errors on the same line.
> Prefer `# type: ignore[arg-type]  # third-party stub is wrong` so the reason is
> reviewable.
