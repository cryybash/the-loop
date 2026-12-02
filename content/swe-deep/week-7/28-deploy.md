---
day: 28
title: Deployment and rollback
minutes: 90
type: build
objective: Deploy a version and roll back to the previous one with evidence.
done_when:
- the deploy refuses a failing health check
- the rollback restores the previous version
- the runbook records both commands and expected output
sources:
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
- title: Podman documentation
  url: https://docs.podman.io/
  kind: primary
---

## Why this matters

Deployment is the moment your artifact meets real state: a database with data, a
previous version still serving, and users who do not care that you are mid-change.
The difference between a deploy and an incident is whether the new version proves it
is healthy before taking traffic, and whether the old one can come back in one
command. Both are scripts you write before you need them.

## The idea

Three properties: versioned, gated, reversible. Versioned means the deploy names an
immutable artifact — tag plus digest — not "the latest build". Gated means the new
instance must pass the same health check the orchestrator uses, and a failure stops
the rollout rather than replacing the old version. Reversible means the previous
artifact is still available and the command to restore it is written down and
tested.

```bash
podman run -d --name svc-$VERSION --network app \
  -e APP_ENV=prod --env-file /etc/svc/env \
  localhost/svc@sha256:$DIGEST

for i in $(seq 1 30); do
  curl -fsS http://127.0.0.1:8000/healthz && break
  sleep 1
done || { echo "health gate failed"; ./rollback.sh; exit 1; }
```

The gate is a loop with a deadline and a failure path, not a `sleep 5`. And it
checks the new instance before the old one is removed — if the platform supports
two instances, you get zero-downtime and an easy comparison.

Schema compatibility is the part the script cannot fix. If the new version needs a
column the old one does not have, rolling back the app is not enough; you need the
migration to be backward compatible for one release (expand, then contract), which
is why session 6 exists.

## Build

1. Write `deploy.sh` that takes a version tag and digest, starts the new instance,
   waits for the health gate with a deadline, and only then stops the old one.
2. Make it fail loudly and non-zero on a failed gate, and leave the old instance
   running. Test that path by deploying an image that fails its health check.
3. Write `rollback.sh` that starts the previous version and digest and passes the
   same gate. It must not depend on the broken version being stoppable.
4. Deploy a good version and record the health output, the version endpoint, and the
   digest that is actually running.
5. Break the new version deliberately (bad config, missing secret, failing
   migration) and run the deploy. Record the refusal and that traffic stayed on the
   old version.
6. Roll back with the script and confirm the old version serves and reports its
   version and digest.
7. Write both commands, their expected output, and the verification step into the
   runbook. Keep the previous two versions available.
8. Time the whole deploy and the rollback, and record both numbers.

## Stretch

Add a canary step: send 5% of traffic to the new version for two minutes and compare
error rate and p95 latency before promoting. Decide what automatic condition
aborts, and what a human must still look at.

## Traps

> [!WARNING]
> A health gate that checks the process started, not that it serves, promotes a
> container that crashes on its first real request. Gate on the endpoint.

> [!WARNING]
> A rollback that reverts the image but not the schema is half a rollback. State
> the migration compatibility rule, and rehearse rollback after a migration.

> [!WARNING]
> Deploying by editing files on the host makes the running version unknowable and
> the rollback a guess. Replace the artifact; never patch it in place.
