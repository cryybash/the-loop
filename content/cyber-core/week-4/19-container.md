---
day: 19
title: Container
minutes: 90
type: build
objective: Run a container with least privilege and prove the isolation that matters.
build: >-
  Run a service rootless with a read-only root filesystem, a non-root user, and a dropped capability
  set. Inspect namespaces, mounts, and the process user.
done_when:
  - "the container runs as non-root with a read-only root"
  - "the namespace and capability evidence is recorded"
  - "one escape or misconfiguration is explained and mitigated"
sources:
  - title: "Kubernetes documentation — security"
    url: https://kubernetes.io/docs/concepts/security/
    kind: primary
  - title: "Podman documentation"
    url: https://docs.podman.io/
    kind: primary
  - title: "NIST — Cybersecurity Framework 2.0"
    url: https://www.nist.gov/cyberframework
    kind: primary
---

## Why this matters

A container is not a small virtual machine, and treating it like one produces two opposite
mistakes: assuming it is a security boundary when it hardly is, and assuming it is not one
when the configuration is doing real work. The difference between those cases is a handful
of flags.

The defaults are not least privilege. Images run as root, capabilities are broad, and the
runtime socket is one mount away from the host. Your job is to remove what the service does
not need and to show the removal with commands.

## The idea

A container is a process with namespaces, cgroups, and a filesystem view. Isolation comes
from subtraction: fewer capabilities, fewer mounts, a user that is not root, a root
filesystem that cannot be written. The kernel is shared, so anything that widens the
process's access to the kernel is the escape surface — `--privileged`, host devices, host
paths, and the container runtime's own socket.

Rootless mode maps the container's root to an unprivileged user on the host through a user
namespace. That means a breakout from a rootless container lands as your unprivileged
account, not as host root. Combine it with `--user` so the process inside is not root
either, and drop capabilities so the remaining authority is small.

```bash
podman run -d --name lab --user 10001:10001 --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=64m --cap-drop=ALL \
  --security-opt no-new-privileges -p 127.0.0.1:8080:8080 lab/app:1
podman inspect lab --format '{{.Config.User}} {{.HostConfig.ReadonlyRootfs}}'
podman exec lab grep -E 'Uid|CapEff' /proc/self/status
podman exec lab ls -l /proc/1/ns
```

`CapEff` is the effective capability set: with `--cap-drop=ALL` it should be zero unless
the service genuinely needs a capability you granted back. `no-new-privileges` stops a
setuid binary in the image from gaining privileges at exec time.

## Build

Use a service you can run locally — a small Python or Go HTTP app with a health endpoint.
Podman rootless is the easiest path on Linux.

1. Build or pull the image. Record the image digest, not just the tag; a tag can move and
   your evidence should not.
2. Inspect the image defaults: `podman inspect --format '{{.Config.User}}' <image>`. If it
   is empty, the process runs as root inside the container. Note it as the baseline.
3. Write the hardened run command: rootless podman, `--user` with a high uid, `--read-only`,
   a `--tmpfs` for the one directory the app writes, `--cap-drop=ALL`, and
   `--security-opt no-new-privileges`. Bind the published port to `127.0.0.1`.
4. Start it and prove the three properties: `podman exec lab id` shows the non-root uid,
   `podman inspect` shows `ReadonlyRootfs: true`, and `CapEff` is zero.
5. Record the namespace evidence: `ls -l /proc/1/ns` inside the container, and compare the
   pid, mount, and network namespace inode numbers with the host's. Different inodes mean
   different namespaces.
6. Inspect the mounts: `podman inspect lab --format '{{json .Mounts}}'` and
   `podman exec lab cat /proc/1/mountinfo`. Every bind mount is a hole in the read-only
   root; justify each one or remove it.
7. Break it on purpose in a copy of the command: mount a host directory read-write, or run
   with `--privileged`, and record what becomes possible that was not before. Do this only
   in the lab VM, and only to produce the before/after evidence.
8. Mitigate: remove the mount or the flag, re-run, and show the capability and mount
   evidence returning to the hardened state. Write the paragraph explaining the
   misconfiguration, why it matters, and the control that prevents it.
9. Add one runtime check to CI or a timer: fail if the container is privileged, if it runs
   as uid 0, or if the root filesystem is writable.

## Stretch

Run the same service under a read-only root with a non-root user but without a user
namespace, then compare `id` inside the container and the owner of the process on the host.
The uid numbers look the same and mean different things. Write the two sentences that
explain why.

## Traps

> [!WARNING]
> Mounting the container runtime socket — `-v /var/run/docker.sock:...` — gives the
> container control of the host's runtime, which is effectively host root. There is no
> flag that makes that mount safe. Remove it and use a scoped API or a sidecar.

> [!WARNING]
> `--privileged` disables most of the isolation you are about to claim: all capabilities,
> device access, and relaxed seccomp and SELinux. It is occasionally needed for hardware
> work and never needed for an application container.

> [!WARNING]
> A read-only root filesystem with a read-write bind mount of `/tmp`, `/etc`, or the app
> directory is not read-only in any meaningful sense. The mount is the hole. Check
> `.Mounts`, not just the flag.
