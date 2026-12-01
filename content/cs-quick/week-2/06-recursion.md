---
day: 6
title: Recursion and the call stack
minutes: 75
type: build
objective: Write a recursive function with a proven base case and explain its stack depth.
cold_open: 2
done_when:
  - "`recursion.py` implements factorial, a tree walk, and a divide-and-conquer sum"
  - each function has a base case that is tested directly
  - a deep input raises `RecursionError` and the report explains the limit
sources:
  - title: Python docs — recursion limit
    url: https://docs.python.org/3/library/sys.html#sys.getrecursionlimit
    kind: primary
  - title: MIT OCW — 6.006 recursion
    url: https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/
    kind: primary
  - title: VisuAlgo — recursion
    url: https://visualgo.net/en
    kind: practice
---

## Why this matters

Recursion is the natural shape for trees, parsing, and divide-and-conquer. It is
also the fastest way to write a function that never returns or overflows the stack.
The difference is a base case you can point at and a recursive step that provably
moves toward it. Once you see the call stack, recursion stops being mysterious.

## The idea

A recursive function calls itself on a smaller input. The base case returns without
recursing. The recursive case must make progress: a smaller number, a shorter list,
a subtree. Induction is the proof: if the base case is right and each step is right
assuming the smaller call is right, the whole function is right.

```python
def total(node):
    if node is None:
        return 0
    return node.value + total(node.left) + total(node.right)
```

Each call adds a frame to the stack. Python's default recursion limit is around
1000, so a linear recursion over 100_000 items fails even though the code is
correct. Convert to a loop when the depth is data-dependent.

## Build

1. Write `factorial(n)` with a base case at `n == 0`. Test 0, 1, 5, and a negative
   input (raise `ValueError`).
2. Build a small binary tree as nested dicts or a dataclass. Write `total(node)`
   and `depth(node)` recursively. Test an empty tree, one node, and an unbalanced
   tree.
3. Write `merge_sum(items)` that splits a list in half, sums each half recursively,
   and combines. Test an empty list and an odd length.
4. Call `factorial(2000)` and record the `RecursionError`. Then rewrite it as a
   loop and show the same result without the depth limit.
5. Explain in `notes/recursion.md` why the tree walk is safe on a balanced tree but
   the linear recursion is not safe on a long list.

Do not raise the recursion limit to make the test pass. That moves the failure, not
the fix.

## Stretch

Memoise a recursive function with `functools.lru_cache` and show the call count
before and after. Then explain why memoisation changes the complexity but not the
stack depth.

## Traps

> [!WARNING]
> A base case that is never reached is an infinite recursion. Check that every
> recursive call has a strictly smaller input.

> [!WARNING]
> Recursion on a linked list or a long file is O(n) stack. Use a loop when the
> depth is proportional to the data size.

> [!WARNING]
> A recursive function that mutates a shared list can produce duplicate work or
> wrong results. Prefer returning a new value.
