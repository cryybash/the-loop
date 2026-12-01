---
day: 10
title: "Tooling day: uv, ruff, pytest, git"
minutes: 75
type: build
objective: Own the environment instead of fighting it.
cold_open: 2
done_when:
  - uv run pytest works from a clean shell
  - ruff check and ruff format --check both pass
  - git log shows five meaningful commits
  - .gitignore excludes .venv, data, and caches
sources:
  - title: uv docs
    url: https://docs.astral.sh/uv/
    kind: primary
  - title: Ruff docs
    url: https://docs.astral.sh/ruff/
    kind: primary
  - title: Pro Git — recording changes
    url: https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository
    kind: primary
---

## Why this matters

You had eight `myenv/` directories and no `pyproject.toml`. That is not a
character flaw; it is what happens when the tooling is invisible. The modern
stack is small and fast: `uv` creates the environment and the lockfile, `ruff`
lints and formats, `pytest` runs the tests, `git` records the decisions. Learn the
four commands today and you stop losing afternoons to imports that work in one
terminal and not another.

## The idea

A project is a directory with a `pyproject.toml` and a lockfile. `uv sync` reads
them and makes `.venv/` match. `uv run <cmd>` runs inside that environment without
activating anything. There is no global install and no "which python am I using".

```bash
uv init --package triage
uv add pyyaml
uv sync
uv run pytest -q
uv run ruff check --fix .
uv run ruff format .
git init && git add -A && git commit -m "chore: project skeleton"
```

`ruff check` finds problems; `ruff format` rewrites layout. They are separate
commands, and the config lives in `pyproject.toml`. Pin the line length once and
stop arguing with the formatter.

Commits are notes to your future self. One logical change per commit, imperative
subject, no "stuff". Five real commits today is the target, not one giant blob.

## Build

Turn `src/iocdb` into a properly managed project.

1. From the project root, create `pyproject.toml` if it does not exist. Require
   Python 3.12+, add `pytest` and `ruff` as dev dependencies.
2. `uv sync`. Confirm `.venv/` exists and `uv run python -c "import iocdb"` works.
3. Add `[tool.ruff]` with `line-length = 100` and
   `select = ["E", "F", "I", "UP", "B", "SIM"]`. Run `ruff check --fix`, then
   `ruff format`, then commit.
4. Add `.gitignore`: `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`,
   `.ruff_cache/`, `data/`, `*.db`. Commit it before anything else.
5. Write one trivial passing test in `tests/test_models.py` so `uv run pytest`
   is green. Commit.
6. Make five commits total, each with a clear subject: skeleton, models,
   storage, cli, tests. If you have been working without git, reconstruct them
   honestly from the current state.
7. Run everything from a fresh shell in a different directory to prove `uv run`
   does not depend on your aliases.

## Stretch

Add a `Makefile` with `test`, `lint`, `fmt`, and `check` targets that call `uv run`.
Then add a GitHub Actions workflow that runs the same four commands. Do not add a
badge; add the workflow so the commands are documented in code.

## Traps

> [!WARNING]
> `pip install` into the system interpreter is how environments rot. If a command
> only works after `source .venv/bin/activate`, prefer `uv run`.

> [!WARNING]
> `git add .` will happily commit `.env`, keys, and databases. Write `.gitignore`
> first, then check `git status` before every commit.

> [!WARNING]
> Running `ruff format` before `ruff check --fix` can produce a large diff that
> mixes style and logic. Run check first, review, then format.
