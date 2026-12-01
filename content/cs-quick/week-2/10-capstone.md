---
day: 10
title: Extend and explain the interpreter
minutes: 120
type: project
objective: Add one language feature, test it, and explain the data structures and cost behind it.
cold_open: 2
done_when:
  - "`calc.py run` evaluates a program with variables, blocks, and one new feature"
  - "`pytest -q` passes and includes a rejection test for the new feature"
  - "`notes/interpreter.md` explains the token, tree, environment, and one complexity trade"
sources:
  - title: Crafting Interpreters
    url: https://craftinginterpreters.com/
    kind: primary
  - title: Python docs — dataclasses
    url: https://docs.python.org/3/library/dataclasses.html
    kind: primary
  - title: Nand2Tetris
    url: https://www.nand2tetris.org/
    kind: practice
---

## Why this matters

This is the artifact the course points at: a small language you built from
characters to values, with tests and an explanation. The feature you add is less
important than the finish: it must parse, evaluate, fail clearly, and be covered by
a test. Explaining the cost proves you understand the machine you built, not just
the syntax you copied.

## The idea

A language is four layers:

1. **Characters → tokens.** The lexer decides what is a number, a name, or an
   operator.
2. **Tokens → tree.** The parser encodes precedence and grouping.
3. **Tree → values.** The evaluator walks the tree with an environment.
4. **Values → output.** The CLI formats results and errors.

Pick one feature that fits the existing layers: comparison and `if`, a `while`
loop, function definitions, or string values. Write the grammar change first, then
the parser, then the evaluator, then the test. A feature that requires a rewrite of
every layer is too big for the capstone.

Cost: a tree walk is `O(nodes)` per evaluation. An environment lookup is `O(depth)`
if it walks parent scopes, or average `O(1)` with a flat map and explicit scope
chains. Say which one you built and why.

## Build

This is the course capstone.

1. Freeze the current behaviour with tests: arithmetic, precedence, variables,
   blocks, and the three error cases.
2. Choose one feature and write its grammar rule and examples in
   `notes/interpreter.md`.
3. Implement the tokenizer (if needed), parser, AST node, and evaluator. Keep each
   layer separate.
4. Add at least four tests: the happy path, a boundary, a rejection, and a scoping
   case for the new feature.
5. Add a `--trace` or `--ast` mode that shows the structure. Use it to debug one
   case before you claim it works.
6. Write the complexity note: evaluation cost, environment lookup, and one place
   where a different data structure would change the cost.
7. Run the interpreter on a short program that uses every feature and paste the
   output into the notes.

Do not add a feature you cannot test. Cut it and write down why.

## Stretch

Add a small standard library function (for example `max(a, b)`) and explain how
name resolution finds it. Then add a step limit so a `while` program cannot run
forever, and test the limit.

## Traps

> [!WARNING]
> Adding a feature by special-casing the evaluator instead of extending the grammar
> creates a second language. Change the grammar and the tree.

> [!WARNING]
> A new feature without a rejection test is half-built. Invalid syntax and invalid
> runtime values both need a defined error.

> [!WARNING]
> A tree walk that re-evaluates the same subtree repeatedly can hide exponential
> cost. Measure with a counter before you optimise.
