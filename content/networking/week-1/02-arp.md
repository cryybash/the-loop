---
day: 2
title: Ethernet, ARP, and the L2 lie
minutes: 75
type: build
objective: Prove that traffic on a LAN is delivered to a MAC address, not an IP.
build: >
  Flush `ip neigh`, capture an ARP request and reply, then enumerate your own /24 with
  `srp(Ether(dst=ff:ff:ff:ff:ff:ff)/ARP(pdst=...))`. Explain why a frame bound for the
  internet still carries your gateway's MAC.
done_when:
  - a capture shows the request and the reply, with sender and target fields labelled
  - your /24 sweep lists every live host with its MAC
  - you can name the destination MAC on a frame addressed to 1.1.1.1 and why it is that
sources:
  - title: RFC 826 — An Ethernet Address Resolution Protocol
    url: https://www.rfc-editor.org/rfc/rfc826
    kind: primary
  - title: Scapy — ARP and `srp()`
    url: https://scapy.readthedocs.io/
    kind: practice
---

## Why this matters

Two hosts on one switch, same subnet, same gateway, and only one of them reaches
anything. The IP settings look identical, so the firewall gets blamed before a single
frame has left the wire. On a LAN the IP header is cargo: the destination MAC is the
delivery decision, and ARP is what fills it in. Reading that exchange tells you which
layer is actually lying.

## The idea

ARP answers one question on one broadcast domain: which MAC owns this next-hop IPv4
address? The request is broadcast to `ff:ff:ff:ff:ff:ff` with a zero target MAC; the
owner of the target IP answers unicast. Four address fields, four pages of RFC 826.

The answer is cached, and the cache states matter more than the protocol. `REACHABLE`
is fresh, `STALE` is usable but unverified, and the kernel re-probes with a unicast ARP
the next time it sends. `FAILED` means the probes went unanswered, not that the host is
off.

```python
from scapy.all import ARP, Ether, srp

ans, _ = srp(Ether(dst="ff:ff:ff:ff:ff:ff") / ARP(pdst="10.0.0.0/24"),
             timeout=1, verbose=0)
for _, reply in ans:
    print(reply.psrc, reply.hwsrc)
```

The lie is in the title: a frame bound for `1.1.1.1` still carries your gateway's MAC.
Ethernet has no concept of a remote network. Your host routes, picks the gateway as
next hop, ARPs for the gateway, and frames the packet to it. Each router rewrites the
frame and leaves the IP addresses alone, NAT aside. That is why an ARP fault and a
routing fault both look like silence.

## Build

Work in `~/lab/net/day02`. Capture only your own subnet.

1. Record the interface, address, and prefix with `ip -brief addr show` and `ip route`.
   Write down the exact subnet you are allowed to sweep.
2. Start `sudo tcpdump -i eth0 -n -e arp`. In another shell,
   `sudo ip neigh flush dev eth0`, then `ping -c 1 <gateway>`.
3. Label `Request who-has` and `Reply ... is-at`. For each packet write down the
   sender MAC and IP and the target MAC and IP. The request's destination MAC is the
   broadcast address; the reply's is your own.
4. Run `ip neigh show dev eth0`. Ping again and watch the state. Wait past the
   reachable timeout and ping while capturing — the unicast re-probe is the `STALE`
   path doing its job.
5. Sweep your own /24 with the block above, using your real prefix. Never sweep a
   network you do not administer. Save `ip mac` pairs to `hosts.txt`.
6. Diff `hosts.txt` against `ip neigh`. Anything cached but absent from the sweep is
   worth explaining: a stale entry, a host that filters ARP, or a wrong prefix.
7. Write `gateway.md`: the destination MAC for `1.1.1.1`, in one sentence with the
   reason, and the same for a host on your own subnet.

## Stretch

Send a gratuitous ARP for your own address with `arping -U -I eth0 <your-ip>` while
capturing on a second host, and watch its cache adopt the mapping. Then explain what a
switch feature like dynamic ARP inspection has to check to stop the same trick aimed at
someone else's address.

## Traps

> [!WARNING]
> ARP never crosses a router. An empty neighbour entry for a host on another subnet is
> normal — you only ever ARP for the next hop. Flushing the cache and ARPing for the
> remote address will make a healthy host look dead.

> [!WARNING]
> The reply's MAC is not proof of identity. Proxy ARP, load-balancer VIPs, and VRRP all
> answer for addresses they do not own. Compare the sender MAC with the expected NIC
> before trusting the mapping.

> [!WARNING]
> `ip neigh` is a cache, not an inventory. A `STALE` entry can point at a MAC that
> moved, and `FAILED` can mean the host answers on a different interface. Confirm with
> a fresh capture before reporting a host missing.
