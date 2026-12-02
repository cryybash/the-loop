---
day: 9
title: Fixing the sink and proving it
minutes: 75
type: build
objective: Patch one reviewed finding, add a regression test that fails on the old code, and show both runs.
done_when:
  - "the new test fails against the unpatched code and passes after the patch, with both outputs saved in `lab/09-evidence.txt`"
  - "the test asserts the attack's data is absent, not merely that the route returns 200"
  - "a legitimate input that the fix could have broken, such as a note titled `O'Brien <admin>`, still works and the suite passes"
sources:
  - title: OWASP ASVS — verification requirements
    url: https://owasp.org/www-project-application-security-verification-standard/
    kind: primary
  - title: pytest documentation — get started
    url: https://docs.pytest.org/en/stable/
    kind: primary
  - title: OWASP Juice Shop — local target for extra findings
    url: https://owasp.org/www-project-juice-shop/
    kind: practice
---

## Why this matters

A fix without a test lasts until the next refactor. The test turns "I patched it"
into "it cannot quietly come back", and it forces you to say what "fixed" means in
terms of data — the reasoning that separates remediation from a payload filter.

## The idea

Fix the boundary, not the string. Injection: bind the value in the query. XSS:
encode at the output context. Access control: scope the object query by session
user. Commands: argv list, no shell.

Then write the test at the layer that owns the control. A unit test on the query
helper is fast and precise; an integration test through the route proves the
wiring. Ideally you have both, and at least one of them fails before the patch.

```python
def test_search_treats_boolean_payload_as_text():
    conn = make_db([("alice", "groceries")])
    assert search_notes(conn, "' OR 1=1 --") == []

def test_search_keeps_apostrophe_in_a_real_title():
    conn = make_db([("alice", "O'Brien's list")])
    rows = search_notes(conn, "O'Brien")
    assert [r["title"] for r in rows] == ["O'Brien's list"]
```

The first test encodes the attack; the second encodes behaviour the fix must not
destroy. A patch that fails the second has over-corrected by stripping characters.

Write the test first; a test that passes before the patch proves nothing.

## Build

1. Pick the highest-ranked finding from session 8 and copy the target to
   `lab/09-app/`. Prefer a sink with a clear boundary, such as the SQL search.
2. If the logic is buried in a handler, extract a pure helper that takes a
   connection and the untrusted value. Keep the HTTP layer thin.
3. Write `tests/test_regression.py` with the attack test. Add a `make_db` fixture
   using `sqlite3.connect(":memory:")` and the real schema.
4. Run `pytest -q tests/test_regression.py`. It must fail. Save the output to
   `lab/09-evidence.txt` under a `before` heading.
5. Patch the sink. Run the test again; save the output under `after`.
6. Add the legitimate-input test. Run the whole suite. Then re-run the original
   manual reproduction from session 8 and record that it no longer works.
7. Grep for the same pattern across the repo: `execute(f`, `% (`, `shell=True`,
   `.format(` on request data. List every remaining call site in
   `lab/09-note.md`, including ones you are not fixing today.
8. Write the note: root cause, the boundary you moved, the test, residual risk,
   and what a reviewer should check next.

## Stretch

Add a table-driven test with five payloads from the same class, including mixed case
and a comment terminator. Then add a second layer — a `SELECT`-only database user
or a lint rule — and argue why it is depth, not a substitute for binding.

## Traps

> [!WARNING]
> A test that asserts `200 OK` passes on the vulnerable code too. Assert the data
> that must not appear, or the row count that must be zero; the status code is not
> the security property.

> [!WARNING]
> Patching the one reported URL leaves the shared helper vulnerable everywhere
> else. Fix the function, then enumerate its call sites and add a test at the
> helper so future routes inherit the fix.
