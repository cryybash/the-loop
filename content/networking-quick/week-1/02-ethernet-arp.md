---
day: 2
title: Ethernet and ARP
minutes: 75
type: build
objective: Resolve an IP to a MAC on your own link and explain what the broadcast did.
cold_open: 1
done_when:
  - "`net/arp.md` records the gateway IP, its MAC, and the interface it was learned on"
  - "the neighbor entry moves from REACHABLE or DELAY to STALE and back after traffic"
  - "you explain why ARP is link-local and why it does not cross a router"
sources:
  - title: RFC 826 — An Ethernet Address Resolution Protocol
    url: https://www.rfc-editor.org/rfc/rfc826.html
    kind: primary
  - title: man7 — ip-neighbour(8)
    url: https://man7.org/linux/man-pages/man8/ip-neighbour.8.html
    kind: primary
  - title: Wireshark — ARP capture filter
    url: https://wiki.wireshark.org/ARP
    kind: practice
---

## Why this matters

A host can have the right IP, the right route, and the right DNS answer and still
fail to send a single frame because it cannot resolve the next hop's MAC. ARP
failures look like "the network is down" while `ping` to an IP on the same subnet
fails and `ping` to a name fails for a different reason. Knowing the neighbor table
separates those.

## The idea

Ethernet delivers frames on one link. To send an IP packet to the next hop, the
host needs that hop's MAC address. ARP asks "who has this IP?" in a broadcast frame
and the owner replies with its MAC. The answer is cached in the neighbor table with
a state and a timeout.

```bash
ip -br addr                 # local interfaces and addresses
ip route                    # where the default goes
ip neigh                    # IP -> MAC cache and state
ip neigh flush dev eth0     # force a fresh resolution (own host only)
```

`REACHABLE` means the entry was confirmed recently. `STALE` means it is usable but
needs confirmation before relying on it. `FAILED` means no answer. A router does not
forward ARP; each link resolves its own next hop, which is why a remote host's MAC
never appears in your cache.

## Build

Work on a VM or a container attached to a bridge. Do not flush neighbors on a host
you need.

1. Record `ip -br addr` and `ip route`. Identify the default gateway.
2. Run `ip neigh show` and find the gateway entry. If it is missing, `ping -c 1`
   the gateway, then look again.
3. Capture the exchange: `sudo tcpdump -i <iface> -nn -e arp` while you delete and
   re-resolve one entry (`sudo ip neigh del <gateway> dev <iface>` then ping).
4. Write `net/arp.md`: the broadcast request, the unicast reply, the two MAC
   addresses, and the state transitions you observed.
5. Explain in two sentences why the destination MAC in a frame to a remote server
   is the router's MAC, not the server's.

If you are in a container with no gateway, use the bridge interface and the host
address, or run two network namespaces connected by a veth pair and resolve between
them. Record which setup you used.

## Stretch

Create two network namespaces joined by a veth pair, assign addresses, and watch
the first ping fail until ARP resolves. Then disable one end and show the neighbor
entry going `FAILED`. Delete the namespaces when you are done.

## Traps

> [!WARNING]
> ARP has no authentication. A wrong or spoofed reply can redirect your traffic on
> a local link. Do not treat a correct neighbor entry as proof of a trusted network.

> [!WARNING]
> A MAC address is not globally unique in practice: virtual interfaces, bridges,
> and containers reuse locally administered addresses. Do not build identity on it.

> [!WARNING]
> `ip neigh flush all` on a production host can cause a brief storm of resolution
> traffic. Flush one entry, on a host you own, when you are testing.
