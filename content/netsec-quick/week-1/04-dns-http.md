---
day: 4
title: Application anomalies in name and request
minutes: 75
type: build
objective: Find one DNS anomaly and one HTTP anomaly in a capture, and name the observation that would disprove each.
done_when:
  - "`app/04-findings.md` gives one DNS pattern with its numbers — queries per minute, mean label length, unique-name ratio — and one HTTP pattern with the field values that show it"
  - each finding has a benign explanation written next to it and the measurement that would rule that explanation out
  - a benign burst in the capture is recorded as the false-positive case, with either the value that separates it or the sentence saying your indicator cannot
sources:
  - title: RFC 1035 — Domain names, implementation and specification
    url: https://www.rfc-editor.org/rfc/rfc1035.html
    kind: primary
  - title: RFC 9110 — HTTP semantics
    url: https://www.rfc-editor.org/rfc/rfc9110.html
    kind: primary
  - title: malware-traffic-analysis.net — public exercise captures
    url: https://www.malware-traffic-analysis.net/
    kind: practice
---

## Why this matters

Name resolution and web requests are the two protocols an intruder gets for free:
every network allows them, almost nothing inspects them, and their payload is
either encrypted or three bytes long. That is why command-and-control hides in a
subdomain or a header. The signal is the shape of the traffic, and shape is
something you can measure.

## The idea

DNS is a matched pair: a query with an ID and a response carrying the same ID.
RFC 1035 fixes the header, question, and record types, which means every DNS
conversation is comparable across captures. Anomalies live in the distribution —
a host asking for 900 unique names under one parent in a minute, labels of 55
characters, a record type the host never otherwise uses (`NULL`), responses far
larger than requests, TTLs of zero that rotate the answer every time.

HTTP anomalies are about consistency between what a request claims and what it
is. A `Host` header that does not match the destination, a method the asset never
uses, a `User-Agent` that contradicts the operating system, an absolute URI where
a path belongs, a `POST` to a bare IP. RFC 9110 defines the semantics; a mismatch
against that semantics is a cheap hypothesis, not a verdict.

```bash
tshark -r f.pcap -Y "dns.flags.response==0" -T fields -e dns.qry.name \
  | sort | uniq -c | sort -rn | head -20
```

Count first, look second. One weird name tells you nothing; a rate tells you
whether the behaviour is a person, a program, or a loop.

## Build

1. Take a capture you may analyse and record its source. Establish a baseline:
   top ten query names, record-type mix, and queries per source per minute.
2. Pick the busiest DNS source and compute three numbers: total queries, distinct
   names, and distinct names sharing one parent domain. The ratio is the finding.
3. Measure label length with a one-liner over the same extraction, and pair a
   sample of queries to responses with `-e dns.id -e dns.a` to see the answer size.
4. Write the candidate finding, then the benign story that fits it: a CDN
   generating per-request names, an antivirus lookup service, a telemetry endpoint
   with rotating hosts. State the number that would separate the two.
5. For HTTP, list method, `Host`, URI, and `User-Agent` for every request
   (`-e http.request.method -e http.host -e http.request.uri -e http.user_agent`).
   Find one request whose fields contradict each other or the asset's role.
6. Record one benign burst as the false-positive case. If your indicator fires on
   it and no measurement separates it, say so — that is a real result, and the
   reason tunnelling detection needs more than one feature.
7. Write `app/04-findings.md`: finding, numbers, benign story, discriminator,
   verdict, and what the capture cannot show, such as the inside of a TLS session.

## Stretch

Stand up a local resolver in a container and generate 200 lookups with random
subdomains under a name you control. Run your indicators on that capture and on
the benign one; tuning on traffic you generated shows where it breaks.

## Traps

> [!WARNING]
> The query name and its answer are different frames. Counting `dns.qry.name`
> gives you questions, not resolutions, and a host that asks and never resolves is
> a different story from one that resolves to a fast-flux set. Pair by `dns.id`.

> [!WARNING]
> DNS over HTTPS and DNS over TLS look like ordinary web or TLS traffic, and
> HTTP/2 frames do not dissect as `http` in older Wireshark builds. A quiet port
> 53 is not a quiet resolver.
