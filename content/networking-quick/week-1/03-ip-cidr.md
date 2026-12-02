---
day: 3
title: IP addresses and CIDR
minutes: 75
type: build
objective: Split a network into subnets by hand and verify the route the host chooses.
cold_open: 1
done_when:
  - "`net/subnets.md` gives network, first host, last host, and broadcast for three /26 subnets"
  - "`ip route get <address>` picks the interface and next hop you predicted"
  - "one address is correctly rejected as a host address because it is the broadcast"
sources:
  - title: RFC 4632 — Classless Inter-domain Routing
    url: https://www.rfc-editor.org/rfc/rfc4632.html
    kind: primary
  - title: man7 — ip-route(8)
    url: https://man7.org/linux/man-pages/man8/ip-route.8.html
    kind: primary
  - title: Cloudflare Learning Center — networking
    url: https://www.cloudflare.com/learning/
    kind: practice
---

## Why this matters

Most "can't reach the host" tickets are answered by one question: is the
destination on-link or behind the gateway? That is CIDR arithmetic plus the route
table. If you cannot tell whether two addresses share a subnet, you cannot tell
whether ARP or routing is the layer to debug. The arithmetic is small and worth
doing in your head.

## The idea

An IPv4 address is 32 bits. A prefix length says how many leading bits are the
network. `/24` leaves 8 host bits: 256 addresses, 254 usable. `/26` leaves 6:
64 addresses, 62 usable. The first address is the network, the last is the
broadcast, and neither is assigned to a host.

```text
10.20.0.0/24 split into /26:
10.20.0.0/26    hosts .1-.62     broadcast .63
10.20.0.64/26   hosts .65-.126   broadcast .127
10.20.0.128/26  hosts .129-.190  broadcast .191
10.20.0.192/26  hosts .193-.254  broadcast .255
```

The route table is longest-prefix match. A `/32` host route beats a `/24`, which
beats the default. `ip route get` runs the same lookup the kernel uses and tells
you the chosen source address and interface.

```bash
ip -br addr
ip route
ip route get 10.20.0.70
```

## Build

1. Write `net/subnets.md`. Split `10.20.0.0/24` into four `/26` networks. For each,
   give the network, first host, last host, broadcast, and usable count.
2. Pick one address in each subnet and run `ip route get` for it. Record the
   interface and next hop. You will need an interface with a route that covers
   `10.20.0.0/16`; add one in a network namespace or lab VM if necessary.
3. Add a temporary address in one subnet on a lab interface:
   `sudo ip addr add 10.20.0.10/26 dev <iface>`. Prove the host can reach
   `10.20.0.11` on-link and must route to `10.20.0.70` through the gateway.
4. Try to assign a broadcast address as a host address and record the error or the
   reason it is wrong. Remove the temporary address when done.
5. Explain why `10.20.0.63/26` and `10.20.0.127/26` are not usable hosts.

Use a disposable namespace or VM for address changes. Do not change the address of
the interface you are using to reach the machine.

## Stretch

Add a second address to the same interface in a different subnet and show that the
kernel now answers ARP for both. Then explain why this is useful for a migration
and dangerous if the old subnet was not meant to be reachable.

## Traps

> [!WARNING]
> `192.168.1.0/24` and `192.168.1.0/25` are different networks with different
> broadcasts. A mask typo can make two hosts that look adjacent unable to talk.

> [!WARNING]
> The default route is not a fallback for a missing local route in every stack;
> a host with no route to a network drops the packet and may return "network
> unreachable" rather than sending it to the gateway.

> [!WARNING]
> Do not infer on-link reachability from similar-looking addresses. Compare the
> prefix, not the first three octets.
