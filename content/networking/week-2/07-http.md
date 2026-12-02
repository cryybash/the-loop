---
day: 7
title: HTTP/1.1 and HTTP/2 on the wire
minutes: 75
type: build
objective: Explain HTTP/1.1 and HTTP/2 by diffing their bytes, not their documentation.
build: >
  Fetch one URL with `curl -v --http1.1` and then `--http2`, capturing both, and dissect them
  with `tshark -Y http` and `-Y http2`. Then explain HPACK and why pipelining died.
done_when:
  - both captures open and you can point at request line, headers, and framing
  - you can name two things HTTP/2 changed and one it did not
  - you can explain why head-of-line blocking moved instead of disappearing
sources:
  - title: RFC 9112 — HTTP/1.1 message syntax and routing
    url: https://www.rfc-editor.org/rfc/rfc9112
    kind: primary
  - title: RFC 7541 — HPACK header compression
    url: https://www.rfc-editor.org/rfc/rfc7541
    kind: primary
  - title: High Performance Browser Networking — HTTP/2
    url: https://hpbn.co/
    kind: primary
---

## Why this matters

"Upgrade to HTTP/2, it's faster" is a claim about multiplexing, header size, and one TCP
connection. Sometimes it is false: a single large download, or a path with packet loss,
can behave no better or worse. The only way to argue about it is to look at the bytes.
Once you can see a request line, a HEADERS frame, and a stream ID, performance
conversations stop being about marketing and start being about framing.

## The idea

HTTP/1.1 is a text protocol on a byte stream. A request is a request line, headers, a
blank line, and a body whose end is defined by `Content-Length` or `Transfer-Encoding:
chunked`. Connection reuse works, but responses must come back in request order. Pipelining
sent several requests without waiting and was killed by middleboxes that reordered or
buffered them, plus the fact that one slow response blocks every later one — head-of-line
blocking at the HTTP layer.

HTTP/2 keeps the semantics and replaces the syntax. Everything is a binary frame with a
type, flags, a stream identifier, and a length. One TCP connection carries many
independent streams, so a slow response blocks only its own stream. Headers are
compressed with HPACK: a static table of common headers, a dynamic table built from
what has already been sent, and Huffman coding for the rest. That is why the second
request on a connection is dramatically smaller than the first.

```bash
curl -sv --http1.1 https://example.com/ -o /dev/null 2> h1.txt
curl -sv --http2   https://example.com/ -o /dev/null 2> h2.txt
sudo tcpdump -i any -s 0 -w http.pcap 'tcp port 443'
tshark -r http.pcap -Y http  -T fields -e http.request.method -e http.request.uri
tshark -r http.pcap -Y http2 -T fields -e http2.streamid -e http2.headers.header
```

Two things did not change. TLS still protects the bytes, and TCP still delivers one
ordered stream. That last point is the catch: HTTP/2 removes application-level
head-of-line blocking and leaves it at the transport. One lost TCP segment stalls every
stream on the connection until it is retransmitted. This is precisely what QUIC
addresses, and why "HTTP/2 fixed head-of-line blocking" is only half true.

## Build

Work in `~/lab/net/day07`. Use a host you are allowed to fetch from.

1. Start a local plain-HTTP server on port 8080 for the readable case:
   `python -m http.server 8080`. Fetch it with `curl -v --http1.1 http://127.0.0.1:8080/`
   and capture loopback with `tcpdump -i lo -s 0 -w h1.pcap 'tcp port 8080'`.
2. In the capture, find the request line, each header, the blank line, and the body.
   Note the exact bytes of `\r\n` and how the response body length is determined.
3. Fetch the same URL with `curl -v --http2` against a host that speaks it, capturing
   port 443. Confirm from `-v` that HTTP/2 was actually negotiated over ALPN rather than
   silently falling back.
4. Dissect the second capture with `tshark -Y http2 -V`. Identify the preface, the
   SETTINGS exchange, a HEADERS frame, a DATA frame, and the stream ID that ties them
   together. Record the first request's header block size and the second's.
5. Point at the HPACK evidence: the dynamic table insertions and the indexed header
   fields on the second request. Explain in one paragraph why the same header costs
   fewer bytes the second time.
6. Write `http-notes.md` with a table: request line versus HEADERS frame, header bytes
   versus HPACK block, connection reuse versus streams, and the one place both still
   block.
7. Add a deliberate slow response — a tiny server that sleeps five seconds on `/slow` —
   and request `/slow` and `/fast` on the same HTTP/1.1 connection. Observe the ordering
   constraint. Then explain what HTTP/2 would change and what it would not.

## Stretch

Run `h2load` or `nghttp -nv` against a local HTTP/2 server and watch stream IDs and
window updates. Then add 1% packet loss with `tc netem` and compare completion times for
many small requests over one h2 connection versus several h1 connections. The result is
the transport head-of-line problem in numbers.

## Traps

> [!WARNING]
> `curl --http2` falls back to HTTP/1.1 if the server does not offer h2 in ALPN, and the
> fetch still succeeds. If you do not check the `-v` line that names the protocol, you
> will "analyse HTTP/2" by looking at HTTP/1.1 text.

> [!WARNING]
> `curl -v` prints curl's reconstruction of the exchange, not the bytes on the wire.
> Header order and casing can differ from what the peer sent, and HTTP/2 lowercases
> everything. For byte-level claims, use the pcap.

> [!WARNING]
> `tshark` does not decode HTTP/2 on a non-standard port by default. Capturing a local
> server on 8080 and filtering `http2` yields nothing until you add
> `-d tcp.port==8080,http2`. An empty result is a decode setting, not a protocol
> problem.
