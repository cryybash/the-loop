---
day: 20
title: Packet analysis at scale
minutes: 90
type: build
objective: Answer one timing question with tshark fields, not by scrolling packets.
build: >-
  Capture a slow request, extract frame time, IP, TCP flags, and HTTP status with tshark, and
  compute the gap between the request and the first response byte.
done_when:
  - the field extraction command is reproducible
  - the timing claim is backed by frame numbers
  - a retransmission or reset is either found or ruled out with a filter
sources:
  - title: Wireshark User's Guide
    url: https://www.wireshark.org/docs/wsug_html_chunked/
    kind: primary
  - title: man7 — Linux man pages
    url: https://man7.org/linux/man-pages/
    kind: primary
  - title: RFC 9293 — TCP
    url: https://www.rfc-editor.org/rfc/rfc9293.html
    kind: primary
---

## Why this matters

"The request took two seconds" is a symptom. The useful version names two frames and a
delta: request at frame 812, first response byte at frame 846, 1.94 seconds apart, with
no retransmission in between. That claim can be checked, argued with, and fixed. Building
it from fields instead of memory is the difference between an analysis and an anecdote.

## The idea

`tshark` projects fields, and a projection is a query you can re-run. Ask for frame
number, relative time, addresses, flags, and the application status in one pass, then do
the arithmetic in `awk` or a spreadsheet. The frame numbers make the result auditable;
the field names make it reproducible.

```bash
tshark -r slow.pcap -Y 'http.request or http.response' \
  -T fields -e frame.number -e frame.time_relative -e ip.src -e ip.dst \
  -e tcp.flags.str -e http.request.uri -e http.response.code
tshark -r slow.pcap -Y 'tcp.analysis.retransmission' \
  -T fields -e frame.number -e ip.src -e tcp.seq -e tcp.len
tshark -r slow.pcap -Y 'tcp.flags.reset == 1' -T fields -e frame.number
```

Two details decide whether the number is right. `frame.time_relative` is measured from the
first frame in the file, not from the request, so the gap is a subtraction of two rows.
And "first response byte" means the first frame carrying response data, which may be a
bare ACK, a TLS record, or an HTTP header — decide which you mean before you compute.
`tcp.analysis` fields are derived by the dissector from sequence numbers and timing;
they are a shortcut, not a substitute for checking the sequence numbers yourself.

Ruling a cause out is as valuable as finding one. If a retransmission filter returns
nothing and the reset filter returns nothing, the delay is above or below TCP: a slow
application, a stalled proxy, or a queue. Saying "no transport anomaly" is a real result.

## Build

Work in `~/lab/net/day20`. You need an HTTP server you control and a way to make it
slow.

1. Start a small HTTP server on port 8080 and confirm a normal request is fast. Capture
   it with `tcpdump -i lo -s 0 -w fast.pcap 'tcp port 8080'`.
2. Add a two-second delay on the server's egress with
   `tc qdisc add dev lo root netem delay 2000ms` (or make the handler sleep). Capture a
   new request to `slow.pcap`. Remove the qdisc afterwards.
3. Extract request and response rows with the first command above. Identify the request
   frame, the first response frame, and the status code.
4. Compute the gap with `awk` on the two `frame.time_relative` values. Write the result
   with three significant figures and name both frames.
5. Run the retransmission and reset filters. If either returns rows, decide whether they
   explain the gap or are unrelated. If neither returns rows, state that explicitly.
6. Add a second control capture with no induced delay and compute the same gap. The
   contrast is your evidence that the delay, not the client, is responsible.
7. Write `timing.md`: the question, the command, the frame numbers, the delta, the
   transport checks, and one sentence on what the capture cannot tell you — for example,
   whether the server was slow to compute or slow to send.

## Stretch

Produce a table of the ten slowest request-response pairs in a capture of your own
traffic, using `-T fields` plus `sort`. Then add a column for the number of retransmissions
in each interval and see whether the slow pairs cluster with transport loss or not.

## Traps

> [!WARNING]
> `frame.time_relative` is anchored at the first packet in the file, which may be long
> before the request. Subtracting raw values without looking at the request's own
> timestamp produces a correct delta only by accident.

> [!WARNING]
> `http.time` exists only when the dissector can pair a request with a response in the
> same capture. A response that arrived before the capture started, or on another TCP
> connection, leaves the field empty — not zero.

> [!WARNING]
> `-e tcp.flags` prints a number; `-e tcp.flags.str` prints the readable flags. Comparing
> a numeric field to `"SA"` silently matches nothing, and an empty column is easy to
> misread as "no packets".
