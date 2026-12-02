---
day: 11
title: DHCP and VLAN basics
minutes: 90
type: build
objective: Capture a lease and read a VLAN tag without guessing at offsets.
build: >
  Run `dnsmasq` inside a namespace, capture the DORA exchange, and label every broadcast. Then
  craft `Dot1Q(vlan=42)` frames and compare tagged against untagged captures with `tcpdump -e`.
done_when:
  - all four DORA messages are labelled, with their destination MACs
  - the VLAN ID appears at the offset you predicted, in the tagged capture
  - you can explain what a switch does with an untagged frame arriving on a trunk port
sources:
  - title: tcpdump manual — link-layer decoding with `-e`
    url: https://www.tcpdump.org/manpages/tcpdump.1.html
    kind: primary
  - title: Kurose & Ross — Wireshark labs (DHCP and Ethernet)
    url: https://gaia.cs.umass.edu/kurose_ross/interactive/
    kind: practice
---

## Why this matters

A host that cannot get an address is invisible: no IP means no ping, no DNS, and no logs
from the host itself. DHCP is also the one exchange where broadcast is not an
implementation detail but the mechanism. VLANs sit underneath it, adding four bytes that
shift every offset you learned last week. Getting both right is what lets you tell "no
DHCP server on this segment" from "the offer went to the wrong VLAN".

## The idea

DORA is four messages. The client has no address, so DISCOVER goes from `0.0.0.0:68` to
`255.255.255.255:67` in a frame to `ff:ff:ff:ff:ff:ff`. The server OFFERs an address,
the client REQUESTs it — broadcast again, so every server knows which offer was accepted
— and the server ACKs. The lease carries a duration and two timers: T1 at 50% for renew,
T2 at 87.5% for rebind. A relay agent forwards these across subnets by setting `giaddr`,
which is how one server serves many segments.

802.1Q inserts four bytes between the source MAC and the EtherType. The first two are the
TPID `0x8100`, the next two carry priority, DEI, and the 12-bit VLAN ID. That means the
tag occupies offsets 12–15 and the inner EtherType moves to 16, so the IP header starts
at byte 18 instead of 14. If you predicted "IP at 14" and the frame is tagged, every
field after it is wrong by four bytes — and wrong in a plausible way.

```python
from scapy.all import Dot1Q, Ether, IP, UDP, sendp

frame = Ether(dst="ff:ff:ff:ff:ff:ff") / Dot1Q(vlan=42) \
        / IP(dst="10.20.0.1") / UDP(sport=1234, dport=9)
sendp(frame, iface="v0")
```

A switch has two kinds of port. An access port belongs to one VLAN and strips the tag
before delivering to the host; a trunk port carries many VLANs and expects tags. An
untagged frame arriving on a trunk goes to the native VLAN, which is a configuration
decision, not a default you can assume. Mismatched native VLANs are a classic cause of
"the capture shows the packet but the host never gets it".

## Build

Work in `~/lab/net/day11`. Two namespaces, `srv` and `cli`, joined by a veth pair.

1. Create the pair, give `srv` the address `10.20.0.1/24`, and bring both ends up. Write
   `ip -n cli addr` before and after — it starts empty, which is the point.
2. Write `dnsmasq.conf` with `interface=vs`, `bind-interfaces`,
   `dhcp-range=10.20.0.100,10.20.0.150,255.255.255.0,1h`, and
   `dhcp-option=3,10.20.0.1`. Run it in the foreground inside the namespace.
3. Start `ip netns exec cli tcpdump -ni vc -e -w dora.pcap` and then run a DHCP client in
   `cli` (`dhclient -v vc`, `udhcpc -i vc`, or `dhcpcd vc`, whichever you have). Stop the
   capture once the lease is bound.
4. Label all four messages in order. For each write the source and destination IP, the
   source and destination MAC, and whether it was broadcast at layer 2, layer 3, or both.
   Note where OFFER and ACK are unicast and why the broadcast flag changes that.
5. Confirm the lease in `cli` with `ip -n cli addr` and `ip -n cli route`. Then check the
   timers in the lease file or the capture options.
6. Craft the tagged frame above into a veth pair and capture with `tcpdump -e -n -i v0`
   and on the peer. Find `0x8100`, read the TCI, and write the byte offsets of the tag,
   the inner EtherType, and the IP header. Confirm the ID is 42.
7. Send the same payload untagged and compare the two captures side by side. Write the
   four-byte shift down, then answer: what does a switch do with an untagged frame on a
   trunk port, and what does the host on the access port see?

## Stretch

Add a third namespace as a DHCP relay: no server on its segment, with `dhcrelay` or a
Scapy-crafted forward that sets `giaddr`. Capture the relayed DISCOVER and explain how
the server chooses an address pool from `giaddr` rather than from the source address.

## Traps

> [!WARNING]
> Hardware VLAN offload can strip the tag before `tcpdump` sees it, so `-e` shows an
> untagged frame on an interface you know is tagged. Disable it for the experiment with
> `ethtool -K <iface> rxvlan off txvlan off`, or capture on a veth where it does not
> apply.

> [!WARNING]
> A tagged frame is four bytes larger. If the path MTU is exactly 1500, a full-size
> tagged frame exceeds it and gets dropped or fragmented. That shows up as a working
> ping and a hanging large transfer.

> [!WARNING]
> OFFER and ACK need not be broadcast. Some clients set the broadcast flag, some servers
> always unicast to the offered address, and relays change the picture. Do not conclude
> the exchange is broken because one message is not to `ff:ff:ff:ff:ff:ff`.
