---
day: 22
title: "Polish, lint, types, package"
minutes: 75
type: ship
objective: Make it feel professional.
cold_open: 4
done_when:
  - uv tool install . works from a clean shell
  - triage --version prints the package version
  - ruff check and the type checker are both clean
  - the built wheel installs in a temporary environment and runs
sources:
  - title: uv docs — Building and publishing
    url: https://docs.astral.sh/uv/guides/package/
    kind: primary
  - title: Python Packaging — pyproject.toml
    url: https://packaging.python.org/en/latest/guides/writing-pyproject-toml/
    kind: primary
  - title: Ruff docs — Configuration
    url: https://docs.astral.sh/ruff/configuration/
    kind: primary
---

## Why this matters

"Works on my machine" is a property of the shell you happened to use. A package
with an entry point is a tool: install it, type `triage`, get the program. This
session is the difference between a folder of Python and something you can hand to
another operator. It is also where you find out that your imports assumed the
current directory.

## The idea

`pyproject.toml` declares the package, dependencies, and a console script.

```toml
[project]
name = "triage"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = []

[project.scripts]
triage = "triage.cli:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

`uv build` produces a wheel and an sdist in `dist/`. `uv tool install .` installs
the wheel into an isolated environment and puts `triage` on `PATH`. If that works
from a directory that is not the project root, your imports are correct.

Version should have one source. Either read it from `importlib.metadata.version(
"triage")` at runtime, or keep it in one module and reference it from the build
config. Two hand-edited copies drift within a week.

## Build

1. Fill in `pyproject.toml`: name, version, description, readme, license,
   requires-python, dependencies, and the `[project.scripts]` entry.
2. Add `__version__` via `importlib.metadata`, not a literal, and wire
   `--version` to it.
3. Run `uv run ruff check .` and fix everything. Then `uv run ruff format .`.
4. Run the type checker. Fix errors in public signatures first; a stray `Any` in
   the CLI is next.
5. `uv build`. Inspect the wheel with `unzip -l dist/*.whl` and confirm every
   module and the `entry_points.txt` are present.
6. `uv tool install . --force`. Run `triage --version` and
   `triage scan /tmp/sample.log` from `/tmp`, not the project root.
7. Uninstall with `uv tool uninstall triage`, then install the wheel file directly
   to prove it is self-contained: `uv tool install dist/triage-0.1.0-py3-none-any.whl`.
8. Commit with a message that says what the tool now is, not "fix stuff".

## Stretch

Add a `--version` test and a smoke test that runs the installed console script with
`subprocess.run(["triage", "--version"])`. Then add a `MANIFEST.in` or hatch config
for any data file the package needs, and prove it ships.

## Traps

> [!WARNING]
> Package data (templates, dictionaries, fixtures) is not included by default.
> Test the installed wheel, not the source tree.

> [!WARNING]
> `uv tool install .` can reuse a cached build. Use `--force` when you are
> iterating on packaging, or you will debug a stale artifact.

> [!WARNING]
> A console script that imports a module by a relative path works in the repo and
> fails after install. Run from `/tmp` every time you change packaging.
