---
day: 9
title: NAT, firewalls, nftables
minutes: 90
type: build
objective: Make a packet cross a boundary and watch both of its addresses change.
build: >
  Build a namespace lab with `masquerade` and `dnat` in nftables, capture both interfaces at
  once, and read `conntrack -L` while a flow is live. Then explain why publishing a service
  needs DNAT and not just accept.
done_when:
  - one capture shows the private address and the other the translated one
  - "`conntrack -L` shows the live flow and the reply direction"
  - you can explain why an accept rule alone does not expose a service behind NAT
sources:
  - title: RFC 1918 — address allocation for private internets
    url: https://datatracker.ietf.org/doc/html/rfc1918
    kind: primary
  - title: Wireshark sample captures
    url: https://wiki.wireshark.org/SampleCaptures
    kind: practice
  - title: tcpdump manual
    url: https://www.tcpdump.org/manpages/tcpdump.1.html
    kind: primary
---

## Why this matters

NAT is the reason two hosts with the same private address can both talk to the same
server, and the reason a service can be listening on a host that nobody outside can
reach. When a published service fails, the useful question is not "is the port open" but
"did the translation happen, and does the reply have a state entry to match". A capture
on one side of the boundary cannot answer either.

## The idea

NAT is stateful rewriting. The router keeps a connection-tracking entry keyed by the
original five-tuple (source, destination, ports, protocol) and stores the translated
tuple plus the reverse mapping. Outbound, `masquerade` rewrites the source to the
outgoing interface's address in `postrouting`, after the routing decision. Inbound,
`dnat` rewrites the destination in `prerouting`, before the routing decision — which is
why it can deliver a packet addressed to the router's public IP to an internal host.

```bash
nft add table ip nat
nft 'add chain ip nat prerouting  { type nat hook prerouting  priority -100 ; }'
nft 'add chain ip nat postrouting { type nat hook postrouting priority 100 ; }'
nft add rule ip nat prerouting  iifname "vr0" tcp dport 8080 dnat to 10.0.1.2:80
nft add rule ip nat postrouting oifname "vr0" ip saddr 10.0.1.0/24 masquerade
conntrack -L
```

The reverse direction is not a rule you wrote. It is the conntrack entry: a reply from
`10.0.1.2:80` to the router's public address gets un-translated back to the original
client before any filter sees it. Delete the rules mid-flow and the established
connection usually keeps working, because the state is already there. That is not a bug;
it is the mechanism, and it is why "I removed the bad rule and it still fails" needs a
new flow to test.

An `accept` rule alone cannot publish a service behind NAT. The inbound packet's
destination is the router's public address, so the router delivers it locally to its own
stack — it never enters the forward path, and the internal host never sees a packet
addressed to it. Even if it were forwarded, the internal host would reply from its
private address and the client would drop the reply as unrelated. DNAT fixes both halves
by rewriting the destination and creating the reverse state.

## Build

Work in `~/lab/net/day09`. Three namespaces: `c` (10.0.1.2), `r` (10.0.1.1 and
203.0.113.1), `s` (203.0.113.2).

1. Build the topology with veth pairs and addresses, enable forwarding in `r`, and give
   `c` a default route via `10.0.1.1` and `s` one via `203.0.113.1`. Confirm `c` can
   ping `s` only after the masquerade rule exists.
2. Apply the two chains and the masquerade rule above. Start a capture on both router
   interfaces at once:
   `ip netns exec r tcpdump -ni vr1 -e` and `... -ni vr0 -e`.
3. From `c`, run `curl` or `nc` to `s`. On `vr1` the source is `10.0.1.2`; on `vr0` it is
   `203.0.113.1`. Write both frames down with their addresses and ports.
4. While the flow is open, run `conntrack -L` in `r`. Identify the original tuple, the
   reply tuple, and the state. Then close the client and watch the entry move to
   `TIME_WAIT` or disappear.
5. Move the service: run `python -m http.server 80` in `c`, add the DNAT rule, and from
   `s` fetch `http://203.0.113.1:8080/`. Capture on both sides again and confirm the
   destination rewrite.
6. Remove only the DNAT rule and retry from `s`. Record the failure. Add an `accept`
   rule for tcp/8080 in the forward chain instead, and show that it still fails — the
   packet is being delivered locally, not forwarded.
7. Add the DNAT rule back but drop the masquerade rule, and fetch from `c` to `s`.
   Explain the one-way failure from `conntrack -L` and the captures.

## Stretch

Publish the same service on two external ports and map both to the same internal
`10.0.1.2:80`, then make two clients use the same source port. Read the two conntrack
entries and explain how the router keeps them apart. Then try reaching the public
address from `c` itself and describe why hairpin NAT needs an extra rule.

## Traps

> [!WARNING]
> Where you capture decides what you see. A capture on the client side shows the private
> tuple forever; only the router's outside interface shows the translated one. Say which
> interface each claim came from.

> [!WARNING]
> `masquerade` needs a matching output interface and a route to choose the source
> address. Without `oifname` it can pick the wrong address on a multi-homed router, and
> replies then arrive at an address with no state.

> [!WARNING]
> A DNAT rule with no return route, or with `rp_filter` enabled and strict, produces
> packets that arrive and replies that are dropped. The capture looks like the service
> never answered. Check `ip route get <client>` from the router before you touch the
> ruleset.
