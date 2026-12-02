---
day: 18
title: Cloud
minutes: 90
type: build
objective: Map a small cloud account's identity and exposure before changing anything.
build: >-
  In a free-tier or local emulator, inventory identities, roles, public storage, and logging. Compare
  the result with the shared-responsibility model.
done_when:
  - "the report separates provider controls from customer controls"
  - "one over-privileged identity is identified with evidence"
  - "logging and retention are checked, not assumed"
sources:
  - title: "Microsoft Learn — security"
    url: https://learn.microsoft.com/training/
    kind: practice
  - title: "AWS Skill Builder"
    url: https://skillbuilder.aws/
    kind: practice
  - title: "NIST — Cybersecurity Framework 2.0"
    url: https://www.nist.gov/cyberframework
    kind: primary
---

## Why this matters

In a cloud account, the network is not the perimeter. Identity is. A single role with the
wrong policy can read every bucket, and the only evidence is an API call in a log that may
not be switched on.

The other trap is the shared-responsibility model used as an excuse: the provider secures
the cloud, the customer secures what is in it, and the line moves depending on whether you
picked a virtual machine, a managed database, or a SaaS product. Getting that line wrong is
how "the provider handles patching" becomes an unpatched host.

## The idea

Cloud security work is three inventories and one comparison.

**Identity.** Users, roles, groups, and the policies attached to each. The interesting
number is the delta between granted permissions and used permissions — that delta is the
over-privilege. Wildcards make it worse: `"Action": "*"` with `"Resource": "*"` is
administrator, whatever the role is called.

**Exposure.** Storage and endpoints that the internet can reach. For object storage, check
three things separately: the bucket policy, the object ACLs, and the account-level block
public access. Any one of them can make a bucket public, and only one of them may be
configured.

**Logging.** Whether the control-plane trail exists, whether it is actually logging in the
region you care about, and how long the events are retained. "CloudTrail is enabled" is a
sentence people repeat; `get-trail-status` is the evidence.

```bash
aws --endpoint-url http://localhost:4566 sts get-caller-identity
aws --endpoint-url http://localhost:4566 iam list-users --query 'Users[].UserName' --output text
aws --endpoint-url http://localhost:4566 iam list-attached-user-policies --user-name lab-admin
aws --endpoint-url http://localhost:4566 s3api get-public-access-block --bucket lab-data
aws --endpoint-url http://localhost:4566 cloudtrail get-trail-status --name lab-trail
```

LocalStack gives you the API surface without a bill or a real account. The commands are
the same shape as the real ones; only the endpoint changes.

## Build

Use LocalStack, or a free-tier account you are willing to delete. Do not inventory an
account you do not own.

1. Write the account map before changing anything: what is in it, who can reach it, what
   it is for. If you are on a shared account, stop and use the emulator.
2. Enumerate identities: users, roles, groups, and their attached and inline policies.
   For each, write the effective permissions in plain language — "read all objects in all
   buckets", not the policy JSON.
3. Find one over-privileged identity. Evidence is the policy document plus the permissions
   it grants that the workload does not use. If you have access logs, quote the actions
   actually taken; otherwise state the gap and mark it as an estimate.
4. Enumerate storage: buckets, their policies, their ACLs, and the public-access block
   settings. Record each of the three separately. A bucket with a private ACL and a public
   policy is public.
5. Check the logging layer: is there a trail, is it logging, which regions, and what is
   the retention? For storage, are server access logs enabled and where do they go? Record
   the command and the returned status.
6. Write the shared-responsibility table for the services you are using. One row per
   service: what the provider patches, what you patch, who owns identity, who owns data,
   who owns the network controls. For a managed database the line is very different from a
   virtual machine.
7. Write the findings: one over-privileged identity, one exposure or logging gap, and one
   control the provider owns that you were treating as yours (or the reverse). Each with
   evidence and a fix.
8. Do not change anything yet. This session is inventory. If you do change something,
   record the before state first — the next session is where you act.

## Stretch

Add a second account or region to the inventory and compare the logging posture. Then write
the two-line answer to "is this account auditable?" — the one a CISO will ask, and the one
"we have CloudTrail" does not answer.

## Traps

> [!WARNING]
> "The provider secures the cloud" is only true for the layers you did not choose. On a
> virtual machine you own the OS, the patches, the local firewall, and the credentials. On
> a managed service you own the configuration and the data access. Write the table, service
> by service.

> [!WARNING]
> Logging is off by default more often than people expect, and a trail that exists can be
> stopped, single-region, or retaining events for seven days. Check `get-trail-status` and
> the retention setting; do not accept the console's summary.

> [!WARNING]
> Public access has three independent switches — bucket policy, object ACL, and the
> account-level block. Checking one and declaring the bucket private is how public data
> gets found by someone else first. Check all three and record each result.
