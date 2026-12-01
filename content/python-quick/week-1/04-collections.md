---
day: 4
title: Lists, dicts, and sets
minutes: 75
type: build
objective: Choose the collection that matches the question and iterate it without surprises.
cold_open: 1
done_when:
  - "`collections_lab.py` counts by source with a dict, deduplicates with a set, and orders with `sorted(key=...)`"
  - the top-three query is deterministic when counts tie
  - one example shows why a list membership check is the wrong choice at scale
sources:
  - title: Python Tutorial — data structures
    url: https://docs.python.org/3/tutorial/datastructures.html
    kind: primary
  - title: Python docs — sorting HOW TO
    url: https://docs.python.org/3/howto/sorting.html
    kind: primary
  - title: Python Morsels — collections
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

Most small tools are collection problems wearing a costume: count events by source,
deduplicate indicators, sort the top talkers, join two lists by a key. Picking the
wrong structure turns a clear loop into a performance bug or an ordering bug. The
choice is a design decision, not a matter of taste.

## The idea

A list is ordered and allows duplicates. A dict maps unique keys to values and
preserves insertion order. A set stores unique values and answers membership fast.
Use a dict for counting, a set for "have I seen this", and a list when order is the
point.

```python
events = ["a", "b", "a"]
counts: dict[str, int] = {}
for event in events:
    counts[event] = counts.get(event, 0) + 1

unique = set(events)
top = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:3]
```

`dict.get(key, default)` avoids a `KeyError`. `collections.Counter` does the same
job with less code. `sorted` returns a new list; `list.sort()` mutates. A tuple key
lets you sort by more than one field.

## Build

1. Write `collections_lab.py` with a list of at least eight log lines containing
   three sources, one repeated source, and one duplicate line.
2. Count lines by source using a dict. Print the counts.
3. Deduplicate the lines with a set and print how many duplicates were removed.
4. Sort sources by count descending, then name ascending. Print the top three.
5. Implement the same top-three with `collections.Counter.most_common` and compare
   the tie behaviour. Fix it if the order differs.
6. Show the cost of `if line in lines` inside a loop versus `if line in seen_set`.
   Use a small timing snippet or explain the complexity; do not invent a benchmark.
7. Add assertions for the count, the unique count, and the top-three order.

Keep the data in code for this session; file input is next.

## Stretch

Group events by hour using a dict of lists, then print a sorted timeline. Explain
why `defaultdict(list)` is clearer than a manual `if key not in` check.

## Traps

> [!WARNING]
> Iterating a dict and changing it raises `RuntimeError`. Iterate over
> `list(counts)` or build a new dict.

> [!WARNING]
> Sets are unordered. If output order matters, sort before printing; do not rely on
> insertion order from a set.

> [!WARNING]
> `sorted(counts, key=counts.get, reverse=True)` is not deterministic on ties. Add a
> second key when the output is user-visible.
