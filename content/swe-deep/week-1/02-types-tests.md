---
day: 2
title: Types and tests as a contract
minutes: 90
type: build
objective: Let types and tests encode the same contract and fail for the same reason.
done_when:
- the type checker and the tests both run from one command
- a wrong type is caught before runtime or at the boundary
- one integration test uses a temporary resource and cleans it up
sources:
- title: pytest documentation
  url: https://docs.pytest.org/
  kind: primary
- title: Python Packaging User Guide
  url: https://packaging.python.org/en/latest/
  kind: primary
- title: Julia Evans — debugging and systems
  url: https://jvns.ca/
  kind: practice
---

## Why this matters

Types and tests are usually introduced as two separate chores, so teams invest in
one and skip the other. They are two views of the same contract: the type checker
proves the shapes you pass around are consistent before anything runs, and the
tests prove the behaviour you promised actually happens. When they disagree, one
of them is lying about the contract, and you want to know which before a user does.

## The idea

Draw the contract once, then encode it twice. A function signature says "give me
these shapes, get this shape". A test says "given this input, this observable
effect happens". The checker catches an `int` where a `str` belongs at the call
site and in every caller; a test catches a correct-shaped value being handled with
the wrong rule.

The separation matters because they fail differently. Break a type and the checker
fails before the test suite starts (if the checker covers that file). Break a
behaviour and the checker is silent while one test goes red. If both go red for a
type change, your tests are re-testing the checker; if neither goes red, the
contract is not covered.

```python
def apply_discount(total_cents: int, percent: int) -> int:
    if not 0 <= percent <= 100:
        raise ValueError(f"percent out of range: {percent}")
    return total_cents * (100 - percent) // 100
```

Two checks, one contract: the signature promises integers in cents (never floats,
never strings), and the test pins the rounding rule at the boundary (`percent=100`
gives `0`, `percent=0` gives the same total).

## Build

1. Run `mypy --strict svc` (or `pyright --strict`) and fix the errors it reports.
   Then add the same command to a `Makefile` target or a `check` shell script.
2. Add the test command to that same target, so one command runs both. Order them
   checker first: a type error should stop the run before tests spend time.
3. Write a unit test per pure function, including one input that is valid but
   awkward — an empty string, a zero, an exact boundary.
4. Write one integration test that touches a real temporary resource: use pytest's
   `tmp_path` fixture to create a SQLite file or a data directory, exercise the
   real store, and assert both the result and that the fixture cleaned up.
5. Deliberately break one type: change a parameter from `int` to `str` at one call
   site. Record which check fails and the message.
6. Deliberately break one behaviour: change the discount rounding or an off-by-one
   in a range. Record which check fails and the message.
7. Revert both breaks and confirm the one command is green again.

## Stretch

Turn the integration test into a fixture the whole suite shares, then add a second
integration test that runs against the same store concurrently. You will meet the
reason test isolation is a design property, not a pytest trick: two tests sharing
a file only pass when neither assumes it starts from an empty table.

## Traps

> [!WARNING]
> Configuring the type checker to skip tests (`exclude = ["tests"]`, or relying on
> pytest's untyped fixtures) means a wrong type in a test is never caught, and the
> test can pass while asserting something the service can never produce.

> [!WARNING]
> `# type: ignore` and `cast()` silence the checker without changing the value.
> Each one you add is a place the static contract stops. Use them only where you
> can name the runtime check that makes the claim true.

> [!WARNING]
> A test that mocks the function it is supposed to test proves nothing about the
> function. Mock the boundary — the clock, the network, the filesystem — and keep
> the logic under test real.
