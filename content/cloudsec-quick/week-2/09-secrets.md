---
day: 9
title: Secrets and history
minutes: 75
type: build
objective: Find a committed credential in git history and move the runtime secret out of the image and the pipeline log.
done_when:
  - "`secrets_scan.py` exits 1 and names the commit and file for a key in history, even after a later commit deletes the file"
  - "the same scan exits 0 on a repository with no matches (the negative case)"
  - "the workload reads the value from a mounted Secret file, and the service account still cannot `get secrets`"
sources:
  - title: Kubernetes — Good practices for Kubernetes Secrets
    url: https://kubernetes.io/docs/concepts/security/secrets-good-practices/
    kind: primary
  - title: GitLab — Using external secrets in CI
    url: https://docs.gitlab.com/ee/ci/secrets/
    kind: primary
  - title: GitLab — Secret detection
    url: https://docs.gitlab.com/ee/user/application_security/secret_detection/
    kind: practice
---

## Why this matters

A key in a repository is not a file problem, it is an incident. The key worked, it
was copied into build logs, and deleting the file does not delete any of that. The
useful sequence is: find it everywhere, revoke it, then clean up.

## The idea

Git history is append-only in practice. `git rm` removes the file from the current
tree; the old blob is still reachable, still cloned, and still in every fork. The
scan reads history, and the response starts with revocation.

```text
detect -> revoke -> replace -> rewrite history (if needed) -> prevent
```

Prevention has two layers. In the pipeline, a scanner fails the job and a masked
variable keeps the value out of the log. At runtime, the pod reads a mounted file
instead of an environment variable, and its account cannot read Secrets. A
Kubernetes Secret is base64, not encryption: anyone who can `get secrets`, or read
etcd, can read the value.

## Build

The key below is fake. Never commit a real one, even to a lab repository.

1. Create `secretlab/`, run `git init`, and commit a `config.ini` containing
   `aws_access_key_id = AKIAZZZ7TESTKEY00000`.
2. Delete the file and commit the deletion. The working tree is clean; history is
   not.
3. Write `secrets_scan.py`. Run `git log -p --all --unified=0`, split on
   `^commit ` for the hash, track the current file from `^\+\+\+ b/`, and inspect
   only added lines. Match an AWS key id (`AKIA[0-9A-Z]{16}`), a private-key
   header, and `password|secret|token` assigned a quoted value of eight characters.
4. Print one row per match: commit, file, pattern, line number. Exit 1 if any
   match exists, 0 otherwise. Run it in `secretlab/`; it must find the first commit.
5. Create a second repository with a README and no secret. The scan must exit 0.
   This is what stops the scanner from becoming noise.
6. Create a Secret and mount it at `/etc/app`, replacing any environment variable:
   `kubectl -n app create secret generic app-token --from-literal=token=lab-not-real`.
   `cat /etc/app/token` must work inside the pod.
7. Confirm `kubectl auth can-i get secrets --as=system:serviceaccount:app:web -n app`
   prints `no`: the pod reads its mounted file, not the Secret object.
8. Add a CI job that runs `python3 secrets_scan.py` before deploy, so a match fails
   the pipeline.

If a real key were involved, step 1 would be "revoke it in the provider" before
any rewrite. The lab key is fake, so there is nothing to revoke; write that down.

## Stretch

On a clone, rewrite history with `git filter-repo --replace-text` and prove the
scan is clean. Then list what still has to happen: force-push coordination, fork
cleanup, rotation, and a check of CI logs and caches. A rewrite alone is theatre.

## Traps

> [!WARNING]
> Deleting the file and committing the deletion leaves the key in every earlier
> commit. Until the credential is revoked, the repository is a working copy of it
> for anyone who clones.

> [!WARNING]
> Base64 is encoding. A Kubernetes Secret is readable by anyone with `get` on
> secrets in that namespace and by anyone with access to the backing store, so
> RBAC and encryption at rest are part of the control, not extras.
