---
day: 7
title: The capture lab
minutes: 90
type: build
objective: Capture one exchange, reduce it with filters, and prove where time went.
cold_open: 2
done_when:
  - "`net/capture.pcap` contains only the exchange you chose, with a filter you can state"
  - "`net/capture.md` lists the five packets that define the exchange and their timestamps"
  - "one retransmission, reset, or DNS delay is named with packet numbers, or its absence is shown"
sources:
  - title: man7 — tcpdump(8)
    url: https://man7.org/linux/man-pages/man8/tcpdump.8.html
    kind: primary
  - title: Wireshark — display filter reference
    url: https://www.wireshark.org/docs/dfref/
    kind: primary
  - title: Wireshark — following TCP streams
    url: https://www.wireshark.org/docs/wsug_html_chunked/ChAdvFollowStreamSection.html
    kind: practice
---

## Why this matters

A capture is the only evidence that shows what actually crossed the wire. Logs
show what a process thought happened; metrics show aggregates. When the two
disagree, the pcap decides. The skill is not "start Wireshark"; it is choosing a
filter narrow enough to answer one question and small enough to keep.

## The idea

Capture filters (BPF) run in the kernel and decide what is recorded. Display
filters run after capture and decide what is shown. Use capture filters to bound
the data and display filters to investigate. `tcpdump` is the reliable text tool;
`tshark` gives you fields for scripting.

```bash
sudo tcpdump -i any -nn -s 0 -w net/capture.pcap 'host 127.0.0.1 and tcp port 8080'
tshark -r net/capture.pcap -Y 'tcp.flags.syn == 1'
tshark -r net/capture.pcap -T fields -e frame.number -e frame.time_relative -e ip.src -e tcp.flags.str
tcpdump -nn -r net/capture.pcap -A 'tcp port 8080'
```

`-s 0` keeps the full packet. `-w` writes binary; read it with a reader, not with
`cat`. Timestamps are relative to the first packet by default in Wireshark, which
is what you want for "where did the time go".

## Build

1. Start a local server and capture a single `curl` to it:
   `sudo tcpdump -i lo -nn -s 0 -w net/capture.pcap 'tcp port 8080'`.
2. Fetch `/` once. Stop the capture with Ctrl-C.
3. Use `tshark` or `tcpdump` to list packet numbers and relative times. Identify
   SYN, SYN-ACK, ACK, GET, and the response.
4. Write `net/capture.md` with a table: packet number, relative time, source and
   destination, flags, and what it means. Include the total time from SYN to the
   last byte.
5. Cause one failure: stop the server and fetch again. Capture the RST or the
   connection refusal and add it to the report with packet numbers.
6. Add one DNS query to the capture (resolve a name first) and mark where name
   resolution sits relative to the TCP connection. If DNS was cached, say so and
   show the absence.

Keep the pcap under a few megabytes. A capture that contains unrelated traffic is
not evidence; it is a haystack.

## Stretch

Use `tshark -q -z follow,tcp,ascii,0` to reconstruct the stream. Compare the
reconstructed request with what `curl -v` printed. Explain why TLS traffic would
not be readable this way.

## Traps

> [!WARNING]
> `tcpdump` drops packets when the buffer or disk cannot keep up. The capture
> reports "packets dropped by kernel"; a missing packet may be a capture artifact,
> not network loss.

> [!WARNING]
> Capturing on `any` can duplicate packets or change link-layer headers. For
> timing and MAC questions, capture on the specific interface.

> [!WARNING]
> A pcap can contain credentials, cookies, and personal data. Keep it local, do not
> commit it, and delete it when the writeup is done.
