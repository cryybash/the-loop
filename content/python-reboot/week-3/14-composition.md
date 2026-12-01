---
day: 14
title: "Composition, ABCs, protocols"
minutes: 75
type: build
objective: Swap implementations without touching callers.
cold_open: 3
done_when:
  - three storage backends sit behind one interface
  - the CLI contains zero if backend == ... branches
  - adding a fourth backend touches exactly one file
  - the backend is chosen once, at the boundary
sources:
  - title: Python docs — abc
    url: https://docs.python.org/3/library/abc.html
    kind: primary
  - title: Python docs — typing.Protocol
    url: https://docs.python.org/3/library/typing.html#typing.Protocol
    kind: primary
  - title: Python docs — Data model, inheritance
    url: https://docs.python.org/3/reference/datamodel.html
    kind: primary
---

## Why this matters

The `if backend == "json"` branch is the shape of a design that will fight you.
Every new storage format edits the CLI, the tests, and the report. The alternative
is not "more OOP"; it is one narrow interface and several implementations that
satisfy it. This is the session where you stop inheriting for reuse and start
composing for substitution.

## The idea

An interface is a promise: these methods, these arguments, these return types.
Python has two ways to express it.

```python
from typing import Protocol

class Store(Protocol):
    def load(self) -> list[Indicator]: ...
    def save(self, items: list[Indicator]) -> None: ...

class JsonStore:
    def __init__(self, path: Path) -> None: self.path = path
    def load(self) -> list[Indicator]: ...
    def save(self, items: list[Indicator]) -> None: ...

def build_report(store: Store) -> str:
    return render(store.load())
```

`Protocol` is structural: any object with matching methods qualifies, no import
required. `abc.ABC` is nominal: subclasses declare intent and get
`@abstractmethod` enforcement at instantiation. Use `Protocol` for boundaries you
do not own; use `ABC` when you want a shared partial implementation.

The caller depends on the interface, not the implementation. The choice of
implementation happens once, in `cli.py`, based on a flag. After that, no code
knows or cares which one it got.

## Build

Refactor `iocdb` storage into three backends.

1. Define `Store` as a `Protocol` in `storage.py` with `load`, `save`, and
   `export_csv`.
2. Implement `JsonStore`, `CsvStore`, and `MemoryStore`. JSON is the default.
   CSV stores a flat table; note the limitation in the docstring. Memory is for
   tests.
3. Add `make_store(kind: str, path: Path) -> Store` — the only place that maps a
   string to a class. Raise a named error for an unknown kind.
4. Change `cli.py` to call `make_store(args.backend, path)` once, then pass the
   result to every command. Delete every backend branch from the command bodies.
5. Update tests to run the same contract against all three backends with
   `pytest.mark.parametrize`. The contract is: save then load returns equal
   indicators; missing data returns empty; malformed data raises the same error.
6. Add a fourth backend — SQLite via `sqlite3` — and confirm the only file you
   edited was `storage.py` plus the factory line.

## Stretch

Add a `CountingStore` decorator that wraps any `Store` and counts calls. Use it in
a test to prove the CLI loads exactly once per command. Composition, not
inheritance.

## Traps

> [!WARNING]
> Inheriting from a concrete class to reuse three methods drags the parent's state
> and assumptions along. Wrap it and delegate instead.

> [!WARNING]
> A `Protocol` is not checked at runtime. `isinstance(x, Store)` raises unless the
> protocol is `@runtime_checkable`, and even then it only checks method names.

> [!WARNING]
> If `make_store` returns `Any`, the whole boundary is unchecked. Annotate it as
> `Store` and let the checker verify every implementation.
