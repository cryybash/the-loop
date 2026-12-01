---
day: 9
title: Evaluator and environment
minutes: 90
type: build
objective: Evaluate the tree with a scoped environment and make every failure explicit.
cold_open: 2
done_when:
  - "`calc.py run \"let x = 2; x * (3 + 1)\"` prints 8"
  - an unknown variable and division by zero each raise a clear error with the expression
  - a variable assigned in a block does not leak outside it
sources:
  - title: Crafting Interpreters — evaluating expressions
    url: https://craftinginterpreters.com/
    kind: primary
  - title: Python docs — data model
    url: https://docs.python.org/3/reference/datamodel.html
    kind: primary
  - title: Nand2Tetris — compilers
    url: https://www.nand2tetris.org/
    kind: practice
---

## Why this matters

An evaluator is where the tree becomes behaviour. It is also where scope, errors,
and side effects enter. A tiny environment teaches the same questions a real
language faces: where does a name live, what happens when it is missing, and can a
block change something outside it? Those questions matter in every program you
write.

## The idea

An environment maps names to values. Evaluation walks the AST: a number returns
itself, a binary node evaluates both sides and applies the operator, a variable
looks up its name. A block creates a child environment so assignments inside do not
leak. `let` binds in the current scope; an assignment updates an existing binding or
fails.

```python
def evaluate(node, env):
    kind = node[0]
    if kind == "num":
        return node[1]
    if kind == "var":
        if node[1] not in env:
            raise EvalError(f"unknown variable: {node[1]}")
        return env[node[1]]
    if kind == "bin":
        left = evaluate(node[2], env)
        right = evaluate(node[3], env)
        return apply(node[1], left, right)
```

Errors are part of the language. Divide by zero, unknown name, and type mismatch
should say what failed, not produce a Python traceback. Use a small exception class
that carries the expression.

## Build

1. Add `var`, `let`, and `block` nodes to the parser. `let x = expr;` binds;
   `{ ... }` creates a child scope.
2. Write `evaluate(node, env)` for numbers, variables, binary operators, let, and
   block. Support `+ - * /` on integers only.
3. Add an `Environment` class with `get`, `set`, `define`, and `child`. A block uses
   a child; a lookup walks to the parent.
4. Raise `EvalError` for unknown variables, division by zero, and non-integer
   operands. Include the variable or operator in the message.
5. Test: `let x = 2; x * (3 + 1)` returns 8; `let x = 1; { let x = 2; x }; x`
   returns 1; `x` alone raises.
6. Add a `--trace` mode that prints each node and its result. Use it on one
   expression and explain the order.

Do not add functions or loops yet. The capstone is where the language grows.

## Stretch

Add `if` with a truthiness rule and a comparison operator. Decide whether `0` is
false or an error, and write the reason in the language notes.

## Traps

> [!WARNING]
> A block that reuses the parent environment leaks bindings. Create a child scope
> and look up through the parent.

> [!WARNING]
> Evaluating both sides before checking the operator is fine for arithmetic, but it
> is wrong for short-circuit logic. Decide the evaluation order deliberately.

> [!WARNING]
> A Python exception escaping the evaluator makes the language leak its
> implementation. Translate it into a language-level error with context.
