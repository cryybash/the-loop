---
day: 4
title: TCP and UDP
minutes: 90
type: build
objective: Watch a TCP connection open and close, then contrast it with one UDP exchange.
cold_open: 1
done_when:
  - "`net/tcp.md` shows the three-way handshake, the ESTABLISHED state, and the close states"
  - "the socket table shows the local port, remote port, and queue counters for your connection"
  - "the UDP exchange shows no handshake and no delivery guarantee in the capture"
sources:
  - title: RFC 9293 — Transmission Control Protocol
    url: https://www.rfc-editor.org/rfc/rfc9293.html
    kind: primary
  - title: RFC 768 — User Datagram Protocol
    url: https://www.rfc-editor.org/rfc/rfc768.html
    kind: primary
  - title: man7 — tcp(7)
    url: https://man7.org/linux/man-pages/man7/tcp.7.html
    kind: practice
---

## Why this matters

A refused connection, a hanging connection, and a slow connection are three
different failures. TCP tells you which one you have if you read the states and
counters: `SYN-SENT` with no reply is a filter or a dead host, `ESTABLISHED` with a
full receive queue is an application that is not reading, and repeated
retransmits are loss. UDP tells you almost nothing, which is the point and the
problem.

## The idea

TCP opens with SYN, SYN-ACK, ACK. It numbers bytes with sequence numbers and
acknowledges them, so it can retransmit and reorder. It closes with FIN/ACK in both
directions, then holds the final state in `TIME_WAIT` long enough to absorb late
segments. UDP has a source port, a destination port, a length, and a checksum. No
handshake, no retransmission, no ordering.

```bash
ss -tan                      # TCP sockets and states
ss -tan state established
ss -ti                       # timers, retransmits, congestion window
nc -l 127.0.0.1 9000         # a TCP listener
nc -u -l 127.0.0.1 9001      # a UDP listener
```

`Listen` means a socket is waiting. `Established` means both sides have agreed on
sequence numbers. `TIME_WAIT` is normal after an active close; a large count can
mean many short-lived connections, not necessarily a bug.

## Build

1. Start `nc -l 127.0.0.1 9000` in one terminal. In another, connect with
   `nc 127.0.0.1 9000`.
2. Run `ss -tan '( sport = :9000 or dport = :9000 )'` and record the states before
   and after you type a line.
3. Capture the handshake and close:
   `sudo tcpdump -i lo -nn -S 'tcp port 9000' -w net/tcp.pcap`.
   Read it with `tcpdump -nn -r net/tcp.pcap` and identify SYN, SYN-ACK, ACK, FIN.
4. Send one UDP datagram with `nc -u 127.0.0.1 9001`, capture it, and record what
   is missing compared with TCP.
5. Write `net/tcp.md` with the state names, the flag sequence, and one sentence
   per state explaining what the kernel is waiting for.
6. Fill the receive queue: connect to a listener that never reads, send more than
   the buffer, and watch `Recv-Q` with `ss -tn`. Record what the sender experiences.

Use loopback and ports you chose. Do not point the flood at a service you do not
own; the queue test is local and bounded.

## Stretch

Run `ss -ti` during a large local transfer and read `retrans`, `cwnd`, and `rtt`.
Explain which counter would move first on a lossy link and which would move on a
congested one.

## Traps

> [!WARNING]
> `TIME_WAIT` is not a leak. It protects the next connection from late segments.
> Tuning it away to make a socket count look smaller can create worse bugs.

> [!WARNING]
> `Recv-Q` on a listening socket means pending connections, not unread bytes.
> Read the state before you interpret the number.

> [!WARNING]
> UDP "sent" means the kernel accepted the datagram, not that the peer received
> it. An application that needs delivery has to build it.
