---
day: 1
title: Packets are nested decisions
minutes: 75
type: build
objective: Read a capture as nested headers and pin one behaviour to a filter you can rerun.
done_when:
  - "`wire/filters.txt` holds eight display filters, each with a one-line note on what it selects and what it cannot"
  - "`wire/01-packets.md` annotates one request/response stream with frame numbers and the field that proves each claim"
  - an over-broad filter (`http`, `tcp`) returns frames your narrow filter does not, and both counts are recorded with the reason for the false inclusion
sources:
  - title: Wireshark User's Guide — capture and filtering
    url: https://www.wireshark.org/docs/wsug_html_chunked/
    kind: primary
  - title: tshark manual page — field extraction and statistics
    url: https://www.wireshark.org/docs/man-pages/tshark.html
    kind: primary
  - title: Wireshark wiki — sample captures
    url: https://wiki.wireshark.org/SampleCaptures
    kind: practice
---

## Why this matters

An alert says "suspicious traffic"; a packet says what happened. The distance
between those sentences is your filter set. Most disagreements in a SOC are not
about judgement but about which predicate each person actually ran, and a filter
you cannot rerun is an opinion with a timestamp.

## The idea

Each layer adds a header and hands the result down. Ethernet picks the next hop,
IP picks the host, TCP picks the program and the delivery contract, the
application decides what the bytes mean. Every field in that stack can be named
in a filter, and a filter is a boolean expression over those names.

```bash
tshark -r sample.pcap -Y "tcp.flags.syn==1 && tcp.flags.ack==0" \
  -T fields -e frame.number -e ip.src -e tcp.dstport
```

`-Y` is a **display filter**: it selects from what was captured. A capture filter
(`-f`, BPF) decides what gets written, and nothing brings back what it dropped. If
the capture filter excluded the DNS lookup, your story of the failed connection
is missing its first act.

`tcp.stream` indexes each connection, so `tcp.stream eq 3` is a reusable handle
for the whole exchange. `tcp.analysis.*` fields are Wireshark's inference, not
bytes on the wire: label them as inference.

## Build

1. Capture something you own: `python3 -m http.server 8080 --bind 127.0.0.1`,
   `sudo tcpdump -i lo -s 0 -w wire/own.pcap 'tcp port 8080'`, then
   `curl -s http://127.0.0.1:8080/`. No root? Use a container with `NET_RAW` or a
   public sample capture, and say which.
2. Ask what the file is before reading it: `capinfos -M wire/own.pcap`. Note
   packets, duration, start time in UTC, and one question it cannot answer.
3. Get the shape with `tshark -r wire/own.pcap -q -z io,phs`, then `-z conv,tcp`.
4. Isolate the busiest stream: `-Y "tcp.stream eq 0" -V`. Find where the request
   starts and where the response starts, by frame number.
5. Extract instead of squinting: `-T fields -e frame.number -e ip.src -e tcp.srcport
   -e ip.dst -e tcp.dstport -e tcp.len`.
6. Write `wire/filters.txt`: eight commented filters — one host, one port, one
   stream, one flag combination, one payload match, one time window
   (`frame.time_relative`), one error (`tcp.analysis.retransmission`), one
   deliberately too broad.
7. For the broad one, record the false inclusion — count, frame, reason — then
   narrow it and keep both lines.
8. Write `wire/01-packets.md`: layer, field, value, and the decision it proves —
   MAC, IP, port, flags, payload length — each quoted by frame number.

## Stretch

Capture the same request twice, once with `-f 'tcp port 8080'` and once with no
capture filter. Diff the frame counts, then repeat the request against a hostname
instead of `127.0.0.1` and find the DNS frames the port filter lost. Write two
sentences on which question each file can still answer.

## Traps

> [!WARNING]
> `http` matches only frames Wireshark dissected as HTTP, and it guesses from port
> numbers. HTTP on 8081 appears as `tcp`, so "no `http` frames" is not "no HTTP".
> Say which ports you actually examined.

> [!WARNING]
> A snaplen (`-s 96`) truncates payloads. Length reasoning and
> `--export-objects` then fail quietly: frames exist, the object is short, the
> hash matches nothing. Check `frame.cap_len < frame.len` first.
