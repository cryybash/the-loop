---
day: 23
title: Documentation
minutes: 75
type: ship
objective: Explain the tool without help.
cold_open: 4
done_when:
  - the README has what, why, install, use, and limits
  - every command in the README was copy-pasted and works
  - one worked example shows real output, not invented output
  - --help is consistent with the README
sources:
  - title: Diátaxis — documentation structure
    url: https://diataxis.fr/
    kind: reference
  - title: Make a README
    url: https://www.makeareadme.com/
    kind: practice
  - title: Python Packaging — README and metadata
    url: https://packaging.python.org/en/latest/guides/writing-pyproject-toml/#readme
    kind: primary
---

## Why this matters

The README is the interface for everyone who is not you in six months. It is also
the test of whether the tool has a clear purpose: if you cannot write the first
paragraph without hedging, the tool is still fuzzy. Documentation is not a
victory lap after shipping; it is the last design pass.

## The idea

Separate the four jobs. A tutorial teaches; a how-to solves a task; a reference
lists the facts; an explanation gives the why. A README is mostly a landing page
plus a quickstart, with links out to the rest.

Order that works:

1. **What it is** — one sentence, no marketing.
2. **Why it exists** — the problem, in the operator's language.
3. **Install** — one command, tested on a clean shell.
4. **Quickstart** — one example with real output.
5. **Usage** — the commands and flags, in a table.
6. **Limits** — what it does not do, and why.
7. **Development** — tests, lint, build.

The quickstart is a promise. If the output in the README does not match the
program, the README is a bug.

## Build

1. Create `README.md` with the seven sections above. Keep it under 120 lines.
2. Run every command in it verbatim in a fresh shell. Fix the command, not the
   reader.
3. Capture real output for the worked example. Do not retype numbers.
4. Add a `--help` pass: every subcommand has a one-line `help=`, every argument
   has a `help=`, and the epilog links to the README.
5. Add a `LIMITS.md` or a limits section: no live capture, no PCRE, no IPv6,
   single file only — whatever is true. Limits build trust faster than features.
6. Add a short "Development" section: `uv sync`, `uv run pytest`, `uv run ruff
   check`, `uv build`.
7. Read the README as a stranger. Every undefined term is a hole.

## Stretch

Add a `docs/` folder with one how-to ("triage a gzipped auth log") and one
explanation ("how the threshold works"). Link them from the README. Do not
duplicate the reference.

## Traps

> [!WARNING]
> Aspirational docs describe features you intend to build. Delete every sentence
> that is not true of the current binary.

> [!WARNING]
> Screenshots go stale and cannot be copied. Use text output in a code block.

> [!WARNING]
> A README that starts with installation before saying what the tool is assumes
> the reader already wants it. State the problem first.
