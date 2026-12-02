---
day: 22
title: Segmentation and policy
minutes: 90
type: build
objective: Design two network segments and prove the policy between them.
build: >-
  Build two subnets with a router between them, allow one service and deny the rest with nftables,
  and test from both sides.
done_when:
  - the routing table and ruleset are recorded
  - allowed traffic succeeds and denied traffic is counted or logged
  - the report names what the segmentation does not protect against
sources:
  - title: nftables wiki
    url: https://wiki.nftables.org/
    kind: primary
  - title: Ubuntu Server documentation
    url: https://documentation.ubuntu.com/server/
    kind: primary
  - title: Kernel documentation — networking
    url: https://www.kernel.org/doc/html/latest/networking/
    kind: primary
---

## Why this matters

Segmentation is the control that lets you say "the database network cannot reach the
internet" and have it be true even when a host is compromised. It is also the control
most often mistaken for a complete security boundary. Building two segments and a
default-deny policy shows both what it buys you and where the boundary stops — at the
router, not at the host.

## The idea

A segment is a broadcast domain with its own prefix, separated from others by a router.
The router becomes the chokepoint where policy lives. The policy is stateful: allow the
new connection you want, allow replies to established flows, and drop everything else.
That ordering matters — a `drop` policy with no `established` rule kills return traffic,
which looks like a one-way network rather than a firewall.

```bash
nft add table inet seg
nft 'add chain inet seg forward { type filter hook forward priority 0; policy drop; }'
nft add rule inet seg forward ct state established,related accept
nft add rule inet seg forward ip saddr 10.50.1.0/24 ip daddr 10.50.2.10 \
  tcp dport 8080 accept
nft add rule inet seg forward ip saddr 10.50.1.0/24 counter log prefix "seg-drop "
```

What segmentation does not do: it does not stop a compromised host from attacking its
neighbours inside the same segment, it does not authenticate users, it does not encrypt
traffic that stays inside a segment, and it does not help if an allowed service is
itself vulnerable. It reduces blast radius and creates a place to log. That is a lot, but
it is not "zero trust" and should not be described as such.

## Build

Work in `~/lab/net/day22`. Namespaces `a`, `r`, `b`; subnets `10.50.1.0/24` and
`10.50.2.0/24`.

1. Build the topology with veth pairs, addresses, and a default route on each host
   pointing at the router. Enable IPv4 forwarding on `r` and confirm `a` can ping `b`.
   Save all three routing tables in `routes.txt`.
2. Start a service on `b`: `python3 -m http.server 8080` in a directory with a known
   file. Confirm `a` can fetch it and that other ports on `b` are closed or filtered.
3. Record the baseline: `a` can ping `b`, fetch 8080, and reach a port you know is not
   allowed. This is the "before" evidence.
4. Apply the ruleset above. Flush conntrack so old flows do not mask the change:
   `conntrack -F`.
5. Test from `a`: ping `b` should now fail, the 8080 fetch should succeed, and an SSH or
   other port should fail. Run each test twice and record the exact error.
6. Show the counters with `nft -s list ruleset` and the log with `journalctl -k` or
   `dmesg`. Confirm the denied packets are counted, and that the log rate limit does not
   hide the first event.
7. Test from `b` toward `a` as well. State which direction the policy allows and why the
   return traffic works without an explicit rule.
8. Write `segmentation.md`: the two prefixes, the routing table, the ruleset, the test
   matrix with results, and a section on what this design does not protect against.

## Stretch

Add a second allowed service and restrict it to one source host by address, then verify
that a different host in the same segment is denied. Then add a dual-homed host inside
one segment and explain why the router policy no longer contains it — the bypass problem
that makes host firewalls and network policy complementary.

## Traps

> [!WARNING]
> `policy drop` on the `forward` chain without `ct state established,related accept`
> breaks replies, and the symptom is "the request works but the response never arrives".
> Check the conntrack state before you add more allow rules.

> [!WARNING]
> Rules in the `input` chain do not filter transit traffic, and rules in `forward` do not
> protect the router itself. A policy that looks complete in one chain can leave the
> other wide open; list both.

> [!WARNING]
> Existing conntrack entries bypass new drop rules until they expire. After tightening a
> policy, test with a new flow or flush state — otherwise you will report a hole that is
> only an old connection.
