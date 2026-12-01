---
day: 1
title: The layered model that matters
minutes: 75
type: build
objective: Annotate a captured packet header by header and name what each layer decided.
cold_open: 1
done_when:
  - your annotation gives the byte offset and length of every field you touch
  - you predict the TTL byte before reading it, in both the crafted frame and the live capture
  - you can say in one sentence what each of the four layers decided for this packet
sources:
  - title: RFC 791 — Internet Protocol
    url: https://www.rfc-editor.org/rfc/rfc791
    kind: primary
  - title: tcpdump manual — capture and hex output
    url: https://www.tcpdump.org/manpages/tcpdump.1.html
    kind: primary
  - title: Scapy documentation
    url: https://scapy.readthedocs.io/
    kind: practice
---

## Why this matters

When a connection hangs you get one symptom and four suspects. The socket said it
connected, so it wasn't DNS; the SYN left your machine, so maybe nothing came back;
the page loaded but slowly, so maybe it was never the network at all. The layered
model is not a diagram to recite — it's the rule that each header answers exactly
one question, which is how you decide what to capture next instead of guessing.

## The idea

Each layer writes its decision into a header and does not read the next one's.
Ethernet picks the next hop (a MAC address). IP picks the path (addresses, TTL).
TCP picks the conversation (ports, sequence numbers). The application picks the
meaning. Your kernel builds that same stack; Scapy just lets you build it by hand
and flatten it with `bytes()`:

```python
from scapy.all import Ether, IP, TCP, Raw

pkt = Ether(dst="ff:ff:ff:ff:ff:ff") / IP(dst="10.0.0.1", ttl=1) \
      / TCP(dport=80) / Raw(b"GET / HTTP/1.0\r\n\r\n")
raw = bytes(pkt)

print(len(raw), pkt.summary())
print(raw[:14].hex(" "))      # Ethernet: always 14 bytes
print(raw[14:34].hex(" "))    # IPv4: 20 bytes only because IHL says so
print(raw[34:54].hex(" "))    # TCP: 20 bytes only because data offset says so
```

Those two "only because" clauses are the whole lesson. Headers are variable
length, and the field that tells you the length is inside the header: IPv4's IHL
counts 32-bit words, TCP's data offset counts words too (and is ignored by more
parsers than any other field). Every "my parser is reading garbage" bug you will
ever hit is one of those two fields being assumed small.

`ttl` is a hop counter, not a timer. Each router decrements it; at zero the packet
dies and you get an ICMP Time Exceeded back. That single behaviour is the entire
mechanism behind `traceroute`, which is why the TTL byte is worth knowing by
offset before you know it by name.

## Build

Work in `~/lab/net/day01`. The artifact is `layers.txt` plus `http.pcap`, the
first entries in the packet notebook you'll keep for the whole course.

1. Create `frame.py` with the block above, plus
   `open("frame.bin", "wb").write(raw)` at the end.
2. Run it with `uv run --with scapy python frame.py`, then `xxd frame.bin | head`.
   Confirm the first six bytes are `ff ff ff ff ff ff`.
3. Write `layers.txt`. One line per header: name, start offset, length, and the
   field that determined the length. Add the destination MAC, IP total length,
   TTL, protocol number, both ports, and the TCP flags. Predict each value
   before you read it off the dump; a wrong prediction is the study material.
4. In one terminal, start the capture:
   `sudo tcpdump -i lo -n -X 'tcp port 8080' -w http.pcap`. In another, run
   `python -m http.server 8080` and then `curl -s http://127.0.0.1:8080/ >/dev/null`.
   Stop the capture with `Ctrl-C`.
5. Read it back with `tcpdump -r http.pcap -X -n | head -40`. Find the IP TTL byte
   (offset 8 into the IP header) and the TCP flags byte (offset 13 into the TCP
   header) and check them against what you predicted in step 3.
6. Add a `notes.md` line naming one field you misread and why. That line is the
   part you'll actually remember next week.

## Stretch

Throw Scapy away and parse `frame.bin` with `struct.unpack_from` only — source and
destination MAC, IP total length, TTL, protocol, both ports, and the flags. Diff
your output against `pkt.show()`. Every mismatch is a field you assumed instead of
read, and you will find at least one.

## Traps

> [!WARNING]
> The Ethernet header shifts every offset by 14. If you dump `frame.bin` and
> reason about "the IP header at byte 0", every field you read after that is
> garbage — and plausibly-sized garbage, which is worse than an error.

> [!WARNING]
> Locally captured outbound packets often show `incorrect checksum`. That is
> checksum offload: your NIC fills it in after `tcpdump` sees the packet. Don't
> chase it, and don't conclude the packet is malformed.

> [!WARNING]
> A minimum Ethernet frame is 60 bytes of payload plus FCS, so small frames get
> padded. If your byte count doesn't match your header lengths, check for padding
> before you check your arithmetic.
