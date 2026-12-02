---
day: 12
title: Resolvers and split DNS
minutes: 90
type: build
objective: Make one name resolve differently for two clients and prove which resolver answered.
build: Configure a local resolver with a stub zone or hosts override, point one namespace at it, and compare dig output from both clients. Record the cache behaviour.
done_when:
- dig shows the expected answer for each client and names the server used
- the TTL decreases on a repeated query or the cache is explained
- the failure mode when the resolver is stopped is recorded
sources:
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Arch Wiki
  url: https://wiki.archlinux.org/
  kind: practice
- title: Linux Journey
  url: https://linuxjourney.com/
  kind: practice
---

## Why this matters

"DNS is broken" covers at least three different failures: the name does not
exist, the answer came from the wrong resolver, or the answer was cached after
the record changed. Split DNS makes this concrete: the same name must resolve to
an internal address for one client and something else for another, and you need
to prove which server answered. That is also how you debug a host that resolves a
name in `curl` and not in `dig`.

## The idea

Name resolution is a chain. The C library consults `nsswitch.conf` and, for
`hosts`, usually tries `files` before `dns`. The `dns` module reads
`/etc/resolv.conf` for nameservers, search domains, and `ndots`. A stub resolver
forwards queries; a recursive resolver does the walking. On a systemd host,
`systemd-resolved` listens on `127.0.0.53` and `/etc/resolv.conf` is usually a
symlink into its runtime state.

Different tools read different parts of that chain. `getent hosts` uses NSS, so
it sees `/etc/hosts`. `dig` talks to a nameserver directly and never reads
`/etc/hosts`. That difference is the single most useful fact in DNS debugging.

```bash
getent hosts app.lab
dig +short app.lab @127.0.0.53
dig app.lab A +noall +answer
resolvectl query app.lab
resolvectl status
```

TTLs are authoritative data. A cache decrements the remaining TTL; a second
query in the same second often returns the same answer with a lower TTL, which is
how you tell a cache from an authoritative server.

## Build

1. Run a local resolver. Either `dnsmasq` with a `host-record` for `app.lab`, or
   `systemd-resolved` plus a per-link DNS server, in your lab VM.
2. Point one network namespace at the resolver by configuring its own
   `/etc/resolv.conf` inside the namespace, or by running the comparison from two
   VMs. Keep the other client on the default resolver.
3. Query the name from both clients with `dig` and record which server answered
   (the `SERVER:` line), the answer, and the TTL.
4. Add an `/etc/hosts` entry for the same name on one client and show `getent`
   and `dig` disagreeing. Explain which one the application will follow.
5. Query twice in quick succession and record whether the TTL decreases. If the
   resolver returns TTL 0, explain why there is nothing to cache.
6. Stop the resolver and record the exact failure on the dependent client,
   including the timeout or `SERVFAIL`.
7. Write `ops/dns.md` with both clients' output, the cache observation, and the
   failure text.

## Stretch

Add a second name that must resolve differently per client using a per-link
domain in `systemd-resolved` (`resolvectl dns` and `resolvectl domain`), then show
`resolvectl query` routing each name to a different server with `~` scoping.

## Traps

> [!WARNING]
> On a host with `systemd-resolved`, `/etc/resolv.conf` is a managed symlink.
> Editing it appears to work until the resolver rewrites it, and pointing it at
> the stub while the stub is disabled gives you a host that resolves nothing.
> Change resolver configuration through `resolvectl` or the resolved drop-in, not
> by writing the file.

> [!WARNING]
> A working `curl` and a failing `dig` are not a contradiction: `dig` bypasses
> `/etc/hosts` and NSS. Decide which layer you are testing, then use the tool for
> that layer. When they disagree, `getent hosts` tells you what the application
> actually gets.
