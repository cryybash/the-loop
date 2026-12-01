---
day: 8
title: Explain a full exchange
minutes: 120
type: project
objective: Capture a complete client-to-server exchange and explain every layer's decision from evidence.
cold_open: 2
done_when:
  - "`net/exchange.md` covers name lookup, route choice, ARP or gateway, TCP handshake, request, response, and close"
  - "every claim cites a packet number, a command output, or a documented field"
  - "one injected failure is reproduced and explained from the capture, not from memory"
sources:
  - title: RFC 9293 — Transmission Control Protocol
    url: https://www.rfc-editor.org/rfc/rfc9293.html
    kind: primary
  - title: RFC 9110 — HTTP Semantics
    url: https://www.rfc-editor.org/rfc/rfc9110.html
    kind: primary
  - title: Wireshark User's Guide
    url: https://www.wireshark.org/docs/wsug_html_chunked/
    kind: practice
---

## Why this matters

This is the artifact the whole course points at: one exchange, explained from the
wire up, with evidence a stranger can check. It is also the interview answer to
"walk me through what happens when you type a URL", except it is true for your
machine and your capture instead of a memorised diagram.

## The idea

A complete explanation has seven decisions:

1. **Name.** Which resolver answered, with which record and TTL?
2. **Route.** Which interface and next hop, and why that one?
3. **Link.** Was ARP needed, and what did the neighbor table say?
4. **Transport.** Did TCP open, with which addresses and ports, and how long did
   each step take?
5. **Application.** What was requested, what status came back, and how was the body
   framed?
6. **Close.** Who closed first, and did the connection end in `TIME_WAIT`?
7. **Failure.** What did you break, and which layer's evidence showed it?

A claim without a packet number or a command is an opinion. The report should make
that distinction visible.

## Build

This is the course capstone. Keep it to one machine and one destination you own.

1. Choose an exchange: a local HTTP server, a local TLS server, or a DNS query to
   your own resolver. Write the question first.
2. Capture from before the name lookup to after the close. Use a filter narrow
   enough to keep the file small, and record the command.
3. Write `net/exchange.md` with the seven sections. Cite packet numbers and
   command output. Include the total time and the slowest step.
4. Inject one failure: stop the server, use the wrong port, or point at a name that
   does not resolve. Capture it and explain which layer produced the symptom.
5. Add a one-page diagram: client, resolver, gateway, server, and the arrows you
   actually observed. Mark anything you inferred rather than captured.
6. Read the report a day later and remove every sentence you cannot defend from the
   pcap or a command. That edit is the real work.

If you cannot capture (no privileges), use `strace -f -e trace=network` plus
`ss` output and say explicitly that you have syscall evidence, not wire evidence.

## Stretch

Repeat the exchange over IPv6 if your lab supports it. Record what changed in the
handshake and what stayed the same. Then explain why the same application code can
work on both.

## Traps

> [!WARNING]
> A memorable diagram is not evidence. If the capture does not show it, label it
> as inference or remove it.

> [!WARNING]
> Timing from a busy host includes scheduling noise. Take three captures and
> report a range, not a single number presented as a benchmark.

> [!WARNING]
> Do not publish a pcap with real credentials, cookies, or internal addresses.
> Redact the evidence and keep the original local.
