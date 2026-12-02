---
day: 3
title: Storage exposure
minutes: 75
type: build
objective: Classify an object bucket as public, conditional, or private from its policy, ACL, and block-public-access settings.
done_when:
  - "`expose_check.py` prints `PUBLIC` and exits 1 for a bucket whose policy allows `Principal: \"*\"` with no condition"
  - "the same script prints `CONDITIONAL` and exits 0 when that principal is limited by `aws:SourceVpce`"
  - "a bucket with no policy, a private ACL, and all four public-access-block flags true prints `PRIVATE` and exits 0"
sources:
  - title: AWS — Block public access to S3 storage
    url: https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html
    kind: primary
  - title: AWS — S3 security best practices
    url: https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html
    kind: primary
  - title: CIS AWS Foundations Benchmark
    url: https://www.cisecurity.org/benchmark/amazon_web_services
    kind: practice
---

## Why this matters

A bucket is public because one of three documents grants an anonymous principal
access, and nobody read all three together: the ACL looks private, the
block-public-access page looks green, and the policy still allows everyone.

## The idea

Three doors lead to the same object: the identity policy of the caller, the
resource policy on the bucket, and the legacy ACL. An anonymous request has no
identity policy, so it only needs one of the other two to say yes.

```text
public read  = (bucket policy allows Principal "*") OR (ACL grants AllUsers)
                 AND no block-public-access flag stops it
```

A policy with `Principal: "*"` is not automatically public. If it carries a
condition such as `aws:SourceVpce` or `aws:PrincipalOrgID`, the grant is limited
to a network path or an organisation. Reporting that as public is how teams stop
trusting the scanner.

## Build

Use the LocalStack account from session 2. It stores bucket policy, ACL, and
block-public-access configuration but does not enforce anonymous access, so this
session reads configuration. Confirm live behaviour only in your own sandbox.

```bash
aws --endpoint-url "$AWS_ENDPOINT_URL" s3api create-bucket --bucket public-lab
aws --endpoint-url "$AWS_ENDPOINT_URL" s3api create-bucket --bucket vpce-lab
aws --endpoint-url "$AWS_ENDPOINT_URL" s3api create-bucket --bucket private-lab
aws --endpoint-url "$AWS_ENDPOINT_URL" s3api put-bucket-policy --bucket public-lab --policy file://public.json
```

1. Write `public.json` with `Principal: "*"`, `Action: "s3:GetObject"`, and the
   bucket's `/*` resource.
2. Write `vpce.json` with the same allow plus a `Condition` on `aws:SourceVpce`,
   apply it with `put-bucket-policy`, and leave `private-lab` with no policy.
3. Turn on all four flags for `private-lab`: `BlockPublicAcls`,
   `IgnorePublicAcls`, `BlockPublicPolicy`, `RestrictPublicBuckets`.
4. Write `expose_check.py`: read policy, ACL, and block config; classify `PUBLIC`
   (unconditioned `*` allow or `AllUsers` ACL), `CONDITIONAL` (`*` with a
   condition), or `PRIVATE`; print whether a block flag stops the grant.
5. Print one line per bucket; exit 1 if any `PUBLIC` exists.
6. Remove the condition from `vpce.json`, re-apply it, and re-run: `vpce-lab` must
   move to `PUBLIC`, and the script must exit 1.

Read the policy as data, not as a string search. `"*"` appears in resources and
actions too, so walking `Statement[].Principal` is the only way to answer.

## Stretch

Add a finding for public write: an allow on `s3:PutObject` or `s3:*` to `*`. Then
check for buckets without default encryption and decide where it belongs.

## Traps

> [!WARNING]
> A private ACL does not make a bucket private. The bucket policy is a separate
> door, and it is the one most often left open by a copy-pasted website policy.

> [!WARNING]
> Turning on block public access does not delete the public policy. It stops the
> policy taking effect; the document is still there and becomes live again the
> moment someone turns the flag off.
