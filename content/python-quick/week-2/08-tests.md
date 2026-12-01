---
day: 8
title: The first test file
minutes: 75
type: build
objective: Turn three manual checks into tests that fail when the behaviour breaks.
cold_open: 2
done_when:
  - "`pytest -q` passes at least eight tests in `tests/test_triage.py`"
  - breaking the level filter makes a specific test fail, and restoring it passes
  - one test covers a rejection case and asserts the exception type
sources:
  - title: pytest documentation — get started
    url: https://docs.pytest.org/en/stable/getting-started.html
    kind: primary
  - title: Python docs — unittest.mock
    url: https://docs.python.org/3/library/unittest.mock.html
    kind: primary
  - title: Python Morsels — testing
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

You already test by running the tool and looking at the output. A test file makes
that check repeatable, specific, and fast. It also changes the design: functions
that are easy to test are usually functions with clear inputs and outputs. The first
test file is less about coverage than about building the habit of proving behaviour.

## The idea

A test calls code, asserts a result, and fails with a useful message. `pytest`
finds files named `test_*.py`, functions named `test_*`, and assertions written with
plain `assert`. `pytest.raises` expects an exception. `@pytest.mark.parametrize`
runs the same test with a table of inputs.

```python
import pytest
from triage import filter_events

def test_keeps_only_requested_level():
    events = [{"level": "error"}, {"level": "info"}]
    assert filter_events(events, "error") == [{"level": "error"}]

@pytest.mark.parametrize("level", ["debug", "info", "warn", "error"])
def test_accepts_known_levels(level):
    assert filter_events([], level) == []

def test_rejects_unknown_level():
    with pytest.raises(ValueError):
        filter_events([], "fatal")
```

Test behaviour, not implementation. Assert the returned value, the raised
exception, or the exit code. Avoid asserting on log text or call counts unless that
is the contract.

## Build

1. Refactor `triage.py` so the filtering and summary logic are pure functions that
   take data, not paths. `main()` handles I/O.
2. Create `tests/test_triage.py`. Cover:
   - filtering keeps only the requested level;
   - an unknown level raises `ValueError`;
   - an empty input returns an empty result;
   - top-N is deterministic on ties;
   - the summary format has one line per level;
   - parsing a malformed line records it instead of dropping it silently.
3. Add one parametrised test for all four levels.
4. Run `pytest -q`. Then remove the level comparison in the filter and run again.
   Record which tests fail and why.
5. Restore the code. Run the full suite and the CLI smoke test.
6. Add `pytest` as a development dependency in a comment or requirements file; do
   not add a runtime dependency for tests.

Do not mock the function you are testing. Mock the file read or the clock if you
need to, and keep the logic real.

## Stretch

Add a test for `main(["--help"])` that captures `SystemExit` and asserts the exit
code. Then add a test that runs the CLI on a fixture file and checks stdout and
stderr separately.

## Traps

> [!WARNING]
> A test that asserts `result is not None` passes for many wrong results. Assert
> the exact value or the specific exception.

> [!WARNING]
> Tests that depend on the working directory fail in CI. Build paths from
> `Path(__file__).parent` or use a fixture with `tmp_path`.

> [!WARNING]
> A flaky test teaches people to ignore red. Remove clock, network, and ordering
> dependence before adding more tests.
