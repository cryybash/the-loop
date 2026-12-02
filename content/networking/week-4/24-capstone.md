---
day: 24
title: Explain and reproduce a full exchange
minutes: 120
type: project
objective: Capture a complete exchange, inject a failure, and explain both from evidence.
done_when:
- the capture and the report cover all five stages
- the failure is reproduced and tied to a specific packet or command
- every claim is linked to evidence and the pcap is small enough to review
sources:
- title: RFC 9110 — HTTP Semantics
  url: https://www.rfc-editor.org/rfc/rfc9110.html
  kind: primary
- title: Wireshark User's Guide
  url: https://www.wireshark.org/docs/wsug_html_chunked/
  kind: primary
- title: Cloudflare Learning Center — networking
  url: https://www.cloudflare.com/learning/
  kind: practice
---

## Why this matters

A network explanation is only useful if someone else can check it. This capstone
asks for the full story — name, route, link, transport, application, close — plus a
failure you reproduced, all tied to packets or commands. It is the difference
between "the network was slow" and "the SYN-ACK arrived 2.4 seconds after the SYN,
and the retransmission at frame 19 explains the rest".

## The idea

Evidence has a shape. For each stage, name the decision, the command or packet that
shows it, and the limit of what it proves.

| Stage | Evidence | What it does not prove |
|---|---|---|
| Name | `dig` answer, TTL | the path to the resolver |
| Route | `ip route get` | the return path |
| Link | ARP or neighbor entry | the remote link |
| Transport | SYN / SYN-ACK / ACK | application health |
| Application | request and status | server-side state |
| Close | FIN / RST / TIME_WAIT | why the application closed |

A capture on one host is one side of the story. Say which side you captured.

## Build

1. Pick an exchange you own: local HTTP, local TLS, or DNS to your resolver.
2. Capture from before the name lookup to after the close. Keep the filter narrow.
3. Write `net/exchange.md` with the six stages and an evidence table.
4. Inject one failure: wrong route, blocked port, wrong name, or an MTU problem.
   Capture it and identify the first failing layer.
5. Reproduce the failure from the report alone. If you cannot, the report is
   missing a step.
6. Add a one-page diagram with observed links solid and inferred links dashed.
7. Redact addresses, cookies, and credentials before sharing. Keep the original
   local.

## Stretch

Repeat the exchange over IPv6 and add a column for what changed. Then explain which
part of your troubleshooting method was protocol-specific and which was general.

## Traps

> [!WARNING]
> A pcap with unrelated traffic is a haystack. A capture filter that is too broad
> makes the evidence harder to defend, not more complete.

> [!WARNING]
> Timing on a busy host includes scheduling noise. Take three captures and report
> a range rather than one number presented as a benchmark.

> [!WARNING]
> A client-side capture cannot prove what the server received. State the vantage
> point for every claim.
