---
day: 27
title: Containers for delivery
minutes: 90
type: build
objective: Package the service with a non-root user, a health check, and a small image.
done_when:
- the container runs as non-root
- the health check reflects the service, not just the process
- the image does not contain build secrets or caches
sources:
- title: Podman documentation
  url: https://docs.podman.io/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
---

## Why this matters

A container is a delivery format with a security model attached, and most of that
model is decided in ten lines of a Dockerfile. Root by default, secrets baked into
layers, a health check that only proves the process exists — each is a default you
inherit by not choosing. The good news is that the choices are small and visible,
and this session makes them explicit.

## The idea

Three ideas do the work. **Layers**: every `RUN` creates a layer that ships to
every host; build tools, caches, and `.git` in the final image are dead weight and
often a leak. **Identity**: the process should run as a non-root user that owns
exactly what it needs, and the files it writes should be on a volume, not in the
image. **Health**: the check should exercise the thing you promise, which for a
service is an HTTP request to a readiness endpoint, not `pgrep`.

```dockerfile
FROM python:3.12-slim AS build
WORKDIR /src
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir build && python -m build --wheel

FROM python:3.12-slim
RUN useradd --uid 10001 --create-home svc
COPY --from=build /src/dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm /tmp/*.whl
USER svc
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=2s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz')"
CMD ["svc", "serve"]
```

The health check hits the app. If the database is unreachable and `/healthz` says
so, the orchestrator restarts or stops routing — which is the behaviour you want.
`pgrep svc` would stay green through a deadlocked process.

## Build

1. Write a multi-stage Dockerfile: build the wheel in one stage, install it in a
   slim runtime stage. No compilers in the final image.
2. Create a non-root user with a fixed uid, `chown` the writable directory, and
   switch with `USER` before `CMD`.
3. Add a `/healthz` endpoint that checks the database with a short timeout and
   returns `503` when it cannot reach it. Point `HEALTHCHECK` at it.
4. Add a `VOLUME` or documented bind mount for the data directory; confirm the
   container writes there and not into the image layer.
5. Run with a memory limit and a read-only root filesystem where possible, then
   check the service still starts.
6. Inspect the layers: `podman history` and a scan (`trivy image` or `grype`) and
   confirm there are no build tools, no `.git`, no `.env`, and no cached wheels.
7. Break the database connection and confirm the health check goes unhealthy within
   the configured retries. Restore it and confirm recovery.
8. Confirm the process's uid inside the container is not 0, and record the command
   you used to check.

## Stretch

Split the runtime into a distroless or scratch base with only the interpreter and
the installed package. Compare the image size and the debugging experience, and
write down what you would need on a host to diagnose a crash in that image.

## Traps

> [!WARNING]
> `USER nobody` after `COPY`ing files as root leaves the app unable to read its own
> code or write its data. Create the user first, set ownership, then switch.

> [!WARNING]
> A secret passed with `ARG` or `ENV` is readable in the image history and in every
> layer, even if a later layer deletes it. Inject secrets at run time.

> [!WARNING]
> `HEALTHCHECK CMD pgrep svc` passes while the app is deadlocked or returning 500s.
> Check the behaviour you promise, with a timeout.
