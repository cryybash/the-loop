---
day: 1
title: One packet, four headers
minutes: 75
type: build
objective: Read a captured packet as nested headers and say what each layer decided.
cold_open: 1
done_when:
  - "`net/layers.md` names the Ethernet, IP, TCP, and application fields for one real packet"
  - "the capture shows the destination MAC, destination IP, destination port, and payload length"
  - "you can explain why the loopback interface has no Ethernet header"
sources:
  - title: RFC 791 — Internet Protocol
    url: https://www.rfc-editor.org/rfc/rfc791.html
    kind: primary
  - title: Wireshark User's Guide
    url: https://www.wireshark.org/docs/wsug_html_chunked/
    kind: primary
  - title: Beej's Guide to Network Programming
    url: https://beej.us/guide/bgnet/
    kind: practice
---

## Why this matters

"Packet loss" and "latency" are conclusions, not observations. The observation is
a frame arriving with a header that says one thing while the log says another. If
you can read a packet as four nested decisions — which NIC, which host, which
program, which request — you can localise a fault to a layer instead of restarting
things until it works.

## The idea

Each layer adds a header and hands the result down. Ethernet decides the next hop
on the local link. IP decides the destination host and how to route toward it. TCP
or UDP decides the program and the delivery contract. The application decides what
the bytes mean. On the way back, each layer strips its header.

```text
Ethernet | dst MAC | src MAC | type
IP       | src IP  | dst IP  | protocol | TTL
TCP      | src port| dst port| seq | ack | flags | window
HTTP     | method  | path    | headers | body
```

The MTU is the largest frame payload the link will carry. When a packet is larger,
IP fragments it (IPv4) or tells the sender to send smaller pieces (IPv6, with Path
MTU Discovery). A working ping and a broken large transfer often means an MTU
problem, not a routing problem.

## Build

1. Start a local server: `python3 -m http.server 8080 --bind 127.0.0.1`.
2. In another terminal, capture one request:
   `sudo tcpdump -i lo -nn -e -c 6 'tcp port 8080'`.
   If you cannot capture, use the same command in a disposable container with
   `--cap-add=NET_RAW`, or capture on a lab VM.
3. Trigger it with `curl -s http://127.0.0.1:8080/`.
4. Write `net/layers.md` with a table: layer, field, value, and the decision it
   made. Cover the destination MAC, destination IP, destination port, TCP flags,
   and payload length.
5. Add one paragraph explaining why `lo` shows no Ethernet addresses, and what
   the capture shows instead.
6. Repeat with `-i any` and note which interface names appear.

Keep the capture file for the later sessions: add `-w net/first.pcap` and read it
back with `tcpdump -nn -r net/first.pcap`.

## Stretch

Capture a DNS query and an HTTP request in the same file. Identify one field that
exists in both transport headers and one that exists only in the application
payload. Explain why the application header is not visible to the router.

## Traps

> [!WARNING]
> `tcpdump` without `-nn` resolves names, which can generate extra DNS traffic and
> make the capture look like it contains requests you did not make.

> [!WARNING]
> `-i any` uses a pseudo-interface and may show link-layer headers differently.
> Capture on the real interface when the MAC address matters.

> [!WARNING]
> A capture on the client sees what the client sent and received, not what the
> server saw. Missing packets can be missing at one end only.
