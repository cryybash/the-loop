---
day: 6
title: Misconfiguration review
minutes: 75
type: build
objective: Turn raw check output into a findings report with severity, evidence, owner, and a stated acceptance decision.
done_when:
  - "`findings.json` passes `check_findings.py`, with severity, resource, evidence command, owner, and status on every finding"
  - "one intentional public bucket is recorded as `accepted` with a justification and a compensating control, not deleted from the report"
  - "`check_findings.py` exits 1 when an accepted finding has no justification or a fixed finding has no `verified_at`"
sources:
  - title: CIS AWS Foundations Benchmark
    url: https://www.cisecurity.org/benchmark/amazon_web_services
    kind: practice
  - title: AWS Well-Architected — Security pillar
    url: https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html
    kind: primary
  - title: Google Cloud architecture framework — security
    url: https://cloud.google.com/architecture/framework/security
    kind: primary
---

## Why this matters

A scanner produces alerts. A team needs a decision. The gap between the two is
the findings report: one row per issue, with enough evidence that someone else can
reproduce it, an owner who can act, and a status that says what was decided. Most
"we have 400 open findings" backlogs are reports that never made that conversion.

## The idea

A finding is a claim with four parts: what is true (the observed configuration),
why it matters here (impact given the data), who owns it, and what was decided
(open, fixed, accepted). Severity is not a property of the check. It is impact
times exposure, filtered through confidence.

```text
public bucket + customer invoices   -> high
public bucket + published logos     -> low, accepted with a control
private bucket + no encryption      -> medium
```

That ordering is a judgement, and the report should show its work. "Accepted" is
not "ignored": it needs a reason, a compensating control, and a review date.
Deleting an accepted finding from the report is the failure mode this session is
designed to catch.

## Build

Use the JSON emitted by sessions 3 and 4. If you skipped one, recreate the
missing check rather than inventing a finding.

1. Merge the outputs into `review/findings.json` as a list. Each item has `id`,
   `title`, `resource`, `severity`, `exposure`, `evidence` (with `command` and
   `observed`), `owner`, `fix`, `status`.
2. Write `review/report.md` with a summary table: id, severity, resource, status,
   owner. Put the evidence under each row, not in an appendix nobody opens.
3. Write `check_findings.py`. Require every field above, restrict severity to
   `high|medium|low|info`, and restrict status to `open|fixed|accepted`.
4. Add the disposition rules:
   - `accepted` requires `justification`, `compensating_control`, and `review_by`;
   - `fixed` requires `verified_at` and a `recheck` command;
   - `open` requires an owner.
5. Include one real accepted finding: a bucket that is meant to serve public
   static assets. Record the data it holds, why public read is intended, and the
   control that keeps writes and other buckets private.
6. Run the validator. Then remove the justification from the accepted row and run
   it again; it must exit 1 and name the finding.

Keep personal data out of the report. Name roles, buckets, and account aliases,
not people or customer records.

## Stretch

Add a `false_positive` disposition that requires the condition under which the
finding would become real. Then add a `first_seen` and `last_seen` date and
explain what a rising `last_seen` tells you about a fix that is not sticking.

## Traps

> [!WARNING]
> Copying the scanner's severity is how a logo bucket and an invoice bucket get
> the same priority. The check sees configuration; only you know what the data is
> worth.

> [!WARNING]
> Marking a finding fixed because the console now looks right, without re-running
> the check, turns the report into a wish list. The `verified_at` field exists to
> make that lie visible.
