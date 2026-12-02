---
day: 19
title: Containers and limits
minutes: 90
type: build
objective: Run a service rootless with a volume and a memory limit, then inspect its namespaces.
build: Run a small HTTP service in a rootless container with a persistent volume and a memory limit. Inspect namespaces with lsns and the cgroup with systemd-cgls or podman inspect.
done_when:
- the service survives a container restart with the volume intact
- the memory limit is visible in the container's cgroup
- the namespace list shows the isolation the container provides
sources:
- title: Podman documentation
  url: https://docs.podman.io/
  kind: primary
- title: Kernel documentation
  url: https://www.kernel.org/doc/html/latest/
  kind: primary
- title: Arch Wiki
  url: https://wiki.archlinux.org/
  kind: practice
---

## Why this matters

Containers are not magic and they are not virtual machines: they are a process
with a different view of the filesystem, the network, and the process table,
wrapped in a cgroup that can cap it. Running one rootless with a volume and a
memory limit exercises exactly those three mechanisms. When a container
"randomly dies" at night, the answer is usually in the cgroup or the namespace,
not in the image.

## The idea

A container is a process whose namespaces were set up before `exec`: mount and
PID isolation, a private network stack, and often a user namespace that maps
container root to an unprivileged host UID. On top of that, the runtime puts the
process in a cgroup, which is where `--memory` and CPU limits take effect.

Rootless containers need three host features to be honest: a subuid/subgid range
for the user, cgroup v2 with delegation to the user session, and a network stack
that does not require root (slirp4netns or pasta). Without delegation, the
runtime cannot create the cgroup and a memory limit is either refused or
silently ineffective.

```bash
podman info --format '{{.Host.CgroupVersion}} {{.Host.CgroupControllers}}'
podman run -d --name web --memory=128m -p 8080:8080 \
  -v webdata:/usr/share/nginx/html:Z docker.io/library/nginx
lsns -p "$(podman inspect -f '{{.State.Pid}}' web)"
podman inspect web --format '{{.HostConfig.Memory}}'
```

A named volume lives outside the container's writable layer, so replacing the
container does not touch the data. A bind mount is a path on the host, and it
needs the right label on an SELinux host.

## Build

1. Confirm cgroup v2 and delegation with `podman info` and `systemctl --user
   status`. Record what your VM supports before you build.
2. Run a small HTTP service rootless with a named volume and a 128M memory limit.
   Confirm the limit with `podman inspect`.
3. Write a file into the volume through the service, then `podman rm -f` and
   recreate the container with the same volume. The file must still be there.
4. Inspect the process: `lsns` and `/proc/PID/ns/*` for the namespace list, and
   the cgroup path from `/proc/PID/cgroup`.
5. Compare the namespace IDs with PID 1's. They must differ for net, mnt, pid,
   and uts, and match for the user namespace only if you are not using one.
6. Show the memory limit from inside the container's cgroup and confirm the value
   matches what you asked for.
7. Write `ops/container.md` with the run command, the three inspections, and one
   sentence per namespace on what it isolates.

## Stretch

Generate a systemd user unit with `podman generate systemd --new`, enable it, and
show the container starts after `loginctl enable-linger` without a login. Explain
what changes when the host reboots and linger is off.

## Traps

> [!WARNING]
> A rootless `--memory` limit needs a delegated cgroup. Without it the flag is
> accepted and the limit is not enforced, or the run fails with a cgroup error
> that reads like a permissions problem. Verify the limit from the container's
> cgroup, not from the command line you typed.

> [!WARNING]
> A container that survives `podman restart` does not survive a host reboot.
> Unless a systemd unit or a restart policy plus the podman restart service is
> installed, the service is simply gone after boot, and the volume is the only
> part that came back.
