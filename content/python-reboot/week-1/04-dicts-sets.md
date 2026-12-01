---
day: 4
title: "Dicts and sets: the workhorses"
minutes: 75
type: build
objective: Count, group, and deduplicate without quadratic loops.
cold_open: 1
done_when:
  - authlog.py makes exactly one pass over the input lines
  - it uses dict.get or setdefault, collections.Counter, and a set
  - output is sorted by count descending, then IP ascending
  - an empty input produces empty output, not a crash
sources:
  - title: Python docs — Mapping types (dict)
    url: https://docs.python.org/3/library/stdtypes.html#mapping-types-dict
    kind: primary
  - title: Python docs — collections.Counter
    url: https://docs.python.org/3/library/collections.html#collections.Counter
    kind: primary
  - title: Exercism — Python track
    url: https://exercism.org/tracks/python
    kind: practice
---

## Why this matters

The first version of most log tools is a nested loop: for every line, scan every
other line. It works on the ten-line sample and dies on the real file. Counting
and grouping are hash-table problems. Once you reach for a dict by reflex you stop
writing code whose runtime depends on how much data you have. This is also the
session where the shape of `auth.log` starts to matter: users, IPs, and status
fields are exactly what you will aggregate in the capstone.

## The idea

A dict maps a hashable key to a value. Lookup is constant time on average. A set
is a dict with no values, which makes it the right tool for "have I seen this".

```python
from collections import Counter

fails = Counter()
seen = set()
for line in lines:
    ip = parse_ip(line)
    if ip is None:
        continue
    seen.add(ip)
    fails[ip] += 1

print(fails.most_common(3))
```

`dict.get(key, default)` avoids the `KeyError` dance. `setdefault(key, [])` is the
grouping idiom, though `defaultdict(list)` is usually cleaner. `Counter` gives you
counting and `most_common` without writing either.

Dicts preserve insertion order. Sorting is still explicit: `sorted(counts.items(),
key=lambda kv: (-kv[1], kv[0]))`. The lambda returns a tuple, and tuple comparison
does the two-level sort you asked for.

## Build

Create `authlog.py` v0. Input is a list of lines like:

```text
2026-11-30T10:12:01Z user=bob ip=10.0.0.7 status=fail
2026-11-30T10:12:04Z user=alice ip=10.0.0.9 status=ok
```

1. `parse_line(line)` returns a `dict` with `user`, `ip`, and `status`, or `None`
   if a required field is missing. Split on whitespace and use
   `part.partition("=")`, not a fixed index.
2. `failures_by_ip(records)` returns a `Counter` of failed attempts per IP.
3. `unique_users(records)` returns a `set` of user names.
4. `over_threshold(counts, threshold)` returns a sorted list of
   `(ip, count)` pairs where count is greater than the threshold.
5. `main()` reads a path from `argv`, processes it once, and prints three blocks:
   failures per IP, unique users, and flagged IPs. Use `--threshold N`, default 5.
6. Handle a missing file and an empty file without a traceback.

The one-pass rule is real: parse each line once, update all aggregations in the
same loop. Do not build a list of records and then loop over it four times.

## Stretch

Add `first_seen` per IP — the earliest timestamp — without a second pass and
without storing all records. Then group failures by user as well, and print the
top three users by failure count.

## Traps

> [!WARNING]
> `counts[ip] += 1` raises `KeyError` on the first sighting. Use
> `counts[ip] = counts.get(ip, 0) + 1`, a `Counter`, or a `defaultdict`.

> [!WARNING]
> `dict.get(key, expensive())` evaluates `expensive()` every time, even when the
> key exists. Pass a value, not a call you did not mean to make.

> [!WARNING]
> Mutating a dict while iterating over it raises `RuntimeError`. Collect keys
> first if you truly must delete during a pass: `for k in list(d):`.
