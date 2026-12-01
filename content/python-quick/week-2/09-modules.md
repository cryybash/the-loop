---
day: 9
title: Modules and packaging
minutes: 75
type: build
objective: Split the tool into importable modules and run it as an installed command.
cold_open: 2
done_when:
  - "`python -m triage --help` and the installed `triage --help` both work"
  - the package has a `__main__.py` and a console entry point that call the same `main()`
  - no import reads a file, starts a server, or prints at import time
sources:
  - title: Python Tutorial — modules
    url: https://docs.python.org/3/tutorial/modules.html
    kind: primary
  - title: Python Packaging User Guide
    url: https://packaging.python.org/en/latest/
    kind: primary
  - title: uv documentation — projects
    url: https://docs.astral.sh/uv/guides/projects/
    kind: practice
---

## Why this matters

A single 300-line script is fine until you need to test one function, reuse the
parser in another tool, or install it on another machine. Modules give you import
boundaries; a package gives you a name and a command. The goal is not a framework.
It is a small tool that can be imported, tested, and installed without copying
files around.

## The idea

A module is a `.py` file. A package is a directory with `__init__.py`. `python -m
package` runs `package/__main__.py`. A console entry point maps a command name to a
function. All three should call the same `main()` so behaviour cannot drift.

```text
triage/
  pyproject.toml
  src/triage/__init__.py
  src/triage/__main__.py
  src/triage/cli.py
  src/triage/core.py
  tests/test_core.py
```

Keep imports at the top, keep side effects out of import time, and keep the CLI
thin. A module that prints when imported is impossible to test and surprising to
reuse. Use `if __name__ == "__main__":` only for a module run as a script; prefer
`__main__.py` for a package.

## Build

1. Move the pure logic to `src/triage/core.py` and the CLI to `src/triage/cli.py`.
2. Add `src/triage/__init__.py` with `__version__` and no side effects.
3. Add `src/triage/__main__.py` that calls `cli.main()` and raises `SystemExit`.
4. Add `pyproject.toml` with the package, a `triage` console script, and the Python
   version. Add `pytest` as a development dependency.
5. Install in editable mode in a virtual environment. Run `triage --help` and
   `python -m triage --help`.
6. Create a second module, `src/triage/report.py`, and import one function from it
   in `core.py`. Prove the tests still pass.
7. Run `python -c "import triage; print(triage.__version__)"` and confirm no output
   or file access happens beyond the version.

Do not put absolute paths or machine-specific values in the package. Configuration
belongs in arguments or environment variables.

## Stretch

Build a wheel and install it into a clean virtual environment. Run the command from
a directory outside the source tree and confirm it still works. Then remove the
install and show that the source checkout is unaffected.

## Traps

> [!WARNING]
> A module named `json.py` or `types.py` shadows the standard library. Name modules
> after what they do, not after a common import.

> [!WARNING]
> Running `python src/triage/cli.py` puts `src/triage` on the path instead of the
> package root. Use `python -m triage` or the installed command.

> [!WARNING]
> Import-time work makes tests slow and side effects surprising. Move it into a
> function called by `main()`.
