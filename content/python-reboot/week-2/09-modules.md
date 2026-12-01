---
day: 9
title: "Modules, packages, imports"
minutes: 75
type: build
objective: Split a program along seams that don't leak.
cold_open: 2
done_when:
  - python -m iocdb runs from the project root
  - there are no circular imports and the import graph is acyclic
  - __init__.py exports a tiny public API and nothing else
  - storage can be imported without importing the CLI
sources:
  - title: Python docs — Modules
    url: https://docs.python.org/3/tutorial/modules.html
    kind: primary
  - title: Python docs — Packages
    url: https://docs.python.org/3/tutorial/modules.html#packages
    kind: primary
  - title: Python Packaging — pyproject.toml guide
    url: https://packaging.python.org/en/latest/guides/writing-pyproject-toml/
    kind: primary
---

## Why this matters

Every program you have written is one file. That works until it is 600 lines and
you cannot remember which function writes the file and which one prints the
report. A package is not bureaucracy; it is a set of named boundaries that stop
changes from rippling. The import graph is a design diagram you can check: if
`storage` imports `cli`, your layers are upside down.

## The idea

A module is a `.py` file. A package is a directory with `__init__.py`. Running
`python -m package` executes `package/__main__.py`, which is the clean entry point.

```text
src/iocdb/
├── __init__.py      # public API only
├── __main__.py      # python -m iocdb
├── models.py        # dataclasses, validation
├── storage.py       # JSON/CSV, no printing
└── cli.py           # argparse, printing, exit codes
```

Dependencies point one way: `cli → storage → models`. `models` imports nothing from
the package. `storage` never imports `cli`. `__init__.py` re-exports the three
names a caller actually needs, and nothing else.

`from .models import Indicator` is an explicit relative import inside a package.
`from iocdb.models import Indicator` is absolute and works from tests. Pick one
style per project; this course uses absolute imports in tests and relative imports
inside the package.

## Build

Convert `iocs.py` into a package.

1. Create `src/iocdb/` with the five files above.
2. Move the data shape into `models.py` as a frozen dataclass `Indicator` with
   `kind`, `value`, `note`, and a `validate()` that raises `ValueError`.
3. Move load/save/export into `storage.py`. It takes a `Path` and returns data; it
   never prints.
4. Move `argparse` and all printing into `cli.py`. It returns an exit code.
5. `__main__.py` is three lines: import `main` from `cli`, call it, raise
   `SystemExit` with its return value.
6. `__init__.py` exports `Indicator`, `load`, `save`. Nothing else.
7. Run `python -m iocdb list --file /tmp/iocs.json` from the project root.
8. Draw the import graph on paper. Any cycle is a bug: move the shared piece down
   a layer or merge the modules.

Do not add `sys.path` hacks. If `python -m iocdb` cannot find the package, your
layout or your working directory is wrong, and a hack will hide it until install
time.

## Stretch

Add `src/iocdb/report.py` that imports `storage` and renders a text summary. Keep
`cli` importing both. Confirm that adding `report` touched no other file.

## Traps

> [!WARNING]
> Circular imports usually mean two modules share a concept. Extract the shared
> part into a third module rather than moving imports inside functions.

> [!WARNING]
> A directory without `__init__.py` is a namespace package in Python 3, which can
> appear to work and then fail when installed. Be explicit for application code.

> [!WARNING]
> Naming a module after a standard library module (`json.py`, `csv.py`, `types.py`)
> shadows it and produces bizarre import errors. Name by domain, not by format.
