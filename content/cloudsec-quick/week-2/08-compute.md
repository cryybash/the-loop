---
day: 8
title: Compute blast radius
minutes: 75
type: build
objective: Harden a workload's identity, filesystem, and network, then prove a denied connection.
done_when:
  - "the hardened pod runs as non-root with a read-only root filesystem, and `kubectl exec ... touch /x` fails"
  - "an unlabelled probe pod cannot reach the service, while a pod labelled `role=frontend` gets the page"
  - "`kubectl auth can-i get secrets --as=system:serviceaccount:app:web -n app` prints `no`"
sources:
  - title: Kubernetes — Pod Security Standards
    url: https://kubernetes.io/docs/concepts/security/pod-security-standards/
    kind: primary
  - title: Kubernetes — Network policies
    url: https://kubernetes.io/docs/concepts/services-networking/network-policies/
    kind: primary
  - title: kind — Quick start
    url: https://kind.sigs.k8s.io/docs/user/quick-start/
    kind: practice
---

## Why this matters

A compromised container is not a compromised host, until it is. The blast radius
is the identity it holds, what it can write, and what it can reach. Workloads fail
this in boring ways: a mounted default token, a root image, a flat network.

## The idea

Blast radius has three dials. Identity: the service account token and the RBAC
bound to it. Filesystem: root or not, writable root or not, capabilities held.
Network: which pods may open a connection to this one.

```text
token mounted?      -> can it read secrets or call the API?
runAsNonRoot        -> does a process bug start with uid 0?
readOnlyRootFilesystem -> can it drop a binary and execute it?
NetworkPolicy       -> can a compromised neighbour reach the database?
```

A default-deny ingress policy changes the default from "everything in the
namespace" to "nothing, then an explicit list": the same allow-list idea as IAM,
applied to packets. Kubernetes only enforces it if the network plugin implements
the API; kind has since v0.24, older clusters silently ignore the object.

## Build

```bash
kind create cluster --name cloudsec
kubectl create namespace app
kubectl -n app create serviceaccount web
```

1. Write `k8s/web.yaml`: a Deployment using
   `nginxinc/nginx-unprivileged:1.27-alpine` on port 8080 with
   `runAsNonRoot: true`, `seccompProfile: RuntimeDefault`,
   `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`, and
   `capabilities.drop: ["ALL"]`; `automountServiceAccountToken: false` and
   `serviceAccountName: web`.
2. A read-only root filesystem breaks nginx without scratch space; mount
   `emptyDir` at `/var/cache/nginx` and `/tmp`, and add a Service targeting 8080.
3. Write `k8s/netpol.yaml` (default-deny ingress, allow from `role=frontend` to
   8080) and `k8s/rbac.yaml` (get on configmaps only, no secrets).
4. Apply everything and wait for the rollout.
5. Prove the filesystem: `kubectl -n app exec deploy/web -- touch /x` must fail
   read-only. Prove the identity:
   `kubectl auth can-i get secrets --as=system:serviceaccount:app:web -n app` must print `no`.
6. Prove the network twice. An unlabelled probe must time out:
   `kubectl -n app run probe --rm -i --restart=Never --image=busybox:1.36 -- wget -q -T 3 -O - http://web`.
   A probe with `--labels=role=frontend` must print the nginx page.
7. If the unlabelled probe succeeds, check `kind version`; the policy is probably
   not enforced. Delete the cluster with `kind delete cluster --name cloudsec`.

## Stretch

Label the namespace `pod-security.kubernetes.io/enforce: restricted`; a pod with
`privileged: true` must be rejected at admission. Explain why that is not the same
as the runtime securityContext.

## Traps

> [!WARNING]
> A NetworkPolicy with an empty `podSelector` selects every pod in the namespace,
> but it only denies traffic if the network plugin implements the API.

> [!WARNING]
> `runAsNonRoot: true` does not make an image non-root. It makes the kubelet refuse
> to start a container whose image user is uid 0: a crash loop, not a fix.
