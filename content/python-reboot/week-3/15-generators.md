---
day: 15
title: Iterators and generators
minutes: 75
type: build
objective: Process more data than fits in RAM.
cold_open: 3
done_when:
  - stream.py reads a 1M-line log without loading it
  - memory stays flat while the file size grows (watch RSS)
  - yield is used for the record pipeline
  - itertools.islice is used at least once
sources:
  - title: Python docs — Generators
    url: https://docs.python.org/3/tutorial/classes.html#generators
    kind: primary
  - title: Python docs — itertools
    url: https://docs.python.org/3/library/itertools.html
    kind: primary
  - title: Python docs — Iterator protocol
    url: https://docs.python.org/3/library/stdtypes.html#iterator-types
    kind: primary
---

## Why this matters

A 40 MB `auth.log` on a laptop is fine. A 4 GB one is not, and the difference is
whether you wrote `readlines()` or a generator. Security work is full of files that
are larger than memory: packet captures, audit logs, disk images. The streaming
habit is what lets the same script run on a Raspberry Pi and a server.

## The idea

An iterable can produce an iterator. An iterator has `__next__` and raises
`StopIteration` when done. A generator function is the easy way to write one:
every `yield` suspends the function and hands back a value.

```python
def records(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:                 # one line at a time
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            yield parse(line)

def take(stream, n):
    from itertools import islice
    return list(islice(stream, n))

for rec in records("auth.log"):
    aggregate(rec)
```

The file handle is closed when the generator is exhausted or garbage-collected;
using it as a context manager inside the generator makes the lifetime obvious.
`itertools.islice` takes the first `n` without consuming the rest. `chain`,
`groupby`, `tee` and `accumulate` are worth reading about, but `islice` is the one
you will use this week.

Memory stays flat because only one line and one aggregate exist at a time. If you
build a list of all records, you have undone the point.

## Build

Create `stream.py` that summarises a large log.

1. Generate a 1M-line test file with a small script. Include blank lines,
   comments, malformed lines, and 20 distinct IPs.
2. `records(path)` — a generator yielding parsed dicts, skipping malformed lines
   and counting them in a mutable counter passed in (or returned separately).
3. `failures(records)` — a generator filtering to `status=fail`.
4. `by_ip(records)` — aggregate into a `Counter` without storing records.
5. `top(records, n=10)` — use `islice` somewhere in the pipeline, and explain in
   a comment why that is the right place.
6. `main(path)` — print total lines, parsed, malformed, and the top five IPs.
7. While it runs, watch RSS with `ps -o rss= -p $$` in another shell, or
   `/usr/bin/time -v`. Record the number in a comment. Then compare with a
   `readlines()` version on the same file and write down both numbers.

The comparison is the deliverable. "It streams" is a claim until you have two
numbers.

## Stretch

Process two files in one pass with `itertools.chain`, then use `groupby` to emit
per-hour summaries. Remember that `groupby` only groups adjacent items, so the
input must be sorted by the key first.

## Traps

> [!WARNING]
> A generator is exhausted after one pass. If you need to iterate twice, either
> re-create it or materialise deliberately and accept the memory cost.

> [!WARNING]
> `list(records)` inside the generator defeats the entire exercise. Keep the list
> at the boundary only, and only for small outputs.

> [!WARNING]
> A generator that opens a file and is abandoned before exhaustion may not close
> promptly. Prefer a `with` block inside the generator, or close it explicitly.
