---
day: 2
title: Identity and policy
minutes: 75
type: build
objective: Reduce an over-broad IAM policy to the actions a task needs and prove the reduction with a diff.
done_when:
  - "`policy_audit.py wide.json narrow.json` prints the removed actions and exits 0 only when the new policy has no wildcard allow"
  - "`policy_audit.py narrow.json --check s3:DeleteBucket` prints `DENY`, while `--check s3:GetObject` prints `ALLOW`"
  - "a policy that uses `NotAction` is reported as over-broad instead of being treated as a narrow allow"
sources:
  - title: AWS — IAM security best practices
    url: https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html
    kind: primary
  - title: AWS — Policy evaluation logic
    url: https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html
    kind: primary
  - title: LocalStack — IAM
    url: https://docs.localstack.cloud/user-guide/aws/iam/
    kind: practice
---

## Why this matters

An over-broad role is the quiet version of an open bucket: it does not show up in
a screenshot, it outlives the project, and everyone who assumes it inherits it.
The question is what did we remove, and can the role still delete the data.

## The idea

IAM evaluates explicit `Deny` first, then `Allow`, then default deny. Identity
policies attach to a user or role; resource policies attach to the bucket, queue,
or key. Both are evaluated for the same request, so deleting an inline policy is
not the same as closing access.

```json
{"Version": "2012-10-17", "Statement": [
  {"Effect": "Allow", "Action": ["s3:GetObject"], "Resource": "arn:aws:s3:::reports/*"},
  {"Effect": "Deny", "Action": "s3:DeleteBucket", "Resource": "arn:aws:s3:::reports"}
]}
```

Wildcards are open-ended: `s3:*` includes delete, policy changes, and actions that
did not exist when the policy was written. A diff is the honest unit of review,
because it shows what a change removed.

## Build

```bash
docker run -d --name cloudlab -p 4566:4566 \
  -e SERVICES=s3,iam,ec2,sts,cloudformation localstack/localstack:3
export AWS_ENDPOINT_URL=http://localhost:4566
export AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=us-east-1
aws --endpoint-url "$AWS_ENDPOINT_URL" iam create-user --user-name analyst
```

1. Write `wide.json` (`Allow` on `s3:*` for `Resource: "*"`) and `narrow.json`
   (`s3:GetObject` and `s3:ListBucket` on the reports bucket and objects, plus an
   explicit `Deny` on `s3:DeleteBucket` for `arn:aws:s3:::reports`).
2. Attach both with `aws iam create-policy` and `attach-user-policy`, then export
   each with `get-policy-version` so you diff what the service stored.
3. Write `policy_audit.py`:
   - expand `Action` lists and wildcard patterns into comparable strings;
   - print `removed:` and `added:` between the two documents;
   - `--check ACTION` prints `ALLOW` only if a matching allow exists and no
     matching deny does;
   - exit 1 if an `Allow` still has `Action: "*"`, `Resource: "*"`, or `NotAction`.
4. Run the diff and both checks: `s3:DeleteBucket` must print `DENY`,
   `s3:GetObject` must print `ALLOW`.
5. Change the `Deny` to `Allow`; `s3:DeleteBucket` must flip to `ALLOW`, proving the
   deny was the thing doing the work.

On a real account, run `aws iam simulate-principal-policy` for the same actions
and compare; where they disagree, conditions and session policies are part of the
real engine and your evaluator is not.

## Stretch

Add a condition such as `aws:PrincipalTag/team` matching `reports`. Make `--check`
print `CONDITIONAL` when it cannot be evaluated, and explain why that is not a deny.

## Traps

> [!WARNING]
> `s3:*` on `*` includes `DeleteBucket`, `PutBucketPolicy`, and `PutBucketAcl`,
> so the role can remove its own restrictions and reopen a bucket you closed.

> [!WARNING]
> Removing a policy does not end an issued session, and an `Allow` in one policy
> does not override a `Deny` in another. Test the action, not the document.
