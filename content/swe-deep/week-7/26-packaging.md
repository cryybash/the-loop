---
day: 26
title: Artifacts and releases
minutes: 75
type: build
objective: Build an artifact someone can install and identify by version.
done_when:
- the artifact installs or runs outside the source tree
- the version and digest are recorded
- the release notes list the change and the rollback
sources:
- title: Python Packaging User Guide
  url: https://packaging.python.org/en/latest/
  kind: primary
- title: Podman documentation
  url: https://docs.podman.io/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
---

## Why this matters

The thing you deploy is a file, not a directory. If the service only runs from a
checkout with an editable install and a developer's environment, then "works on my
machine" is the deployment strategy. Building a versioned artifact — a wheel or an
image — and running it somewhere clean is how you find the missing package data,
the undeclared dependency, and the file that was only in your working tree.

## The idea

An artifact is immutable, versioned, and identifiable. Immutable: the bytes you
tested are the bytes you deploy. Versioned: a human-readable version from a single
source of truth, not from `git describe` at runtime. Identifiable: a digest you can
compare between the build and the host.

```bash
python -m build                      # dist/svc-0.4.1-py3-none-any.whl
sha256sum dist/*.whl                 # record this next to the version
python -m venv /tmp/clean && /tmp/clean/bin/pip install dist/*.whl
/tmp/clean/bin/svc --version         # 0.4.1, from package metadata
```

The version belongs in the package metadata, written once at release time. If the
code reads `git describe` at startup, the same artifact reports different versions
depending on whether `.git` is present — which it is not in a wheel or a slim
image.

For images, the tag is for humans and the digest is for machines. Deploy by digest
when you care about reproducibility; keep the version tag for the runbook.

## Build

1. Set the version in `pyproject.toml` (or derive it from one tag) and expose it via
   `importlib.metadata.version("svc")`. Print it from `--version`.
2. Build the wheel with `python -m build`. Inspect the contents — `unzip -l` — and
   confirm every runtime file is inside, including templates, migrations, and data.
3. Create a clean virtualenv outside the repo, install the wheel with no `-e`, and
   run the service. Any import error here is a dependency you did not declare.
4. Record the version and the `sha256` digest in `docs/releases.md`.
5. Build the container image with the same version tag, and record its digest.
6. Run the image with no source tree mounted and no developer env; the service must
   start and answer a request.
7. Write release notes for this version: what changed, how to verify, and the
   rollback to the previous tag or digest.
8. Rebuild from the same commit and compare digests. If they differ, name the
   non-deterministic input (timestamps, unpinned base image) and decide whether to
   fix it.

## Stretch

Make the wheel build reproducible by fixing the timestamps in the archive
(`SOURCE_DATE_EPOCH`) and rebuild twice to compare digests. Then decide whether the
determinism is worth the build complexity for a service you deploy weekly.

## Traps

> [!WARNING]
> Installing with `pip install -e .` in the deploy path hides missing package data
> and undeclared dependencies, because the source tree is on `sys.path`. Test the
> artifact, not the checkout.

> [!WARNING]
> `latest` as the only tag gives you no way back and no way to tell two deploys
> apart. Tag with a version and record the digest.

> [!WARNING]
> A version string assembled at runtime from git or the filesystem reports different
> values in different environments. Bake it into the artifact's metadata.
