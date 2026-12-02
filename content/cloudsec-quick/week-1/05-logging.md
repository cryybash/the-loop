---
day: 5
title: Audit logs
minutes: 75
type: build
objective: Answer who changed what and what was denied, from CloudTrail event history, with a query that exits non-zero on an empty window.
done_when:
  - "`audit_query.py events.json --writes` prints one row per write event with time, name, principal ARN, and source IP, and exits 0"
  - "`--denied` prints only events carrying an `errorCode`, and a window with no matches prints nothing and exits 2"
  - "the script reads the inner `CloudTrailEvent` JSON string and handles a record where that field is absent without crashing"
sources:
  - title: AWS — CloudTrail concepts
    url: https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-concepts.html
    kind: primary
  - title: AWS — CloudTrail event reference
    url: https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-event-reference.html
    kind: primary
  - title: CIS AWS Foundations Benchmark
    url: https://www.cisecurity.org/benchmark/amazon_web_services
    kind: practice
---

## Why this matters

When something changes in an account, the console shows the current state and
nothing about how it got there. The audit log answers "who removed the bucket
policy, from which address, and was it allowed" — a query skill, not a tour.

## The idea

CloudTrail records API calls, not application behaviour. Each event answers who
(`userIdentity`), what (`eventName`, `eventSource`), when (`eventTime`, UTC),
from where (`sourceIPAddress`), and whether it succeeded (no `errorCode`).

Event history is a free, 90-day, per-region view of management events. A trail
writes JSON files to a bucket you own, can include data events such as
`GetObject`, and produces digest files for integrity validation. History answers
last Tuesday; a trail answers last quarter and object reads.

`lookup-events` returns an envelope whose useful part is a JSON string:

```json
{"Events": [{"CloudTrailEvent": "{\"eventTime\": \"...\", \"eventName\": \"DeleteBucketPolicy\",
  \"readOnly\": false, \"userIdentity\": {\"arn\": \"arn:aws:iam::111122223333:user/analyst\"}}"}]}
```

Unwrap with `json.loads(record["CloudTrailEvent"])`. A query that greps the
envelope finds the event name and never the principal.

## Build

This needs an AWS account you own, in a sandbox with no production data.
LocalStack community has no CloudTrail; it is Ultimate-tier, so there is no
honest local substitute for event history.

1. Create a bucket with a searchable name such as `clq-audit-<timestamp>`, put
   one object, delete the object, then delete the bucket.
2. Wait a few minutes (event history can lag), then export:
   `aws cloudtrail lookup-events --max-results 50 --output json > events.json`.
3. Write `audit_query.py` with `--since ISO8601`, `--principal SUBSTRING`, and
   `--denied`. Output one TSV row per event: time, name, principal ARN, source IP.
4. Select writes with `readOnly == false`; denials with a non-null `errorCode`.
   Print nothing and exit 2 when the filtered set is empty, so a broken filter
   cannot look like a clean account.
5. Run `--writes`; you should see the create, put, delete, and delete-bucket
   calls. Then run `--since` with tomorrow's date; it must exit 2.
6. Run `--denied`. An empty result is a correct answer; do not invent events.

The exit code is part of the contract: a job that treats "no rows" and "query
failed" the same will miss the incident.

## Stretch

Add `--resource` to filter on the bucket name inside `requestParameters`, then
run the query against a trail in S3, where each file holds a `Records` array.
Explain why the file query covers a longer window than event history.

## Traps

> [!WARNING]
> Event history is per-region. A query in `us-east-1` will not show the bucket
> deleted in `eu-west-1`, and the empty result looks exactly like "nobody did
> anything".

> [!WARNING]
> `readOnly: false` means the API can change state, not that the call was
> malicious; `GetObject` is read-only and can still be exfiltration. Filter by
> the question, not by the field that sounds alarming.
