---
day: 7
title: Network evidence and PCAP
minutes: 75
type: build
objective: Build a synthetic capture, then answer who talked to what and how often using only packet evidence.
done_when:
  - "`capture/lab.pcap` shows DNS, HTTP, and repeated TCP connections in `tshark -q -z io,phs`"
  - "`findings.md` names the internal host, external endpoints, and the beacon interval computed from frame times"
  - findings state what an empty or encrypted TCP stream cannot prove, rather than naming a protocol from the port number
sources:
  - title: Wireshark — tshark manual page
    url: https://www.wireshark.org/docs/man-pages/tshark.html
    kind: primary
  - title: Zeek documentation — log files
    url: https://docs.zeek.org/en/current/script-reference/log-files.html
    kind: primary
  - title: Malware Traffic Analysis — public exercise captures
    url: https://www.malware-traffic-analysis.net/
    kind: practice
---

## Why this matters

Packets are the least cooperative evidence and often the most decisive. A host
can lie about its process list and a log can be edited, but a capture taken at
the boundary shows the conversation that actually crossed it. The skill is not
reading hex; it is knowing which question a capture can answer and which one it
only appears to answer.

## The idea

A packet gives you a five-tuple, a timestamp, flags, and bytes. That supports
statements about conversations: who initiated, how much moved, how often, and
what names were requested. It does not tell you who was sitting at the keyboard,
whether the destination is malicious, or what an encrypted payload said.

Start wide, then narrow:

```text
tshark -r lab.pcap -q -z io,phs
tshark -r lab.pcap -Y dns -T fields -e frame.number -e frame.time_epoch -e ip.src -e dns.qry.name
tshark -r lab.pcap -Y "tcp.flags.syn==1 && tcp.flags.ack==0" \
  -T fields -e frame.number -e frame.time_epoch -e ip.src -e ip.dst -e tcp.dstport
```

Periodicity is the useful signal for beaconing: repeated connections to the same
endpoint at a stable interval, often with jitter. Compute deltas between
connection starts and report the median and range, not a single gap. A user
browsing produces bursts with irregular gaps; a beacon produces a rhythm.

Be precise about the limits. Port 443 is a number, not proof of TLS. An empty
stream may be a failed handshake, a NAT timeout, or a protocol your capture point
cannot see. A public IP is infrastructure, not a person.

## Build

1. Create `capture/` and a virtual environment with `scapy`. Write
   `capture/make_pcap.py` to generate 20+ packets from `192.0.2.10`: three DNS
   queries, three HTTP requests, and three TCP connections to
   `203.0.113.10:443` spaced 60 seconds apart. Set each packet's `.time`.
2. Write the capture to `capture/lab.pcap`. Verify protocol hierarchy and packet
   count with `tshark -q -z io,phs`.
3. Extract DNS queries, TCP SYNs, and HTTP requests with frame numbers and epoch
   times.
4. Compute the intervals between the three connections to `203.0.113.10`; report
   the median and range, and compare them with the HTTP request intervals.
5. Write `findings.md` with three sections: what the capture shows, what it
   suggests, and what it cannot establish. Every claim in the first cites a frame.
6. Add one sentence that would falsify your conclusion, and the check that tests it.

## Stretch

Add a second internal host that contacts the same endpoint on a different
schedule. Decide whether the evidence supports shared infrastructure, a shared
user, or coincidence, and name the additional data you need.

## Traps

> [!WARNING]
> Port 443 is not encryption and port 53 is not DNS. Malware uses both, and
> legitimate services use unusual ports. Name the protocol only when you have
> seen the protocol fields; otherwise write "TCP to port 443, payload not
> inspected".

> [!WARNING]
> A capture point defines your blind spot. A SPAN port on the DMZ switch will not
> show lateral movement between two internal hosts, and a host-based capture will
> miss traffic that bypassed the host. State where the capture was taken before
> you state what did not happen.
