---
day: 7
title: Cost and Big-O
minutes: 75
type: build
objective: Estimate an algorithm's growth from its loops and confirm it with measurements.
cold_open: 2
done_when:
  - "`complexity.py` contains O(1), O(log n), O(n), and O(n^2) examples with counts"
  - the measured growth is compared with the predicted growth in a table
  - one constant-factor surprise is explained rather than hidden
sources:
  - title: MIT OCW — 6.006 complexity
    url: https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/
    kind: primary
  - title: Big-O Cheat Sheet
    url: https://www.bigocheatsheet.com/
    kind: practice
  - title: Python docs — timeit
    url: https://docs.python.org/3/library/timeit.html
    kind: primary
---

## Why this matters

Big-O is how you compare algorithms before you have a benchmark, a load test, or a
production incident. It is not a stopwatch; it is a statement about growth. A
function that is fine at 100 items can be unusable at 100_000. Knowing which term
dominates tells you whether to optimise, cache, or change the data structure.

## The idea

Big-O describes an upper bound on growth as the input size grows, ignoring
constants and lower-order terms. `O(1)` is constant, `O(log n)` halves the problem,
`O(n)` touches each item once, `O(n log n)` is a good sort, and `O(n^2)` is a
nested loop over the same input.

```python
def count_pairs(items):          # O(n^2)
    total = 0
    for a in items:
        for b in items:
            total += 1
    return total

def has_duplicate(items):        # O(n) average with a set
    seen = set()
    for item in items:
        if item in seen:
            return True
        seen.add(item)
    return False
```

Counting operations is more reliable than timing for small inputs. Timings include
startup, cache effects, and noise. Use `timeit` for a rough check, then explain the
shape rather than pretending the numbers are exact.

## Build

1. Write four functions: constant lookup in a dict, binary search on a sorted list,
   a single pass over a list, and a nested pass producing pairs.
2. For each, count the dominant operation for n = 10, 100, 1_000. Put the counts in
   a table and label the growth.
3. Measure each with `timeit` for the same sizes. Compare the trend with the count;
   note where constants or noise dominate.
4. Add a case where an `O(n^2)` function is faster than an `O(n log n)` one at
   n = 10. Explain why Big-O does not promise a winner at every size.
5. Write `notes/complexity.md` with the table, the predicted growth, and one
   decision you would make differently at 1_000_000 items.
6. Find one hidden loop in a library call you use (for example `list.pop(0)` or
   `"x" in list`) and name its complexity.

Do not present a single timing as proof. Use counts and trends.

## Stretch

Implement a sort and count comparisons for random and already-sorted input. Explain
why the same algorithm has different best and worst cases and why Big-O usually
describes the worst.

## Traps

> [!WARNING]
> Big-O ignores constants. A tight `O(n^2)` loop can beat a heavy `O(n log n)` one
> for small n; choose based on the input sizes you actually have.

> [!WARNING]
> Average case is not worst case. A hash map is average O(1) and worst O(n) under
> collisions; do not expose it to adversarial keys without care.

> [!WARNING]
> A benchmark without a warm-up and repeated runs is noise. State the method and
> the variance before drawing a conclusion.
