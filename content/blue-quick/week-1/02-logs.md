---
day: 2
title: Log sources and normalisation
minutes: 75
type: build
objective: Convert three synthetic log formats into one UTC-normalised JSONL stream and reject what cannot be parsed.
done_when:
  - "`norm.py` turns the three files in `logs/` into `out/events.jsonl` with RFC 3339 UTC timestamps and one schema"
  - the same synthetic login appears from two sources on the same UTC second with distinct `source` values
  - a malformed line and a timestamp with no offset are written to `out/rejects.jsonl` with a reason, not dropped silently
sources:
  - title: RFC 5424 — The Syslog Protocol
    url: https://www.rfc-editor.org/rfc/rfc5424
    kind: primary
  - title: Zeek documentation — log files
    url: https://docs.zeek.org/en/current/script-reference/log-files.html
    kind: primary
  - title: OWASP — Logging cheat sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
    kind: practice
---

## Why this matters

Every investigation eventually becomes a join across sources that disagree about
field names, time zones, and what a successful login means. Normalising early is
what lets you ask "what happened on this host between 09:00 and 09:20" without
opening four tools. It is also where quiet mistakes enter a case: an hour of skew
or a dropped line becomes a false conclusion later.

## The idea

Normalisation maps many shapes into one record with explicit types. The shape
matters less than the guarantees: one timestamp format in UTC, one name per
concept, and a pointer back to the raw line.

```text
ts        2026-04-02T08:14:09Z     RFC 3339, always UTC
source    auth | zeek | app
host      lab-host-03
user      svc-backup               null when unknown
action    login
outcome   success | failure
src_ip   198.51.100.23             null when absent
raw_ref   auth.log:41
```

Three rules keep this honest. Parse with an explicit time zone or reject the
line; never let the machine's local zone decide. Keep the raw reference so a
reviewer can check your parse. Record rejects with a reason and a count, because
a parser that silently skips ten percent of the input will produce a confident,
incomplete timeline. Epoch seconds, ISO offsets, and syslog timestamps are all
convertible; never pass a naive string to `timestamp()` and hope.

## Build

1. Create `logs/auth.log` (RFC 3164, one `+02:00` offset), `logs/conn.log` (Zeek
   TSV, epoch seconds), and `logs/app.json` (ISO 8601).
2. Write `SCHEMA.md`: field, type, required, which source supplies it, and how a
   missing `user` is represented.
3. Write `norm.py` with the standard library. Convert every timestamp to UTC,
   write one JSON object per line, and derive a deterministic `event_id` from the
   source and raw line so a rerun produces the same ids.
4. Send unparseable lines and timestamps without an offset to `out/rejects.jsonl`
   with `reason` and `raw`. Print a summary count per source and exit non-zero if
   any rejects exist.
5. Include the same synthetic login in `auth.log` and `app.json`, offset by the
   correct number of hours. Confirm both normalise to the same UTC second.
6. Run the script twice into different output files and `diff` them. They must be
   identical.

## Stretch

Add a fourth source in a different time zone and an event at 00:30 local that
lands on the previous UTC day. Then add a `--since` filter that accepts an RFC
3339 instant and keeps only events at or after it. Test the boundary: an event
exactly at `--since` must be included.

## Traps

> [!WARNING]
> `datetime.fromisoformat("2026-04-02T08:14:09")` returns a naive datetime, and
> `.timestamp()` then interprets it in the host's local zone. On a laptop in
> Berlin that silently shifts the event by two hours. Require an offset or attach
> UTC explicitly after checking the source's documented convention.

> [!WARNING]
> Renaming columns is not normalisation. If one source reports epoch
> milliseconds and another epoch seconds, or bytes in one and kilobytes in the
> other, the join succeeds and the answer is wrong. Convert units at the boundary.
