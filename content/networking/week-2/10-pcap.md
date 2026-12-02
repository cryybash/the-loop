---
day: 10
title: Packet capture and analysis
minutes: 90
type: review
objective: Answer operational questions from other people's captures without a GUI.
build: >
  Work through five legal sample captures with `tshark` only, covering `io,stat`, retransmissions,
  HTTP object export, and `follow tcp stream`. Write a one-page account of what was slow and how you
  know.
done_when:
  - every claim in the writeup cites a filter or statistic you can re-run
  - you export an HTTP object and name the frame it came from
  - the page separates what the capture proves from what you inferred
sources:
  - title: Wireshark sample captures
    url: https://wiki.wireshark.org/SampleCaptures
    kind: practice
  - title: tcpdump and pcap-filter manuals
    url: https://www.tcpdump.org/manpages/pcap-filter.7.html
    kind: primary
  - title: Kurose & Ross — Wireshark labs
    url: https://gaia.cs.umass.edu/kurose_ross/interactive/
    kind: practice
---

## Why this matters

Someone hands you a pcap and asks why the checkout was slow. Scrolling is not analysis;
it is sampling your own attention. A handful of `tshark` queries — byte counts per
second, retransmissions, request-to-response gaps, a reassembled stream — turn the file
into a small number of checkable claims. The discipline of citing a filter for every
sentence is what makes the answer survive review.

## The idea

Treat a capture as a database with fields. `-Y` selects packets with a display filter,
`-T fields -e ...` projects columns, `-z` computes statistics, and `--export-objects`
pulls files out of the stream. The questions map onto those tools: how much and when
(`io,stat`), what went wrong at transport (`tcp.analysis.*`), what was said
(`follow,tcp`), and what was transferred (object export).

```bash
capinfos capture.pcap
tshark -r capture.pcap -q -z io,stat,1
tshark -r capture.pcap -Y 'tcp.analysis.retransmission' \
  -T fields -e frame.number -e ip.src -e tcp.seq -e tcp.len
tshark -r capture.pcap --export-objects http,objects/
tshark -r capture.pcap -q -z follow,tcp,ascii,0
```

Every result has a vantage point and a limit. A capture taken on the client proves what
the client sent and received; it cannot prove what the server processed. A capture with
a truncated snaplen proves headers and nothing about bodies. A capture with dropped
packets is a sample, and `capinfos` will tell you if it is one. Keep those limits in the
same paragraph as the finding, because the reader cannot recover them later.

## Build

Work in `~/lab/net/day10`. Use the public Wireshark sample captures; do not capture
traffic that is not yours.

1. Download five samples with different shapes: one HTTP, one with retransmissions, one
   with a reset or refusal, one DNS-heavy, one TLS. Record the source URL and SHA-256 of
   each in `sources.txt`.
2. Run `capinfos` on each. Note duration, packet count, and whether the capture reports
   drops or a snaplen shorter than the frames.
3. For the HTTP capture, use `-z io,stat,1` to find the busiest second. Then find the
   request and response frames in that second and write the frame numbers.
4. List retransmissions with the filter above. For each, decide from sequence numbers
   and timing whether it is a lost segment, a spurious retransmission, or out-of-order
   delivery. `tcp.analysis.out_of_order` is a different filter; use it.
5. Export the HTTP objects and match one exported file to its response frame with
   `-Y 'http.response'` and the `file_data` field. Write the frame number and byte count.
6. Reassemble one TCP stream with `follow,tcp,ascii,<n>` and identify the request that
   started it and the status code that ended it.
7. Write `analysis.md`, one page, with the question, five evidence lines (filter plus
   frame numbers), a "what this proves" section, and a "what I inferred" section. If a
   claim has no filter behind it, delete it.

## Stretch

Compute a request-to-first-response-byte timeline with `-T fields -e frame.number
-e frame.time_relative -e http.request.uri -e http.time` and sort it. Then find a
capture where `http.time` is absent and explain why the dissector could not pair the
request with a response — usually a missing response, a mid-stream capture, or a
different TCP connection.

## Traps

> [!WARNING]
> `-z io,stat,1` buckets start at the first packet, not at a wall-clock second. A "spike
> at 14:03:07" is really "the third second of the capture" unless you convert the
> timestamps.

> [!WARNING]
> A retransmission is not automatically a loss. Duplicate ACKs, spurious RTOs, and
> capture-point duplication all produce packets the dissector labels retransmission. Check
> the original frame and the ACK that prompted it before claiming packet loss.

> [!WARNING]
> Timestamps from different capture points are not synchronized. Comparing a client
> capture with a server capture to the millisecond requires a known clock source; without
> one, report ordering, not latency.
