---
day: 4
title: Data structures
minutes: 90
type: build
objective: Choose a structure by the operations it must support and measure the trade.
cold_open: 1
done_when:
  - "`structures.py` implements a stack, a queue, and a hash map with the same test contract"
  - each structure names the complexity of its main operations
  - one workload shows why a list is the wrong queue for a large input
sources:
  - title: MIT OCW — 6.006 data structures
    url: https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/
    kind: primary
  - title: Python docs — collections
    url: https://docs.python.org/3/library/collections.html
    kind: primary
  - title: VisuAlgo — data structures
    url: https://visualgo.net/en
    kind: practice
---

## Why this matters

The data structure is the shape of the solution. A queue built on `list.pop(0)`
looks correct and becomes quadratic under load. A hash map turns a duplicate check
from a scan into a lookup. A stack is the natural model for undo, parsing, and the
call stack itself. Choosing well is mostly about naming the operations you need.

## The idea

- **Array/list**: indexed access O(1), append at the end O(1) amortised, insert or
  remove at the front O(n).
- **Stack**: last in, first out; push and pop O(1).
- **Queue**: first in, first out; use `collections.deque` for O(1) at both ends.
- **Hash map**: average O(1) lookup, insert, and delete; worst case O(n) under
  collisions.
- **Tree**: ordered operations and range queries, often O(log n) when balanced.

```python
from collections import deque

stack = [1, 2, 3]
stack.append(4)
top = stack.pop()

queue = deque([1, 2, 3])
queue.append(4)
first = queue.popleft()
```

The complexity is a promise about growth, not a stopwatch. A structure with a worse
complexity can win on small inputs because constants matter. Measure when the input
is large enough for the growth term to dominate.

## Build

1. Implement `Stack`, `Queue`, and `HashMap` in `structures.py` using only the
   standard library primitives. Each exposes `add`, `remove`, `peek` or `get`, and
   `size`.
2. Write one shared test suite that runs against all three where the operation
   makes sense. Document the differences in the contract.
3. Add a benchmark for 10_000 and 100_000 items comparing `list.pop(0)` with
   `deque.popleft()`. Record the trend and explain it.
4. Use the hash map to count words in a text file. Compare with a list scan for the
   same input.
5. Write `notes/structures.md` with a table: operation, list, deque, dict, and the
   complexity.
6. Break one assumption: mutate a dict while iterating it, record the error, and
   fix it by iterating a copy.

Do not implement a hash function from scratch unless you want the stretch. The
point is the operation trade.

## Stretch

Implement a fixed-size ring buffer for a queue with O(1) operations and bounded
memory. Explain when it is better than `deque` and when it silently loses data.

## Traps

> [!WARNING]
> `list.pop(0)` is O(n) because every remaining element shifts. It is correct and
> still the wrong queue for large inputs.

> [!WARNING]
> A dict key must be hashable. A list cannot be a key; a tuple can, if its elements
> are hashable.

> [!WARNING]
> Average O(1) is not a guarantee. An adversarial input can cause collisions; do
> not build a security boundary on an untrusted hash map alone.
