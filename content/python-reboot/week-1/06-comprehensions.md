---
day: 6
title: Comprehensions + week 1 retest
minutes: 90
type: review
objective: Transform collections declaratively and know when not to.
cold_open: 1
done_when:
  - no manual append loop remains in pipeline.py
  - one generator expression processes a large input without building a list
  - all week-1 drills are answered from memory before you look
  - the timed retest from a blank file runs and prints a result
sources:
  - title: Python docs — List comprehensions
    url: https://docs.python.org/3/tutorial/datastructures.html#list-comprehensions
    kind: primary
  - title: Python docs — itertools
    url: https://docs.python.org/3/library/itertools.html
    kind: primary
  - title: Exercism — Python track
    url: https://exercism.org/tracks/python
    kind: practice
---

## Why this matters

Comprehensions are the difference between describing a transformation and
simulating it. They are also the fastest way to write unreadable code. Today is
both: use them where they clarify, and keep a plain loop where they do not. The
second half is a timed retest, because the point of week 1 is retrieval under
pressure, not recognition on a page.

## The idea

A list comprehension is a `for` loop with the result first:

```python
names = ["  Bob ", "ALICE", "", "carol"]
clean = [n.strip().title() for n in names if n.strip()]
lengths = {n: len(n) for n in clean}
unique = {n.lower() for n in clean}
total = sum(len(n) for n in clean)          # generator, no list built
```

The order is `[expression for item in iterable if condition]`. A dict or set
comprehension uses the same shape. A generator expression uses parentheses and
produces values lazily — it is consumed once, and it does not allocate the whole
result.

`zip` pairs iterables; `enumerate` gives index and value; `sorted(key=...)` sorts
without mutating.

```python
pairs = list(zip(clean, lengths.values()))       # stops at the shortest
for i, name in enumerate(clean, start=1):
    print(i, name)
ranked = sorted(lengths.items(), key=lambda kv: (-kv[1], kv[0]))
```

The readability rule: if you cannot read the comprehension aloud in one breath,
write the loop. Nested comprehensions with two `for` clauses and a condition are
usually a function waiting to be extracted.

## Build

Create `pipeline.py`. It processes an iterable of raw log records (strings) and
produces a ranked report.

1. `records(lines)` — a generator that parses each line into a dict and silently
   skips malformed ones. No list. Use `yield`.
2. `enrich(records)` — a generator that adds a `domain` key derived from the user
   field, or `"unknown"`.
3. `failures(records)` — return a list of only failed records, using a
   comprehension.
4. `by_domain(records)` — a dict comprehension mapping domain to a list of users,
   deduplicated with a set.
5. `report(records)` — build the final structure with `sorted(key=...)`,
   `enumerate`, and `zip`: rank, count, and first-seen per domain.
6. Feed it 100 000 generated lines and confirm the generator path never builds a
   list of all records. Print the top five domains.

Then close the file and do the retest: 20 minutes, blank file, implement
`format_bytes`, `is_palindrome`, `word_freq`, and `failures_by_ip` without notes.
Run it. Whatever you cannot reproduce is the drill for tomorrow.

## Stretch

Rewrite one comprehension from today as an explicit loop and compare line count
and clarity. Keep the winner. The exercise is judgement, not dogma.

## Traps

> [!WARNING]
> A generator is single-use. Iterating it twice gives nothing the second time.
> If you need two passes, materialise it deliberately or re-create it.

> [!WARNING]
> `[x for x in data if x]` filters falsy values, which silently drops `0` and
> `False`. Be explicit: `if x is not None`.

> [!WARNING]
> `list.sort()` returns `None` and mutates in place. `sorted()` returns a new
> list. Assigning `x = x.sort()` is a classic way to lose your data.
