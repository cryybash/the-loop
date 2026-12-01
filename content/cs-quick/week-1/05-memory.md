---
day: 5
title: Memory and lifetime
minutes: 90
type: build
objective: Explain what a name refers to, when an object can be freed, and why mutation is shared.
cold_open: 1
done_when:
  - "`memory_lab.py` shows two names bound to one list and a copy that is independent"
  - the report distinguishes identity, equality, and lifetime with examples
  - a reference cycle is created, observed with gc, and collected
sources:
  - title: Python docs — data model
    url: https://docs.python.org/3/reference/datamodel.html
    kind: primary
  - title: Python docs — gc
    url: https://docs.python.org/3/library/gc.html
    kind: primary
  - title: OSTEP — memory virtualisation
    url: https://pages.cs.wisc.edu/~remzi/OSTEP/
    kind: practice
---

## Why this matters

Most "it changed somewhere else" bugs are aliasing bugs: two names point at one
mutable object, one of them mutates it, and the other sees the change. Most "memory
leak" bugs in managed languages are actually retained references, not freed memory.
Knowing the difference between a name, an object, and a reference makes both
diagnosable.

## The idea

A variable is a name bound to an object. Assignment copies the reference, not the
object. `is` compares identity; `==` compares value. Mutable objects (lists, dicts,
sets) are shared through every reference. Immutable objects (ints, strings, tuples
of immutables) cannot be changed in place, so rebinding is the only update.

```python
a = [1, 2]
b = a           # same object
c = a.copy()    # new list, same item references
a.append(3)
print(b, c)     # [1, 2, 3] [1, 2]
print(a is b, a is c)   # True False
```

Python frees an object when its reference count reaches zero. Cycles need the
cyclic garbage collector. `sys.getrefcount` and `gc.get_objects` are diagnostic
tools, not something to build on. In a long-lived process, a growing cache or a
global list is a more common retention cause than a missing `free`.

## Build

1. Write `memory_lab.py`. Create a list, bind a second name, and show that a
   mutation through one is visible through the other.
2. Make an independent copy with `.copy()`, `copy.copy`, and `copy.deepcopy`.
   Show the difference with a nested list.
3. Show identity versus equality for two equal lists and for two equal strings.
4. Create a reference cycle with two objects that refer to each other. Delete the
   external names, call `gc.collect()`, and record the collected count.
5. Use `sys.getrefcount` on a value in a function and explain why the count is one
   higher than you might expect.
6. Write `notes/memory.md`: names, objects, references, copies, and lifetime, each
   with one example from the lab.

Do not use `ctypes` or manual memory APIs. The goal is the model, not the internals.

## Stretch

Use `weakref` to hold a reference that does not keep an object alive. Show the
object disappearing after the strong reference is deleted. Explain one real use
(cache, observer, parent link).

## Traps

> [!WARNING]
> `b = a` does not copy a list. `b = a[:]` copies one level; nested lists are still
> shared. Use `deepcopy` when the nested structure must be independent.

> [!WARNING]
> `a == b` can be true while `a is b` is false. Tests that assert identity are
> testing the implementation, not the value.

> [!WARNING]
> A reference cycle is collected, but a cache that never evicts is not. Retention
> is usually a design bug, not a missing `del`.
