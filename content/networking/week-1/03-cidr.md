---
day: 3
title: IP addressing and CIDR math
minutes: 75
type: build
objective: Do subnet arithmetic in your head and verify it against the kernel.
build: >
  Split a /24 into four /26s with `ipaddress`, assign them to dummy interfaces, and confirm
  with `ip route get` and `ping -b`. Then answer five boundary questions for /27, /29, and
  /30 in under thirty seconds each.
done_when:
  - all four /26s are configured and mutually reachable inside the box
  - each /26 network, broadcast, and usable range is right without a calculator
  - you can state which addresses in a /30 are usable and which are not
sources:
  - title: Practical Networking — subnetting, worked
    url: https://www.practicalnetworking.net/stand-alone/subnetting/
    kind: practice
  - title: RFC 1918 — private address allocation
    url: https://datatracker.ietf.org/doc/html/rfc1918
    kind: primary
---

## Why this matters

Almost every "the firewall rule looks right" incident is a mask error. A /25 treated as
a /24 widens a rule to cover hosts that were meant to be outside it, and a /26 typed as
a /27 silently excludes half the machines. Subnet math is not exam trivia: it is how you
know which addresses a rule, a route, or a scan actually covers before it runs.

## The idea

A prefix length counts leading network bits. The mask is only a spelling of that count;
the network address is the address with the host bits zeroed, and the broadcast is the
same with host bits set. For a /26 there are six host bits, so 64 addresses: 62 usable
in the classic convention, with `.0` and `.63` reserved.

| prefix | addresses | classic usable |
|---|---|---|
| /24 | 256 | 254 |
| /26 | 64 | 62 |
| /27 | 32 | 30 |
| /29 | 8 | 6 |
| /30 | 4 | 2 |
| /31 | 2 | 2 (RFC 3021) |
| /32 | 1 | 1 (host route) |

The kernel is more literal than the convention. It will happily hold `.0` or `.63` as a
host address on an interface; "reserved" is a human agreement, and `ping -b` exists
precisely because the broadcast address is a real destination.

```python
import ipaddress

net = ipaddress.ip_network("10.10.0.0/24")
for sub in net.subnets(new_prefix=26):
    hosts = list(sub.hosts())
    print(sub, hosts[0], hosts[-1], sub.num_addresses)
```

`.hosts()` is where the /31 and /32 exceptions bite: for a /31 it returns both
addresses, and for a /32 it returns one. Any "usable = size - 2" formula you write will
be wrong at exactly the sizes used for point-to-point links.

## Build

Work in `~/lab/net/day03`. You need root for the interface commands.

1. Create a dummy interface: `sudo ip link add lab0 type dummy`, then
   `sudo ip link set lab0 up`. It accepts configuration and drops what it sends.
2. Run the block above and write the four networks, their broadcast addresses, and
   their usable ranges into `cidr.txt` before you touch the kernel.
3. Add one address from each /26 to `lab0`:
   `sudo ip addr add 10.10.0.1/26 dev lab0`, and the same for `.65/26`, `.129/26`,
   `.193/26`. All four subnets now live on one interface.
4. Run `ip route show dev lab0`. You should see four connected routes, one per /26.
   Then `ip route get 10.10.0.63` and `ip route get 10.10.0.64` — one is a broadcast
   address, the other is the first address of the next subnet, and the kernel treats
   them differently.
5. Ping the four addresses you assigned. They answer from the local table, not the
   connected routes; say so in your notes, because that distinction decides whether a
   test proves anything.
6. Enable broadcast replies for the lab only:
   `sudo sysctl -w net.ipv4.icmp_echo_ignore_broadcasts=0`, then
   `ping -b -c 1 -I lab0 10.10.0.63`. Record whether a reply arrives and why.
7. Answer five boundary questions cold: the last usable host in `10.10.0.0/27`, the
   broadcast of `10.10.0.32/29`, the two usable addresses of `10.10.0.4/30`, the number
   of /30s inside a /26, and whether `10.10.0.64/26` and `10.10.0.65/26` are the same
   network. Check each with `ipaddress`, and mark the ones you got wrong.

## Stretch

Replace the dummy interface with a veth pair into a second namespace and put one address
in each of two /26s on each side. Then a real `ping` exercises the connected routes
instead of the local table, and a broadcast ping has a host that can answer it.

## Traps

> [!WARNING]
> A mask and a wildcard are inverses. Cisco-style ACLs and some tools take
> `0.0.0.63` where you expect `255.255.255.192`, so a rule copied between systems can
> match the exact opposite set of addresses while looking plausible.

> [!WARNING]
> Overlapping subnets on one host do not fail loudly. The kernel keeps both connected
> routes, and source-address selection may pick the address from the wrong subnet.
> `ip route get <addr> from <addr>` is the check; the route table alone will not show
> you the mistake.

> [!WARNING]
> `ping -b` is not a reachability test. Many hosts and most routers drop broadcast
> echo, and `icmp_echo_ignore_broadcasts` defaults to on. No reply proves nothing about
> the subnet.
