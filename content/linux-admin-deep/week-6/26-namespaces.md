---
day: 26
title: Namespaces and isolation
minutes: 90
type: build
objective: Build two isolated namespaces with a veth pair and prove they cannot see each other's processes.
build: Create network and PID namespaces, join them with veth, and run a process in each. Show that process lists and sockets are isolated and that the veth link is the only path.
done_when:
- ip netns and lsns show the two namespaces and the veth pair
- a process in one namespace cannot see the other's PID
- the veth path works and removing it isolates the peers
sources:
- title: Kernel documentation
  url: https://www.kernel.org/doc/html/latest/
  kind: primary
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Arch Wiki
  url: https://wiki.archlinux.org/
  kind: practice
---

## Why this matters

Containers get accused of weak isolation, and the useful answer is mechanical:
here is the namespace, here is what it hides, here is the one path between them.
Building two peers by hand shows that isolation comes from the kernel, not from
Docker, and that the shared kernel is the limit you cannot namespace away. It also
gives you a lab where a "network problem" has exactly two possible causes.

## The idea

A namespace is a kernel object that wraps one kind of global resource. A network
namespace owns interfaces, addresses, routes, and firewall rules. A PID namespace
owns the process ID space: PID 1 inside it is a normal process that happens to
have no parent inside the namespace, and it reaps orphans. A mount namespace owns
the mount table, which is why `--mount-proc` matters when you enter a new PID
namespace.

A veth pair is the only path between two network namespaces unless you route
through a third. Removing it isolates the peers immediately, which is a clean
demonstration that there is no hidden channel.

```bash
ip netns add blue; ip netns add red
ip link add vblue type veth peer name vred
ip link set vblue netns blue; ip link set vred netns red
ip -n blue addr add 10.10.0.1/30 dev vblue
ip -n red addr add 10.10.0.2/30 dev vred
ip -n blue link set vblue up; ip -n red link set vred up
ip netns exec blue ping -c1 10.10.0.2
```

`lsns` lists namespaces with their type, ID, and the number of processes. Compare
the net namespace IDs of two shells and you have the whole story.

## Build

1. Create the `blue` and `red` network namespaces and the veth pair. Assign the
   two ends of a `/30`, bring them up, and prove the link works with `ping`.
2. Start a listener in `blue` (`python3 -m http.server 8000` is enough) and show
   that `red` can reach it and the host cannot.
3. Enter a PID namespace inside `blue` with `ip netns exec blue unshare --pid
   --fork --mount-proc bash`. Start a process and show that `ps` inside sees a
   short list with your shell as PID 1.
4. From the host, find that process with `ps` and confirm the host sees a
   different PID for it.
5. Show `/proc/PID/ns/pid` and `/proc/PID/ns/net` for a process inside versus a
   process outside, and note which IDs match.
6. Delete the veth pair or one namespace and show the peer loses connectivity.
   Record the exact error.
7. Write `ops/namespaces.md` with `ip netns list`, `lsns`, both process lists, and
   the isolation result.

## Stretch

Add a third namespace as a router and give the two peers addresses on different
subnets. Then explain which namespace type you would need to also hide the
filesystem, and which one you cannot hide at all.

## Traps

> [!WARNING]
> `unshare --pid` without `--fork` puts the calling process in a new PID
> namespace but does not move it there; children get the new namespace and the
> shell keeps showing host PIDs. Use `--fork`, and add `--mount-proc` or `/proc`
> still shows the host process list.

> [!WARNING]
> Forgetting `ip netns exec` runs the command in the host namespace, where the
> route or the listener may also work, so the test passes for the wrong reason.
> Put the namespace in the command, and verify with `ip netns identify` or the
> `lsns` output before trusting a result.
