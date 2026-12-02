---
day: 4
title: Routing, gateways, traceroute
minutes: 90
type: build
objective: Build a router yourself and account for every entry in its table.
build: >
  Wire two network namespaces together with veth pairs, enable `ip_forward`, add static routes,
  and ping end to end. Then run `traceroute -I`, `-U`, and `-T` at one target and explain every `***`.
done_when:
  - packets cross two hops through a forwarder you built
  - you can name the sysctl that made forwarding work
  - you can explain why an ICMP traceroute hop prints `***` while a TCP one answers
sources:
  - title: RFC 791 — TTL and the datagram lifecycle
    url: https://www.rfc-editor.org/rfc/rfc791
    kind: primary
  - title: tcpdump and pcap-filter manuals
    url: https://www.tcpdump.org/manpages/pcap-filter.7.html
    kind: primary
  - title: Practical Networking — subnetting and gateways
    url: https://www.practicalnetworking.net/stand-alone/subnetting/
    kind: practice
---

## Why this matters

"The route is there" is a claim about one direction. A forwarder that drops the reply
looks identical to a broken link from the client, and a missing return route produces
the classic one-way ping. Building the router yourself, with two links and a table you
wrote by hand, is the fastest way to stop treating `traceroute` output as an oracle.

## The idea

Routing is a lookup, not a map. For each packet the kernel takes the destination,
finds the longest matching prefix in the relevant table, and uses that route's next hop
and output interface. No match and no default means the packet dies locally with
"Network is unreachable"; a match means the packet is handed to the next hop's link
layer.

Forwarding is a separate switch. A Linux box with two interfaces will accept a packet
addressed to itself and drop one it is asked to pass on, unless
`net.ipv4.ip_forward=1`. That is a deliberate default, and it is why your first ping
across the lab fails even though both routes are present.

```bash
ip netns add a; ip netns add r; ip netns add b
ip link add va type veth peer name vr1; ip link set va netns a; ip link set vr1 netns r
ip link add vr2 type veth peer name vb; ip link set vr2 netns r; ip link set vb netns b
ip -n a addr add 10.0.1.1/24 dev va;  ip -n r addr add 10.0.1.254/24 dev vr1
ip -n r addr add 10.0.2.254/24 dev vr2; ip -n b addr add 10.0.2.1/24 dev vb
ip -n a link set va up; ip -n r link set vr1 up; ip -n r link set vr2 up; ip -n b link set vb up
ip -n a route add default via 10.0.1.254; ip -n b route add default via 10.0.2.254
ip netns exec r sysctl -w net.ipv4.ip_forward=1
```

TTL is the other half. Every forwarder decrements it; at zero the packet is dropped and
an ICMP Time Exceeded is sent back to the source. `traceroute` sends packets with TTL 1,
2, 3 and reads the source address of each error. A `***` means no error came back
within the timeout — the hop may be forwarding fine and refusing to generate ICMP, or
the error may be rate-limited. It is evidence of silence, not of a break.

## Build

Work in `~/lab/net/day04`. Keep the whole lab in namespaces; nothing touches your real
network.

1. Create the topology above, adjusting names and addresses if you prefer. Run
   `ip -n a route`, `ip -n r route`, and `ip -n b route` and write all three tables into
   `routes.txt`.
2. Ping from `a` to `b` before enabling forwarding and record the exact error. Then
   enable it in `r` and ping again.
3. Capture on both router interfaces at once:
   `ip netns exec r tcpdump -ni vr1 -e` and `... -ni vr2 -e`. Ping an odd number of
   times and compare which frames appear on each side.
4. In the capture, find the TTL on ingress and egress for the same packet. Confirm the
   router decremented it by exactly one and rewrote both MAC addresses while leaving
   the IP addresses alone.
5. Run `traceroute -I 10.0.2.1` from `a`, then `-U`, then `-T -p 80`. Record which hops
   answer in each mode. The router is the only hop, so every difference is about which
   probe the target or the router chose to answer.
6. Block ICMP echo on `b` with an nftables rule in its `input` chain, then repeat the
   three traceroutes. Explain each `***` and each answer in terms of the probe type, not
   in terms of reachability.
7. Add a second path from `a` to `10.0.2.0/24` through a new router with a worse metric,
   and confirm with `ip route get` that the lower-metric path wins. Then break the
   preferred link and watch the table fail over or not, depending on whether the route
   was static or learned.

## Stretch

Remove the default route on `b` and give it only a route to `10.0.1.0/24`. Ping from
`a` succeeds on the way out and the reply is dropped on the way back. Prove it with
counters (`nft list ruleset` or `ip -s link`) and then fix it with one route. That
asymmetry is the most common real routing failure you will meet.

## Traps

> [!WARNING]
> `net.ipv4.ip_forward` and `net.ipv4.conf.all.forwarding` are the same knob viewed
> through two paths, but per-interface `forwarding` settings can still surprise you.
> Check the effective value with `sysctl net.ipv4.ip_forward` after any config reload.

> [!WARNING]
> Container and desktop firewall stacks install a `FORWARD` policy of `DROP`. Your
> routes and the forwarding sysctl can both be correct while nftables or iptables
> silently eats every transit packet. Counters, not the route table, tell you which.

> [!WARNING]
> `***` is a timeout, not a diagnosis. ICMP generation is rate-limited
> (`net.ipv4.icmp_ratelimit`), many networks filter it, and a busy router may not reply
> in time. Confirm the hop forwards with a TCP probe before you call it broken.
