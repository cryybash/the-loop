---
day: 5
title: UDP, TCP, handshake, ports
minutes: 90
type: build
objective: Read a connection's whole life from a capture, initial sequence numbers included.
build: >
  Drive a connection with `nc`, capture it with `tcpdump -S`, and label SYN, SYN-ACK, ACK, data,
  FIN, and both ISNs. Then explain TIME-WAIT against CLOSE-WAIT using your own socket table.
done_when:
  - all six flags of the handshake and teardown are identified in the capture
  - you can say why ISNs are randomised and what breaks when they are not
  - you can name which side holds TIME-WAIT and for how long
sources:
  - title: RFC 9293 — Transmission Control Protocol
    url: https://www.rfc-editor.org/rfc/rfc9293
    kind: primary
  - title: Kurose & Ross — Wireshark labs (TCP)
    url: https://gaia.cs.umass.edu/kurose_ross/interactive/
    kind: practice
---

## Why this matters

A port that is listening is not a port that is reachable, and a connection that is
established is not a request that succeeded. The socket table tells you which of those
you have, but only if you can map states back to packets. When a service "hangs", the
difference between a missing SYN-ACK, a half-closed connection, and an application that
never called `close()` is the whole diagnosis, and each one has a different owner.

## The idea

TCP adds four things to IP: ports that name a conversation, sequence numbers that order
bytes, acknowledgements that make delivery accountable, and flags that change state.
The three-way handshake synchronises both directions — SYN carries the client's initial
sequence number, SYN-ACK carries the server's plus an acknowledgement of the client's,
and the final ACK completes it. The SYN consumes one sequence number even though it
carries no data, which is why the first data byte is at ISN+1.

Teardown is two independent closes. Each side sends FIN, the peer ACKs it, and the
connection is only gone when both directions are done. The side that sends the last ACK
enters `TIME_WAIT` for twice the maximum segment lifetime — 60 seconds on Linux — so a
delayed duplicate cannot be mistaken for a new connection. The side that received the
first FIN and has not closed its own socket sits in `CLOSE_WAIT`. That state is almost
always an application bug, because the kernel has done its part and is waiting on code.

```bash
# terminal 1: listen, then close after one line
nc -l 9000
# terminal 2: capture with absolute sequence numbers
sudo tcpdump -i lo -n -S 'tcp port 9000' -w tcp.pcap
# terminal 3
printf 'hello\n' | nc 127.0.0.1 9000
# afterwards
ss -tan state time-wait '( sport = :9000 or dport = :9000 )'
```

ISNs are randomised for a reason (RFC 6528): predictable values let an off-path attacker
guess the four-tuple and inject data, and let old segments from a previous connection be
accepted by a new one. If you disable that randomisation for an experiment, the capture
becomes readable and the host becomes spoofable. `tcpdump` shows relative sequence
numbers by default, which is friendly for reading and useless for seeing the ISN — `-S`
is what makes the handshake legible.

## Build

Work in `~/lab/net/day05`. Everything here is on loopback; nothing leaves the host.

1. Start the listener and the capture in the order above, then connect and send one
   line. Stop the capture after the client exits.
2. Read it back with `tcpdump -r tcp.pcap -n -S -X`. Label SYN, SYN-ACK, ACK, the data
   segment, and both FINs with their ACKs. Write the six flag combinations and the two
   ISNs into `handshake.txt`.
3. For each packet, write `seq`, `ack`, and the payload length. Confirm that the ACK
   number equals the peer's next expected sequence number, and that the SYN's
   sequence number is the first data byte minus one.
4. Run `ss -tan` immediately after the client exits and find the `TIME_WAIT` entry.
   Note which local port holds it and confirm it is the side that sent the final ACK.
5. Time how long the entry takes to disappear, then compare it with
   `sysctl net.ipv4.tcp_fin_timeout` and explain why they are different numbers.
6. Now make a `CLOSE_WAIT`: write a five-line server that accepts a connection and
   never closes it. Connect, let the client close, and watch `ss -tan` show
   `CLOSE_WAIT` on the server side. That entry persists until the process exits or
   calls `close()`.
7. Write `states.md`: one line per state you observed, what packet caused it, and which
   side is responsible for leaving it.

## Stretch

Build a half-open connection with Scapy: send a SYN with a chosen source port, receive
the SYN-ACK, and never send the ACK. Watch the server's accept queue with `ss -ltn`
and see how long the embryonic connection survives. Then explain why SYN floods are
cheap for the attacker and what SYN cookies change about the cost.

## Traps

> [!WARNING]
> `tcpdump` prints relative sequence numbers unless you pass `-S`. The first data byte
> will look like sequence 1 in both directions, hiding the ISN and making a
> retransmission look like a brand-new stream. Check the flags before you trust the
> numbers.

> [!WARNING]
> `TIME_WAIT` is not a leak. It is bounded, it is on the side that closed actively, and
> it protects the next connection from stale segments. Exhausting ephemeral ports is a
> different problem — look at the port range and the connection rate, not at the state
> itself.

> [!WARNING]
> A reset is an answer. `RST` means a host or middlebox actively refused the connection;
> a timeout means nothing came back at all. Treating both as "connection failed" sends
> you looking for a firewall when the real cause is no listener or an ACL reject.
