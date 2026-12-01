---
day: 8
title: "Files, pathlib, JSON, CSV"
minutes: 75
type: build
objective: Persist and load structured data safely.
cold_open: 2
done_when:
  - iocs.py survives a corrupt JSON file without losing the old file
  - CSV export uses newline="" and the csv module
  - no os.path string concatenation remains
  - writes are atomic via a temporary file and replace
sources:
  - title: Python docs — pathlib
    url: https://docs.python.org/3/library/pathlib.html
    kind: primary
  - title: Python docs — json
    url: https://docs.python.org/3/library/json.html
    kind: primary
  - title: Python docs — csv
    url: https://docs.python.org/3/library/csv.html
    kind: primary
---

## Why this matters

The moment a tool remembers something, it can corrupt that something. Half-written
JSON after a crash, a CSV with the wrong line endings, a path joined with string
concatenation that breaks on a space — these are the bugs that make a small tool
untrustworthy. You already built things that wrote files; this session is about
doing it so the file is either the old version or the new version, never a
mutilated third thing.

## The idea

`pathlib.Path` is the path API. `/` joins, `.read_text()` and `.write_text()`
handle encoding, `.exists()`, `.suffix`, `.with_suffix()`, `.parent` are what you
actually need.

```python
from pathlib import Path
import json, os, tempfile

def save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
```

`os.replace` is atomic on the same filesystem. The old file is untouched until the
new one is complete. This is the single most important file-writing pattern in
this course.

JSON is for nested data you control. CSV is for tabular data someone else will open
in a spreadsheet. They are not interchangeable, and CSV needs `newline=""` plus the
`csv` module so quoting and embedded commas are handled.

## Build

Create `iocs.py` — an indicator store for IPs, domains, and hashes.

1. `load(path)` returns a dict with `version` and `indicators`. If the file is
   missing, return an empty store. If it is corrupt JSON, print a specific warning
   and return an empty store **without overwriting** the file.
2. `save(path, store)` uses the atomic pattern above. Validate the shape before
   writing; never persist a half-built dict.
3. `add(store, kind, value, note="")` validates `kind` against a set, rejects
   duplicates, and returns a new store (or mutates deliberately — document which).
4. `export_csv(store, path)` writes `kind,value,note` with `newline=""`. Test a
   value containing a comma and a quote.
5. `main()` supports `add`, `list`, and `export` with `argparse`. The store path
   defaults to `iocs.json` and can be overridden with `--file`.
6. Write a corrupt file by hand (`printf '{"bad"' > iocs.json`) and prove the
   program refuses to clobber it.

## Stretch

Add a schema version and a migration function from version 1 to version 2 that
adds a `created` timestamp to every indicator. Running it twice must be safe.

## Traps

> [!WARNING]
> `open(path, "w")` truncates immediately. If the process dies before the write,
> the old data is gone. Write to a temp file and `os.replace`.

> [!WARNING]
> `json.dump` can fail halfway on an unserialisable value, leaving a partial file.
> Validate first, or serialise to a string with `json.dumps` and then write.

> [!WARNING]
> On Windows, `open(..., "w")` translates `\n`; CSV then gets blank lines. Use
> `newline=""` when handing the file to `csv.writer`. On Linux it is still correct
> and keeps the code portable.
