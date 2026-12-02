---
day: 17
title: Regex and log parsing
minutes: 75
type: build
objective: Extract structure from messy text without 40 lines of split.
cold_open: 3
done_when:
  - auth.log and nginx access lines parse with named groups
  - email and date validators use fullmatch, not match
  - re.sub redacts a token, and a test proves the secret is gone
  - malformed lines are counted, not silently dropped
sources:
  - title: Python docs — re
    url: https://docs.python.org/3/library/re.html
    kind: primary
  - title: regex101 — interactive tester
    url: https://regex101.com/
    kind: practice
  - title: Python docs — Regular expression HOWTO
    url: https://docs.python.org/3/howto/regex.html
    kind: primary
videos:
  - id: py-17-regex
    title: "Regex: name the shape"
    src: py-17-regex.mp4
    poster: py-17-regex.jpg
    captions: py-17-regex.vtt
    transcript: py-17-regex.md
    duration: 60
    credit: Pilot concept clip — silent text cards; a produced narrated version is planned
    license: private
---

## Why this matters

You skipped CS50P week 7, and every log parser you will write from here needs it.
The alternative to regex is a pile of `split`, `index`, and fragile slicing that
breaks on the first quoted field or IPv6 address. Regex is not a magic language;
it is a compact notation for a pattern, and named groups turn a match into a
readable record.

## The idea

Compile once, name every field, anchor the whole string when validating.

```python
import re

AUTH = re.compile(
    r"^(?P<ts>\S+)\s+user=(?P<user>\w+)\s+ip=(?P<ip>[\d.]+)\s+status=(?P<status>\w+)$"
)
NGINX = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] "(?P<method>\w+) (?P<path>\S+) [^"]+" '
    r"(?P<status>\d{3}) (?P<size>\d+|-)$"
)

m = AUTH.fullmatch(line)
if not m:
    malformed += 1
else:
    record = m.groupdict()
```

`fullmatch` requires the entire string to match; `match` only anchors at the start
and will happily accept trailing garbage. For validation, use `fullmatch` or add
`^...$`.

Named groups (`(?P<name>...)`) are the difference between `m.group(3)` and
`m.group("status")`. Greedy `.*` grabs as much as it can; `.*?` is lazy. Character
classes are cheaper and clearer than alternation for single characters.

`re.sub` can take a function, which is how you redact without guessing the
replacement length.

## Build

Extend `triage.py` into a real parser.

1. Add `parse_auth(line)` and `parse_nginx(line)` using compiled patterns with
   named groups. Return a dict or `None`; count malformed lines in the caller.
2. Add `is_email(text)` and `is_iso_date(text)` using `fullmatch`. Reject
   `"a@b"`, `"a@@b.c"`, and `"2026-13-01"`. Dates must be real calendar dates.
3. Add `redact(text)` that replaces `token=[A-Za-z0-9._-]+`, `password=\S+`, and
   `Bearer \S+` with `token=[REDACTED]` etc. Write a test that starts with a
   secret and asserts the secret string is absent from the output.
4. Add `parse_mixed(path)` that tries both parsers and returns a normalised record
   with `source`, `ip`, `ts`, and `status`.
5. Print a summary: parsed by source, malformed count, top IPs. A malformed line
   must be counted and shown once with its line number, not swallowed.

Build the patterns in `regex101` first, then paste them into compiled form. Keep
the raw pattern in a named constant so tests can reuse it.

## Stretch

Parse an IPv6 address with a regex. Then decide whether regex is the right tool and
write one sentence justifying your answer. (Hint: `ipaddress` exists.)

## Traps

> [!WARNING]
> `re.match` is not anchored at the end. `re.match(r"\d+", "123abc")` succeeds.
> Use `fullmatch` for validation.

> [!WARNING]
> Catastrophic backtracking turns a 30-character input into minutes of CPU. Avoid
> nested quantifiers like `(a+)+`; test hostile input with a timeout.

> [!WARNING]
> `re.sub` on a secret can miss a variant you did not think of. Redaction is a
> last line of defence; do not log the secret in the first place.
