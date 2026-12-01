---
day: 2
title: Abstraction and interfaces
minutes: 75
type: build
objective: Design one interface that hides a detail and prove the caller does not depend on it.
cold_open: 1
done_when:
  - "`store.py` exposes put/get/delete and hides the backing dict"
  - a test replaces the backing store without changing the caller
  - one leaky abstraction is named and removed or documented
sources:
  - title: OSSU — computer science curriculum
    url: https://github.com/ossu/computer-science
    kind: primary
  - title: Python docs — abstract base classes
    url: https://docs.python.org/3/library/abc.html
    kind: primary
  - title: teachyourselfcs — programming
    url: https://teachyourselfcs.com/
    kind: practice
---

## Why this matters

A program is a stack of promises. The CPU promises `mov`, the OS promises `read`,
the library promises `sort`, and your code promises a function. When a promise
leaks — the caller reaches into the implementation, or the interface exposes a
detail that should be private — every future change becomes a negotiation. Good
abstraction is not cleverness; it is deciding what the caller is allowed to know.

## The idea

An interface is a small set of operations with a contract: inputs, outputs,
errors, and side effects. The implementation is hidden behind it. A useful test is
substitution: if you can replace the implementation with another one that satisfies
the contract, the callers should not change.

```python
class Store:
    def put(self, key: str, value: str) -> None: ...
    def get(self, key: str) -> str | None: ...
    def delete(self, key: str) -> bool: ...

class MemoryStore(Store):
    def __init__(self) -> None:
        self._data: dict[str, str] = {}
```

The underscore is a convention, not a lock. Python trusts the programmer; the
interface is a design decision, not an enforcement mechanism. Keep the public
surface small, name the errors, and do not expose the dict itself.

## Build

1. Write `store.py` with the `Store` interface and a `MemoryStore` implementation.
2. Write a caller `save_note(store, key, text)` that uses only the interface.
3. Write a second implementation, `FileStore`, that writes one file per key in a
   temporary directory. It must satisfy the same contract.
4. Run the same tests against both implementations. The caller must not change.
5. Add one failure case: `get` on a missing key returns `None`, and `delete` on a
   missing key returns `False`.
6. Find one place where the implementation leaked into the caller (type check,
   private attribute, or dict-specific method) and remove it.
7. Write `notes/abstraction.md` with the contract and the substitution test.

Do not use a database or a network. The point is the boundary, not the storage.

## Stretch

Add a `Store` implementation that logs every operation, then compose it around
`MemoryStore`. Explain why composition is often a better extension point than
inheritance.

## Traps

> [!WARNING]
> An interface with ten methods is usually three interfaces. Split by the reason
> the caller uses it, not by the implementation's internal structure.

> [!WARNING]
> Returning the internal dict breaks the boundary even if the method is named
> `get_all`. Return a copy or an iterator with a documented contract.

> [!WARNING]
> An abstraction that exposes every error from the layer below is a wrapper, not
> an abstraction. Translate failures into the terms the caller understands.
