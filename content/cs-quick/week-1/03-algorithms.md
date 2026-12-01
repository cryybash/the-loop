---
day: 3
title: Algorithms and correctness
minutes: 75
type: build
objective: State an algorithm's invariant and use it to explain why the result is correct.
cold_open: 1
done_when:
  - "`search.py` implements linear and binary search with the same contract"
  - the binary search invariant is written in the docstring and checked in a test
  - a sorted-input precondition is rejected or documented, not silently assumed
sources:
  - title: MIT OCW — 6.006 Introduction to Algorithms
    url: https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/
    kind: primary
  - title: Python docs — bisect
    url: https://docs.python.org/3/library/bisect.html
    kind: primary
  - title: VisuAlgo — algorithm visualisations
    url: https://visualgo.net/en
    kind: practice
---

## Why this matters

An algorithm is a claim that a procedure always produces the right answer. Without
an invariant you can only test examples, and examples are exactly the cases you
already thought of. The invariant is the sentence that survives every loop
iteration; it is what turns "it worked on my input" into "it works for every valid
input".

## The idea

Linear search checks every element until it finds the target. Binary search halves
a sorted range, so it needs a precondition: the data is sorted. Its invariant is
that if the target exists, it is inside `[low, high]`. Each step preserves that
statement and shrinks the range.

```python
def binary_search(items: list[int], target: int) -> int:
    low, high = 0, len(items) - 1
    while low <= high:
        mid = (low + high) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
```

Correctness has two parts: partial correctness (if it returns, the answer is right)
and termination (it always returns). The invariant gives the first; the shrinking
range gives the second.

## Build

1. Implement `linear_search(items, target)` and `binary_search(items, target)` with
   the same return contract: index or -1.
2. Write the binary-search invariant in the docstring. Add an assertion or comment
   inside the loop that states what is true before and after each step.
3. Write tests: empty list, one element, target at the start, middle, end, missing
   target, and duplicates. Decide what index duplicates should return and document
   it.
4. Add a precondition helper `is_sorted(items)`. Decide whether `binary_search`
   should raise, assert, or document the requirement. Write the reason.
5. Time both searches on 10, 1_000, and 100_000 sorted items. Report the trend, not
   a single lucky number.

Do not copy a library implementation. Write the loops and explain the bounds.

## Stretch

Implement `bisect_left` behaviour: return the insertion point for a missing target.
Then explain why off-by-one errors cluster at the boundary conditions you listed.

## Traps

> [!WARNING]
> `mid = (low + high) // 2` can overflow in fixed-width languages. Python integers
> do not, but the same expression in C or Java needs `low + (high - low) // 2`.

> [!WARNING]
> Binary search on an unsorted list is not "sometimes wrong"; it is meaningless.
> State and enforce the precondition.

> [!WARNING]
> A loop that does not shrink the range can run forever. Check that every branch
> moves `low` or `high`.
