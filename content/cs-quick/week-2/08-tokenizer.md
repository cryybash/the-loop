---
day: 8
title: Tokenizer and parser
minutes: 90
type: build
objective: Turn text into tokens and tokens into a tree without evaluating anything yet.
cold_open: 2
done_when:
  - "`calc.py tokenize \"1 + 2 * (3 - 4)\"` prints six tokens and their positions"
  - the parser builds a tree with the correct precedence and parentheses
  - an invalid token and a missing parenthesis both raise a clear error with a position
sources:
  - title: Crafting Interpreters — scanning and parsing
    url: https://craftinginterpreters.com/
    kind: primary
  - title: Python docs — ast
    url: https://docs.python.org/3/library/ast.html
    kind: primary
  - title: Nand2Tetris — compilers
    url: https://www.nand2tetris.org/
    kind: practice
---

## Why this matters

Every language tool starts by turning a stream of characters into structured data.
A tokenizer answers "what are the pieces"; a parser answers "how do they fit
together". Separating those questions makes both testable. It is also the cleanest
example of abstraction in the course: the evaluator never sees a character.

## The idea

A token has a type, a value, and a position. A lexer scans left to right and emits
tokens: number, plus, star, left paren, right paren, end. A recursive-descent parser
uses one function per precedence level. For arithmetic: `expression` handles `+`
and `-`, `term` handles `*` and `/`, and `factor` handles numbers and parentheses.

```text
expression := term (("+" | "-") term)*
term       := factor (("*" | "/") factor)*
factor     := NUMBER | "(" expression ")"
```

A grammar is a contract. Precedence is encoded by which function calls which.
Parentheses override it by calling back to the top. A parse error should name the
token and position, not just "syntax error".

## Build

1. Write `tokenize(text)` returning a list of tokens with type, value, and offset.
   Support integers, `+`, `-`, `*`, `/`, `(`, `)`, and whitespace. Reject any other
   character with its position.
2. Write a recursive-descent parser for the grammar above. Build a small AST with
   tuples or dataclasses: `("num", 3)`, `("bin", "+", left, right)`.
3. Add a `--tokens` mode that prints the token list, and a `--parse` mode that
   prints the tree.
4. Test precedence: `1 + 2 * 3` must parse as `1 + (2 * 3)`. Test parentheses:
   `(1 + 2) * 3` must group the other way.
5. Test errors: `1 +`, `(1 + 2`, `1 $ 2`. Record the message and position for each.
6. Do not evaluate yet. The parser's output must be inspectable on its own.

Keep the AST simple. Do not build a general-purpose language in this session.

## Stretch

Add unary minus and a power operator with right associativity. Explain how the
grammar changes and which ambiguity you had to resolve.

## Traps

> [!WARNING]
> A parser that evaluates while parsing mixes two concerns and makes precedence
> bugs hard to see. Build the tree first.

> [!WARNING]
> `1 - 2 - 3` is left-associative: `(1 - 2) - 3`. A right-associative parser gives
> a different answer. Encode the rule deliberately.

> [!WARNING]
> Skipping whitespace is not the same as ignoring unknown characters. An unknown
> character must produce an error with a position.
