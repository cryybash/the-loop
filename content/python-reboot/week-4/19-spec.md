---
day: 19
title: Spec and test list
minutes: 75
type: build
objective: Design before typing.
cold_open: 4
done_when:
  - a one-page spec exists for triage and fits on one screen
  - inputs, outputs, exit codes, and failure modes are all explicit
  - 15 test names are written as sentences
  - someone else could implement from the spec without asking you a question
sources:
  - title: pytest docs — How to write and report assertions
    url: https://docs.pytest.org/en/stable/how-to/assert.html
    kind: primary
  - title: Python Morsels — problem-solving exercises
    url: https://www.pythonmorsels.com/
    kind: practice
  - title: The Twelve-Factor App — logs
    url: https://12factor.net/logs
    kind: reference
---

## Why this matters

The capstone is `triage`: parse an auth log, find brute-force patterns, and write a
report. The temptation is to start coding and discover the design halfway through,
which is how the five calculators happened. Today you write the contract. A spec
that fits on one page forces every vague idea into a decision, and a list of named
tests turns the decisions into checkable work.

## The idea

A spec has four parts: inputs, outputs, failure modes, and non-goals. The test list
is the spec made executable. Each test name is a sentence in the past tense or
third person that states a behaviour, not a function.

```text
Inputs   : a text file, one record per line; optional --threshold N (default 5)
Outputs  : text report on stdout; --json emits one object; exit 0 on success
Failures : missing file → exit 1; unreadable → exit 1; malformed line → counted,
           not fatal; empty file → valid empty report, exit 0
Non-goals: no live capture, no network, no database, no GUI
```

Good test names:

- `reports_no_findings_for_an_empty_file`
- `counts_malformed_lines_without_failing`
- `flags_an_ip_above_the_threshold`
- `does_not_flag_an_ip_at_the_threshold`
- `json_output_is_valid_and_has_no_extra_text`

Bad test names: `test_parse`, `test_1`, `test_works`.

## Build

Write `SPEC.md` for the capstone.

1. **Inputs.** Record shape (timestamp, user, ip, status), encoding, maximum line
   length you will accept, and what counts as malformed.
2. **Outputs.** The exact text report layout and the exact JSON keys. Include one
   worked example with realistic numbers.
3. **Threshold.** Define `>` versus `>=` explicitly, and what happens at exactly
   the threshold.
4. **Failure modes.** Missing file, directory instead of file, permission denied,
   empty input, binary garbage, a line with a 10 MB field. For each: exit code and
   message.
5. **Non-goals.** At least three things you are deliberately not building.
6. **Test list.** Fifteen names as sentences. Group them: parsing, aggregation,
   thresholds, output formats, CLI behaviour.
7. Read it back and delete every adjective that is not a number or a condition.
   "Fast" is not a requirement; "under 2 seconds for 1M lines" is.

Do not write implementation code today. If you catch yourself designing a class,
write the sentence it serves in the spec instead.

## Stretch

Hand the spec to someone (or to a fresh chat) and ask them to list the three
questions they would have to ask. Every question is a hole in the spec. Patch it.

## Traps

> [!WARNING]
> A spec that describes the implementation ("uses a Counter") instead of the
> behaviour ("counts failures per IP") locks in a decision before you have tested
> it. Describe what, not how.

> [!WARNING]
> "Handles malformed input" is not a requirement until you say what the output is.
> Counted? Skipped? Abort? Choose one and write it.

> [!WARNING]
> Fifteen test names is not fifteen tests yet. If two names describe the same
> behaviour from different angles, merge them and write a sharper one.
