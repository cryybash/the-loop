---
day: 12
title: VPNs and tunnels
minutes: 75
type: build
objective: Stand up a tunnel, capture it, and compute what it costs in MTU.
build: >
  Bring up WireGuard between two namespaces, ping across it while capturing the outer interface,
  then repeat with an `ipip` tunnel. Compute the MTU penalty for each and prove it with a bisected
  `ping -M do -s`.
done_when:
  - the outer capture shows encrypted UDP with no readable inner header
  - the inner ping succeeds while the outer payload is opaque
  - your MTU numbers match what the bisection found to the byte
sources:
  - title: WireGuard quick start — the exact `wg` and `ip` sequence
    url: https://www.wireguard.com/quickstart/
    kind: primary
  - title: tcpdump manual
    url: https://www.tcpdump.org/manpages/tcpdump.1.html
    kind: primary
  - title: RFC 1918 — addressing for the inner network
    url: https://datatracker.ietf.org/doc/html/rfc1918
    kind: primary
---

## Why this matters

A tunnel is an agreement to carry one packet inside another, and the moment you do that
the path MTU stops being 1500. Small packets — pings, handshakes, DNS — sail through;
the first large response stalls, and the application reports a timeout with no error
from the network. Knowing the exact overhead of your tunnel turns that from a mystery
into arithmetic, and the bisection proves the arithmetic is right.

## The idea

Encapsulation adds a header. `ipip` puts the inner IPv4 packet directly inside a new
IPv4 packet: 20 bytes, so a 1500-byte path carries 1480 bytes of inner packet. WireGuard
is UDP plus its own transport header and an authentication tag: 20 bytes of outer IP,
8 of UDP, and 32 of WireGuard, so 60 bytes and an inner MTU of 1440 over IPv4. With an
IPv6 outer header it is 80 bytes and 1420 — which is why 1420 is the usual default.

```bash
ip -n a link add wg0 type wireguard
ip -n a addr add 10.9.0.1/24 dev wg0
ip netns exec a wg set wg0 listen-port 51820 private-key a.key
ip netns exec a wg set wg0 peer "$(cat b.pub)" endpoint 10.0.0.2:51821 allowed-ips 10.9.0.0/24
ip -n a link set wg0 up
```

The outer capture is the lesson. On the veth you see UDP to port 51820 and a payload
that begins with a WireGuard message type and then ciphertext. There is no inner IP
header, no inner port, no inner payload — an observer gets the endpoints, the size, and
the timing, and nothing inside. `ipip`, by contrast, hands you the inner header in the
clear, which is why it is a routing tool and not a privacy tool.

`AllowedIPs` is not a firewall list. It is the crypto-routing table: an inner destination
must match a peer's allowed prefixes or it is not encrypted for that peer at all. Getting
it wrong produces a tunnel that comes up and passes nothing, with no error on either
side.

## Build

Work in `~/lab/net/day12`. Two namespaces `a` and `b`, one veth between them.

1. Create the veth pair with `10.0.0.1/24` and `10.0.0.2/24`. Confirm a plain ping
   between the namespaces before adding any tunnel.
2. Generate keys in each namespace with `wg genkey` and `wg pubkey`. Keep the private
   keys at mode `0600`; a world-readable key is the whole tunnel.
3. Configure `wg0` on both sides: addresses `10.9.0.1/24` and `10.9.0.2/24`, listen
   ports 51820 and 51821, and each peer's public key, endpoint, and `allowed-ips
   10.9.0.0/24`.
4. Start `ip netns exec a tcpdump -ni va -e udp` and ping `10.9.0.2`. Confirm the inner
   ping succeeded and the outer capture shows only UDP with an opaque payload. Write
   down the outer source and destination ports.
5. Bring the tunnel down and repeat the ping. Confirm it fails, and that the failure is
   "Network is unreachable" or a timeout depending on whether the route disappeared with
   the link.
6. Build an `ipip` tunnel between the same namespaces with addresses `10.9.1.1/24` and
   `10.9.1.2/24`, and capture it. Point at the inner IP header in the clear and contrast
   it with step 4.
7. Bisect the MTU for both tunnels. From inside, run `ping -M do -s <size> 10.9.0.2`
   and `10.9.1.2`, doubling then halving until you find the largest size that passes.
   Add 28 bytes for the inner IP and ICMP headers, and compare the total with the
   interface MTU and with the overhead you predicted.

## Stretch

Set the tunnel interface MTU deliberately too high and send a large payload with the DF
bit set from inside. Capture on the outer interface and find where the packet dies. Then
add an ICMP "fragmentation needed" rule that is dropped and show that small packets still
work while large ones black-hole — the failure mode that makes MTU bugs so confusing.

## Traps

> [!WARNING]
> `AllowedIPs` controls which destinations are routed into the tunnel as much as which
> are accepted. A missing inner subnet means the packet leaves in the clear or not at
> all, and `wg show` looks healthy either way.

> [!WARNING]
> A tunnel handshake can succeed while data fails. Key exchange packets are small; a
> path MTU of 1400 lets them through and drops full-size inner packets. Test with a large
> payload, not with a ping.

> [!WARNING]
> `wg-quick` in a namespace needs the namespace's own resolver and routing setup, and it
> edits rules you may not expect. For lab work, prefer the raw `ip link` and `wg set`
> sequence above so every change is visible.
