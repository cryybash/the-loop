---
day: 10
title: Capstone
minutes: 120
type: project
objective: Review a small cloud account end to end, fix one finding in code, and leave a guardrail that fails the old configuration.
done_when:
  - "`review/report.md` and `review/findings.json` cover at least six checks with command evidence, severity, owner, and status"
  - "after the fix, re-running the same checks shows zero high findings, and the re-scan output is attached to the report"
  - "one accepted finding has a justification, a compensating control, and a review date, and `check_findings.py` fails a `fixed` row with no `verified_at`"
sources:
  - title: AWS Well-Architected — Security pillar
    url: https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html
    kind: primary
  - title: CIS AWS Foundations Benchmark
    url: https://www.cisecurity.org/benchmark/amazon_web_services
    kind: practice
  - title: Open Policy Agent — Policy language
    url: https://www.openpolicyagent.org/docs/latest/policy-language/
    kind: primary
---

## Why this matters

A review is a loop, not a scan. You inventory what exists, test the controls that
matter, write down evidence, change one thing in code, and prove the change with
the test that failed. The deliverable is a report someone else can re-run.

## The idea

```text
inventory -> check -> evidence -> triage -> fix in code -> guardrail -> re-scan
```

Each arrow is a place the loop breaks. An inventory with no owner is a spreadsheet;
a check with no command is an opinion; a console fix is drift waiting to happen; a
guardrail with no failing test is a comment; a re-scan with a different check
proves nothing about the original finding.

The scope is the LocalStack account from sessions 2, 3, 4, and 7, plus the kind
cluster from session 8. No production account and no data you did not create.

## Build

Timebox the work. Stop at 120 minutes and report what is unfinished.

| minutes | step |
| --- | --- |
| 10 | freeze scope: account, region, services, data classification |
| 25 | inventory buckets, security groups, IAM policies, and workloads |
| 20 | run the checks and record raw output |
| 20 | triage and choose one high finding to fix |
| 25 | fix in the template and deploy |
| 15 | add or extend the guardrail with allow and deny tests |
| 5 | re-scan, then write the summary |

1. Write `review/scope.md`: what is in scope, what is out, and what data each
   resource holds. Use synthetic data only.
2. Inventory from the APIs: `aws s3api list-buckets`, `aws ec2 describe-security-groups`,
   `aws iam list-policies --scope Local`, `kubectl -n app get all`.
3. Run the session 2, 3, 4, 8, and 9 checks, save output under `review/evidence/`,
   merge into `findings.json`, and run `check_findings.py`.
4. Choose one high finding that can be fixed in code. Fix the template, deploy,
   and re-run the exact check that produced the finding.
5. Extend `policy/bucket.rego` (or add a second policy) so the guardrail rejects
   the old shape. `opa test policy/` must cover both the deny and the allow.
6. Re-run every check and save `review/rescan.txt`. High findings must be zero;
   anything still open needs a line explaining why.
7. Write the executive summary: the three risks that mattered, the one you fixed,
   the one you accepted, and the guardrail that prevents the regression.
8. Ask someone else to reproduce one finding from its command alone; fix any row that fails.

An accepted finding is a decision, not a deletion. Record the data it exposes, why
that is acceptable, the control that limits it, and when it is reviewed again.

## Stretch

Add a second account or namespace and review the trust between them: which role can
assume into which, and what proves the boundary. Then add a session 5 query that
would fire if the guardrail were bypassed.

## Traps

> [!WARNING]
> A report with no re-scan is a plan. A finding is fixed when the same check, run
> against the same resource, returns clean, and the output is attached.

> [!WARNING]
> Fixing the live resource and not the template guarantees the finding returns on
> the next deploy. The template is the source; the account is a copy.
