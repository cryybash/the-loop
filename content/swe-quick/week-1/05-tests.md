---
day: 5
title: Tests that earn their keep
minutes: 90
type: build
objective: Write tests that fail for the right reason and would catch a real regression.
cold_open: 1
done_when:
  - "`pytest` runs at least eight tests, including one parametrised case and one rejection"
  - a deliberately broken implementation makes the relevant tests fail
  - "`swe/tests/README.md` says what is unit-tested and what is not"
sources:
  - title: pytest documentation
    url: https://docs.pytest.org/
    kind: primary
  - title: Python documentation — unittest.mock
    url: https://docs.python.org/3/library/unittest.mock.html
    kind: primary
  - title: Test-Driven Development by Example — Kent Beck (book scope)
    url: https://www.oreilly.com/library/view/test-driven-development/0321146530/
    kind: practice
---

## Why this matters

A test suite is not a coverage number. It is a set of claims about behaviour that
run on every change. A test that passes when the function returns `None` proves
nothing. A test that fails with a useful message when the validation is removed is
worth more than twenty tests that only exercise the happy path.

## The idea

A test has three parts: arrange, act, assert. One behaviour per test. Name it after
the behaviour, not the function. Prefer a real value over a mock; mock the boundary
you do not control (network, clock, filesystem) and keep the logic real.

```python
import pytest
from app.validate import normalise_url

@pytest.mark.parametrize("raw, expected", [
    ("https://example.com/a", "https://example.com/a"),
    ("https://example.com/a#frag", "https://example.com/a"),
])
def test_normalise_url(raw, expected):
    assert normalise_url(raw) == expected

def test_rejects_ftp():
    with pytest.raises(ValueError, match="scheme"):
        normalise_url("ftp://example.com/file")
```

Unit tests are fast and local. Integration tests exercise a real boundary: the
database, the HTTP layer, the filesystem. Use both, and keep the integration set
small enough to run on every commit. Test the contract, not the implementation
detail.

## Build

1. Create `swe/app/validate.py` with `normalise_url(raw)` and `parse_tags(text)`.
   Rules: only `http`/`https`, strip fragments, reject empty host, lower-case the
   scheme and host, limit to five tags.
2. Write `swe/tests/test_validate.py` with at least eight tests. Include a
   parametrised table, a rejection, and an edge case (empty string, long tag,
   duplicate tag).
3. Run `pytest -q`. Then break the implementation on purpose (remove the scheme
   check) and run again. Record the failure output.
4. Restore the implementation and prove the suite passes.
5. Write `swe/tests/README.md`: what is covered, what is deliberately not covered,
   and which test you would add first if the service grew a database.
6. Add a test for the exact bug you would most likely introduce: trailing slash,
   upper-case scheme, or a fragment.

Do not assert on log text, internal call counts, or the exact wording of an error
unless the wording is part of the contract.

## Stretch

Add a fixture that creates a temporary SQLite database and a test that inserts and
reads a bookmark. Measure the runtime difference between the unit and integration
sets and explain why the integration test is worth its cost.

## Traps

> [!WARNING]
> A test that mocks the function under test is a test of the mock. Mock at the
> boundary, not in the middle of the logic.

> [!WARNING]
> `assert result` passes for many wrong values. Assert the specific behaviour:
> the exact value, the exception type, or the status code.

> [!WARNING]
> A flaky test trains people to ignore failures. Remove time, network, and ordering
> dependence, or mark the test as integration and isolate it.
