---
day: 9
title: Metrics that survive scrutiny
minutes: 75
type: build
objective: Compute MTTD, MTTA, MTTR, and a false-discovery rate from an alert log, with every definition written down.
done_when:
  - "`metrics/soc.py` reads `metrics/alerts.csv` and prints median and p90 for detection, acknowledgement, and response, plus false-discovery rate and precision"
  - the script refuses a row whose detection time precedes the first observed event, and prints the offending id
  - "`metrics/report.md` defines each interval by its start and stop event, and names one figure that improves when you change a denominator while nothing real improves"
sources:
  - title: NIST SP 800-61 Rev. 3 — incident response recommendations
    url: https://csrc.nist.gov/pubs/sp/800/61/r3/final
    kind: primary
  - title: SANS — posters and cheat sheets
    url: https://www.sans.org/posters/
    kind: practice
  - title: The DFIR Report — real intrusion timelines
    url: https://thedfirreport.com/
    kind: practice
---

## Why this matters

Every SOC reports a mean time to detect, and almost every one computes it
differently. When a metric is ambiguous it becomes a negotiation, and the
negotiation is won by whoever owns the spreadsheet. Writing the definition down —
start event, stop event, denominator, exclusions — is how the number means
something.

## The idea

A metric is an interval with two named events. If either event is fuzzy, the
metric is fuzzy, and the fuzz is where the flattery lives.

- **MTTD**: first observable evidence in telemetry → the alert existing. Not from
  when the analyst noticed.
- **MTTA**: alert created → acknowledged by a human.
- **MTTR**: ambiguous by nature. Say whether you mean detection → containment or
  detection → closure, and never mix the two in one average.

Rates have the same problem. A false positive is a rule that fired when the
behaviour did not happen; a benign true positive is real behaviour that was
expected. FP/(FP+TP) is the false discovery rate, not the classic false-positive
rate, which divides by every benign event and is usually tiny. Label which one
you mean, and print numerator and denominator with it.

```python
import statistics

def rate(fp, tp):
    return fp / (fp + tp) if fp + tp else None   # false discovery rate

def median(xs):
    return statistics.median(xs) if xs else None
```

## Build

1. Create `metrics/alerts.csv` with twelve synthetic rows: id, first_event,
   detected, acknowledged, contained, closed, verdict. Use ISO 8601 with `Z`.
2. Decide, before coding, which column is the start for each metric, and write the
   three definitions at the top of `metrics/report.md`.
3. Write `soc.py`: read the CSV, parse to UTC, compute per-alert intervals, then
   print median and p90 for each. The standard library is enough.
4. Compute the rates both ways — benign true positives counted as noise, then
   excluded — and put both lines in the report with the counts behind them.
5. Add the guard: if `detected < first_event`, refuse the row, print its id, and
   exit non-zero. A clock error is not a fast detection.
6. Handle the empty case: a filter that leaves no alerts must print `None`, not
   crash and not print `0.0`.
7. Close the report with which number you would present to management, which to
   the detection team, and why they differ.

## Stretch

Add a containment column that is empty for two rows — incidents still open.
Compute MTTR twice, excluding them and censoring them at the capture end time.
Explain which number is defensible and which quietly rewards slow incidents.

## Traps

> [!WARNING]
> A mean over a dozen alerts is one bad night away from fiction. Report median and
> p90; the tail hurts users, and the mean hides the tail and the sample size.

> [!WARNING]
> Changing a denominator is the easiest way to improve a security metric without
> changing anything real. Every rate in the report needs its numerator and
> denominator printed next to it, or it will be redefined by someone else.
