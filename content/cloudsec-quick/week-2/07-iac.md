---
day: 7
title: Infrastructure as code
minutes: 75
type: build
objective: Encode the bucket fix in a template and reject the old template with a policy that runs before deploy.
done_when:
  - "`opa eval ... 'data.cloud.bucket.deny[_]' --fail-defined` exits 1 on `infra/bucket-bad.yaml` and 0 on `infra/bucket.yaml`"
  - "`opa test policy/` passes, including a case for a bucket with no `PublicAccessBlockConfiguration`"
  - "the deployed stack reaches `CREATE_COMPLETE`, and `get-bucket-policy` returns `NoSuchBucketPolicy`"
sources:
  - title: AWS — CloudFormation User Guide
    url: https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/Welcome.html
    kind: primary
  - title: Open Policy Agent — Policy language
    url: https://www.openpolicyagent.org/docs/latest/policy-language/
    kind: primary
  - title: LocalStack — CloudFormation
    url: https://docs.localstack.cloud/user-guide/aws/cloudformation/
    kind: practice
---

## Why this matters

A console fix lasts until the next deploy. Infrastructure as code matters because
the fix becomes a reviewable diff and the pipeline can refuse the old shape
forever. This session closes the loop from session 3: the public bucket becomes a
template that cannot be public without failing a policy.

## The idea

A guardrail is a policy with a deny and a message, evaluated before the change is
applied, not a scanner run afterwards. `validate-template` checks that the
document is well formed; it does not know that a bucket without
`PublicAccessBlockConfiguration` is a finding. That semantic check is yours.

```rego
package cloud.bucket
deny contains msg if {
  some name, res in input.Resources
  res.Type == "AWS::S3::Bucket"
  not pab_all_true(res)
  msg := sprintf("%s: PublicAccessBlockConfiguration must disable public access", [name])
}
```

Two properties make this usable: the message names the resource, and a test against
a good and a bad input means a typo cannot silently disable the rule.

## Build

Install the OPA binary and check `opa version`; the syntax is Rego v1.

1. Write `infra/bucket-bad.yaml`: one `AWS::S3::Bucket` named `reports-lab` with
   `AccessControl: PublicRead` and no public-access block.
2. Write `infra/bucket.yaml` with all four `PublicAccessBlockConfiguration` flags
   true, `BucketEncryption` set to `AES256`, and no `AccessControl`.
3. Write `policy/bucket.rego` with three denials: incomplete public-access block,
   `AccessControl` other than private, and missing `BucketEncryption`.
4. Write `policy/bucket_test.rego` with tests for a good template, a false
   `BlockPublicAcls`, and a bucket with no `Properties` block.
5. Run `opa test policy/ -v`. All tests must pass.
6. Run the gate on both files. OPA reads YAML directly, so no conversion:
   `opa eval -f raw -d policy -i infra/bucket-bad.yaml --fail-defined 'data.cloud.bucket.deny[_]'`
   must exit 1 and print the message; on `bucket.yaml` it must exit 0 and print nothing.
7. Deploy the good template and check the result:
   `aws cloudformation deploy --template-file infra/bucket.yaml --stack-name reports --capabilities CAPABILITY_IAM`.
   Confirm `CREATE_COMPLETE` and that `get-bucket-policy` returns `NoSuchBucketPolicy`.

LocalStack stores the block-public-access flags but does not enforce anonymous
access, so the deployed proof is configuration plus the policy gate. Do not claim
a live 403 from the emulator.

## Stretch

Put the gate in `.gitlab-ci.yml` as a job that runs `opa test` and the eval on
every merge request. Then add a rule for a security group with `0.0.0.0/0` on 22,
so one policy covers storage and network.

## Traps

> [!WARNING]
> `validate-template` passing means the YAML parses and the properties exist. It
> says nothing about whether public access is blocked, so it is not the gate you
> need for this finding.

> [!WARNING]
> A guardrail that runs after `deploy` is a detector, not a preventive control.
> The public bucket existed in the account for the length of the pipeline, and the
> report will show a fix that was never prevented.
