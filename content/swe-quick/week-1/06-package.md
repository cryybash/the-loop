---
day: 6
title: Package the tool
minutes: 75
type: build
objective: Build a wheel, install it in a clean environment, and run its entry point.
cold_open: 1
done_when:
  - "`dist/*.whl` exists and installs into a fresh virtual environment"
  - the console command runs outside the source tree and prints its version
  - dependencies are declared with bounds and no undeclared import is needed
sources:
  - title: Python Packaging User Guide
    url: https://packaging.python.org/en/latest/
    kind: primary
  - title: pyproject.toml specification
    url: https://packaging.python.org/en/latest/specifications/pyproject-toml/
    kind: primary
  - title: uv documentation — projects
    url: https://docs.astral.sh/uv/guides/projects/
    kind: practice
---

## Why this matters

"It works in my checkout" is not a deliverable. Packaging is how code becomes
something another machine can install, upgrade, and remove. It also forces the
dependency question: what do you actually import, and which versions are you
willing to support? A wheel that installs cleanly is the difference between a demo
and a tool.

## The idea

`pyproject.toml` declares the build system, metadata, dependencies, and entry
points. A `src/` layout keeps the importable package separate from tests and docs,
so an accidental `import app` from the checkout does not mask a packaging bug. A
wheel is a built artifact; a source distribution is the recipe.

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "bookmarks"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["fastapi>=0.115,<1", "uvicorn>=0.30,<1"]

[project.scripts]
bookmarks = "bookmarks.cli:main"
```

Bounds are a promise: `>=` for the minimum you tested, `<` for the next major you
have not. A lock file records the exact resolution for one environment; it does not
replace declared ranges.

## Build

1. Create this layout:

   ```text
   swe/
     pyproject.toml
     src/bookmarks/__init__.py
     src/bookmarks/cli.py
     tests/
   ```

2. Put `__version__ = "0.1.0"` in `__init__.py` and a `main()` in `cli.py` that
   prints the version and `--help`.
3. Declare the package, the console script, and the runtime dependencies you
   actually import.
4. Build a wheel with `uv build` or `python -m build`. If neither is available,
   `pip wheel . -w dist` is enough.
5. Create a fresh virtual environment **outside** the repo, install the wheel, and
   run `bookmarks --version` and `bookmarks --help`.
6. Run `python -c "import bookmarks; print(bookmarks.__file__)"` in the clean
   environment and confirm it points at the installed package, not the source tree.
7. Record the commands and output in `swe/package.md`.

Do not install the wheel into your development environment to "test" it; that
reuses the source tree and hides missing files.

## Stretch

Build a source distribution, inspect its contents, and install it in another clean
environment. Then add an optional dependency group for tests and show that the
runtime install does not pull it in.

## Traps

> [!WARNING]
> A flat layout with `app.py` at the root can make the checkout importable by
> accident. The `src/` layout makes the installed package the only one on the path.

> [!WARNING]
> An unbounded dependency range means a future release can break your install
> without a code change. Bound the major version you have not tested.

> [!WARNING]
> A console script that imports from `tests` or a local path fails outside the
> checkout. Test the wheel in a clean environment before you call it packaged.
