---
day: 1
title: Shared responsibility
minutes: 75
type: build
objective: Map a small cloud service to the controls you own, the provider owns, and who can prove it.
done_when:
  - "`cloud/responsibility.yaml` lists 12 controls across IaaS, PaaS, and SaaS with owner, layer, and evidence"
  - "`python3 matrix.py` exits 1 when a row claims the provider patches the guest OS on IaaS (the denial case)"
  - "every customer row names a setting or a test that proves it today, not a policy that should exist"
sources:
  - title: Microsoft Learn — Shared responsibility in the cloud
    url: https://learn.microsoft.com/en-us/azure/security/fundamentals/shared-responsibility
    kind: primary
  - title: AWS Well-Architected — Security pillar
    url: https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html
    kind: primary
  - title: CIS AWS Foundations Benchmark
    url: https://www.cisecurity.org/benchmark/amazon_web_services
    kind: practice
---

## Why this matters

Most cloud incidents are not exotic exploits. They are a control that two teams
each assumed the other owned: an open storage bucket, a key that was never
rotated, a database reachable from the internet because the network team thought
the platform team had closed it. The shared responsibility model is how you stop
that conversation from ending in "the provider does that".

## The idea

The line is not one line. It moves with the service model, and it is really a
matrix: facilities, hardware, hypervisor, operating system, runtime, application,
data, and identity each have an owner for IaaS, PaaS, and SaaS.

```text
layer              IaaS        PaaS          SaaS
facilities         provider    provider      provider
hypervisor         provider    provider      provider
guest OS           customer    provider      provider
runtime            customer    provider      provider
application        customer    customer      provider
data + identity    customer    customer      customer
```

Three things are constant. The customer decides who may read the data, how long
it is kept, and what the workload may call. The provider owns the physical layer
and the managed control plane. Everything between is set by the service, not by
the marketing label.

That is why the artifact is a matrix with evidence: "provider owns patching" is
checkable for a managed database and false for a virtual machine.

## Build

1. Create `cloud/responsibility.yaml`. Each row has `control`, `model`
   (`iaas`/`paas`/`saas`), `layer`, `owner` (`customer`/`provider`), and
   `evidence`.
2. Cover twelve controls: physical access, hypervisor and guest OS patching,
   runtime patching, network ACLs, security groups, encryption at rest, key
   custody, bucket policy, account authentication, input validation, backups.
3. Write `matrix.py` with two rules that fail the build: a row marked
   `owner: provider` on `layer: guest_os` with `model: iaas`, and any customer row
   whose `evidence` is empty.
4. Fill `evidence` with the setting or command that proves the control today, such
   as `aws s3api get-public-access-block --bucket X`, not "S3 is private".
5. Run `python3 matrix.py`. It should print the row count and exit 0. Then edit
   the guest OS row to `provider` and run it again; it must exit 1 and name the
   row.
6. Revert the edit. Add one control that splits between the parties, such as
   patch management on managed Kubernetes, and write down which half is yours.

## Stretch

Repeat the matrix for a serverless function and a managed Kubernetes cluster.
Mark the control plane, the node pool, and the workload as separate rows. Explain
in one sentence why "we use managed Kubernetes" does not move the guest OS row for
the nodes you still run.

## Traps

> [!WARNING]
> "The provider secures the cloud" covers the physical layer and the control
> plane. A public bucket policy or an over-broad role is in the cloud: your side.

> [!WARNING]
> Copying an IaaS row into a PaaS service is how patch ownership gets lost. A
> managed database engine is patched for you; the schema, the data, and the
> network path to it are not.
