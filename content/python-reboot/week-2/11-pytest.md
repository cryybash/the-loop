---
day: 11
title: pytest properly
minutes: 75
type: build
objective: Write tests that fail for the right reason.
cold_open: 2
done_when:
  - at least 25 tests exist across the package
  - parametrize, fixtures, tmp_path, and pytest.raises(match=...) are all used
  - one test proves behaviour against a monkeypatched clock
  - coverage is at least 85% on models and storage
  - every test name states a behaviour
sources:
  - title: pytest docs — Fixtures
    url: https://docs.pytest.org/en/stable/how-to/fixtures.html
    kind: primary
  - title: pytest docs — Parametrize
    url: https://docs.pytest.org/en/stable/how-to/parametrize.html
    kind: primary
  - title: coverage.py docs
    url: https://coverage.readthedocs.io/
    kind: primary
---

## Why this matters

You have never written your own tests. That is the largest single gap between
"can follow a tutorial" and "can ship a tool". Tests are also the only honest
answer to "does this still work?" after a refactor. The capstone in week 4 is
test-first, so today you build the vocabulary: arrange, act, assert; fixtures;
parameterisation; and failure cases that assert on the message, not just the type.

## The idea

A test is a small program with three parts: set up, do one thing, check one
behaviour. One assertion per test is a guideline, not a law; one *behaviour* per
test is the law.

```python
import pytest
from iocdb.models import Indicator

@pytest.mark.parametrize("kind,value", [
    ("ip", "10.0.0.1"),
    ("domain", "example.org"),
    ("sha256", "a" * 64),
])
def test_valid_indicators_construct(kind, value):
    assert Indicator(kind, value).value == value

def test_rejects_unknown_kind():
    with pytest.raises(ValueError, match="unknown kind"):
        Indicator("email", "a@b.c")
```

Fixtures are named setup with a scope. `tmp_path` gives a fresh directory per
test. `monkeypatch` replaces a name for the duration of one test, then restores
it. `pytest.raises(match=...)` checks the message, which forces you to write
messages worth matching.

Names are the documentation: `test_rejects_unknown_kind`, not `test_indicator_2`.
When it fails, the name should tell you what broke before you open the file.

## Build

Write the suite for `iocdb`.

1. `tests/test_models.py` — validation: valid kinds, unknown kind, empty value,
   too-long note, equality, hashability. Use `parametrize` for the valid cases.
2. `tests/test_storage.py` — use `tmp_path` for every file. Cover: missing file,
   corrupt JSON, round-trip save/load, atomic replace leaves the old file on
   failure, CSV quoting with a comma and a quote.
3. One test that writes a JSON file, calls `load`, and asserts the exact dict.
   One test that makes `json.dump` raise (monkeypatch it) and asserts the original
   file still contains the old data.
4. `tests/test_cli.py` — call `cli.main([...])` with an argv list, assert the exit
   code and captured output via `capsys`. No subprocess needed.
5. Add a `monkeypatch` test for a timestamp: freeze `datetime.now` to a fixed
   value and assert the stored `created` field.
6. Add coverage support once (`uv add --dev pytest-cov`), then run
   `uv run pytest --cov=iocdb --cov-report=term-missing`. Fill the gaps that are
   real branches, not lines you cannot reach.

Aim for 25 tests, not 25 assertions. If a test needs more than ten lines of setup,
extract a fixture.

## Stretch

Add a property-style test without a new dependency: generate 200 random valid
indicators with `random.Random(0)` and assert save/load round-trips every one.
Then add `pytest.mark.slow` for a 10 000-record case and deselect it by default.

## Traps

> [!WARNING]
> A test that passes for the wrong reason is worse than no test. After writing a
> test, break the code on purpose and confirm the test fails.

> [!WARNING]
> Shared mutable fixtures leak state between tests. Default to function scope and
> only widen it for genuinely read-only data.

> [!WARNING]
> `pytest.raises(ValueError)` without `match` passes on any ValueError, including
> one you did not intend. Match the message you designed.
