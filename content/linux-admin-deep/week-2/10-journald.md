---
day: 10
title: Structured queries and correlation
minutes: 90
type: build
objective: Correlate two services by a shared field instead of grepping free text.
build: Use journalctl field filters, JSON output, and a shared request ID to follow one request across two units. Write a small query script that prints the timeline.
done_when:
- the query uses a field filter, not a text grep
- the timeline includes both units and a shared correlation value
- the script exits 0 when there are no matches and prints a count
sources:
- title: systemd manual
  url: https://www.freedesktop.org/software/systemd/man/latest/
  kind: primary
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Linux Journey
  url: https://linuxjourney.com/
  kind: practice
---

## Why this matters

Following one request across two services with `grep` works until the request ID
appears in a log line you did not format, or until the message text changes. The
journal is a database of typed fields, not a text file: the unit, the PID, the
priority, and any field your program attaches are all queryable. Filtering on
fields makes the query survive rewording, and it makes "show me every entry for
this request, in order" a one-liner instead of an archaeology project.

## The idea

Every journal entry is a set of key-value fields. Fields beginning with an
underscore are *trusted*: journald fills them in from the kernel and the process
metadata (`_SYSTEMD_UNIT`, `_PID`, `_COMM`, `_BOOT_ID`). Everything else is
supplied by the sender and must match `[A-Z][A-Z0-9_]*` to be stored.

A query is a set of matches. Distinct fields are ANDed; repeating the same field
ORs the values. That is why `journalctl -u api -u worker` shows both units while
`journalctl _SYSTEMD_UNIT=api.service REQUEST_ID=abc123` narrows to one request.

```bash
printf 'MESSAGE=handled\nREQUEST_ID=abc123\nSYSLOG_IDENTIFIER=api\n' | logger --journald
journalctl -F REQUEST_ID | head
journalctl -o json -n 1 | jq -r '.MESSAGE, ._SYSTEMD_UNIT'
journalctl _SYSTEMD_UNIT=api.service REQUEST_ID=abc123 --since '10 min ago'
```

`-F FIELD` lists the values a field has taken, which is how you discover the
identifier you need when the application does not document it.

## Build

1. Write two tiny scripts, `api.sh` and `worker.sh`, that emit a few entries with
   a shared `REQUEST_ID` and a `SYSLOG_IDENTIFIER` of their own. Use
   `logger --journald` so the fields are real, not embedded in the message.
2. Run them as transient units with `systemd-run --unit=lab-api` and
   `systemd-run --unit=lab-worker`, or wrap each in a oneshot unit.
3. Confirm the fields exist with `journalctl -o json` and `journalctl -F
   REQUEST_ID`.
4. Write `ops/timeline.sh` that takes a request ID, queries both units by field,
   sorts by timestamp, and prints one line per entry.
5. Make the script print a count and exit 0 when there are no matches. A missing
   request is not an error.
6. Run it for a request that exists and one that does not, and save both outputs
   in `ops/journal-query.md` with the exact commands.

## Stretch

Add a `--json` mode to the script that emits an array of objects with timestamp,
unit, and message, and pipe it through `jq` to compute the gap between the first
and last entry for a request.

## Traps

> [!WARNING]
> Field names are case-sensitive and must be uppercase. journald silently drops a
> field called `request_id`, so the log line looks fine and the filter returns
> nothing. When a field match is empty, check `journalctl -o json` for what was
> actually stored before you blame the query.

> [!WARNING]
> In `-o json`, `MESSAGE` can be an array of byte values when the payload is not
> valid UTF-8, and `jq -r .MESSAGE` then prints a list of numbers. Handle both
> shapes, or use `-o cat` for reading and JSON only for fields you control.
