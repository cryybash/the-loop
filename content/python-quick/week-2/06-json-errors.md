---
day: 6
title: JSON and honest errors
minutes: 75
type: build
objective: Parse structured input, reject it by rule, and report the exact field that failed.
cold_open: 2
done_when:
  - "`events.py` loads a JSON array and rejects a missing field, a wrong type, and an unknown level"
  - every rejection names the record index and the field
  - a malformed JSON file exits 2 with a one-line message, not a traceback
sources:
  - title: Python docs — json
    url: https://docs.python.org/3/library/json.html
    kind: primary
  - title: Python Tutorial — errors and exceptions
    url: https://docs.python.org/3/tutorial/errors.html
    kind: primary
  - title: JSON Schema — understanding
    url: https://json-schema.org/understanding-json-schema/
    kind: practice
---

## Why this matters

Logs and APIs rarely hand you clean data. A field is missing, a count arrives as a
string, a level is spelled `warning` instead of `warn`, or the file is truncated
mid-object. A parser that crashes gives the caller a traceback; a parser that
validates gives the caller a record and a field. The second one is a tool.

## The idea

`json.loads` turns text into Python values: objects become dicts, arrays become
lists, numbers become ints or floats. It does not validate your schema. Validation
is a separate step: check required keys, check types, check allowed values, and
raise a specific error with context.

```python
import json

def load_events(text: str) -> list[dict]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid json at line {exc.lineno}: {exc.msg}") from exc
    if not isinstance(data, list):
        raise ValueError("top level must be a list")
    return [validate(item) for item in data]
```

Use exceptions for "cannot continue" and return values for "expected absence".
Catch the narrowest exception you can handle. `raise ... from exc` keeps the cause
without printing a raw traceback to the user. Never catch `Exception` and pass.

## Build

1. Create `fixtures/events.json` with a small array of events. Each event has
   `ts`, `level`, `source`, and `message`.
2. Write `events.py` with `validate_event(item: dict, index: int) -> dict`:
   - required keys: `ts`, `level`, `source`, `message`;
   - types: all strings, `ts` parseable by `datetime.fromisoformat`;
   - levels: `debug`, `info`, `warn`, `error`.
3. On failure raise `ValueError(f"record {index}: {field} ...")`.
4. Add `load_events(path)` that reads the file, parses JSON, and converts
   `JSONDecodeError` into a one-line `ValueError`.
5. Add a CLI entry that prints the number of valid events and exits 2 on any
   validation error, naming the first bad record.
6. Add fixtures for each failure: missing field, wrong type, duplicate level,
   malformed JSON. Run all four and record the exact messages.
7. Add a `--strict` flag that stops at the first error and a default mode that
   collects up to five errors before exiting.

Do not silently drop bad records. A report that says "3 of 100 skipped" must name
them.

## Stretch

Add a `schema_version` field and accept two versions with different required fields.
Explain how you would deprecate the old one without breaking existing files.

## Traps

> [!WARNING]
> `json.loads("null")` returns `None`, not an error. Validate the top-level type
> before iterating.

> [!WARNING]
> Catching `Exception` around the whole parse hides programming errors such as a
> typo in a variable name. Catch `JSONDecodeError` and `ValueError` where you mean
> them.

> [!WARNING]
> A timestamp that parses is not necessarily the format you expect. `fromisoformat`
> accepts several shapes; normalise to UTC and document it.
