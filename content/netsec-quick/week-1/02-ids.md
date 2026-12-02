---
day: 2
title: Signatures, anomalies, placement
minutes: 75
type: build
objective: Decide what a sensor can prove, then test three candidate signatures against one capture.
done_when:
  - "`ids/signatures.md` gives three predicates with expected and actual match counts from the same pcap, plus the frame that proves a hit"
  - "`ids/placement.md` marks one sensor position blind for one behaviour, with the specific reason it cannot see it"
  - one candidate signature also matches benign traffic in the capture, and the narrowed version plus both counts are recorded
sources:
  - title: NIST SP 800-94 — Guide to Intrusion Detection and Prevention Systems
    url: https://csrc.nist.gov/pubs/sp/800/94/final
    kind: primary
  - title: Suricata docs — rules introduction
    url: https://docs.suricata.io/en/latest/rules/intro.html
    kind: primary
  - title: malware-traffic-analysis.net — public exercise captures
    url: https://www.malware-traffic-analysis.net/
    kind: practice
---

## Why this matters

A sensor is a witness with a viewpoint, not a camera on the world. When you say
"the IDS saw nothing", you have described one link, one direction, one reassembly
policy, and one rule set. Triage decisions and incident reports inherit that
limitation, and the analyst who states it plainly writes the conclusions that
survive review.

## The idea

Two ways to judge traffic. A **signature** is a predicate over observed fields:
five failed logins a minute, an obsolete TLS version, a DNS label of 60 base32
characters. An **anomaly** detector models normal and flags deviation: this host
never talked to that ASN, this flow's byte ratio is inverted. Both produce the
same claim — "this traffic matches X" — and neither produces "this is malicious".

What matters is the base rate. If one connection in a hundred thousand is
malicious and your rule has a 0.1% false-positive rate, every true hit arrives
with about a hundred false ones. That arithmetic, not rule quality, is why alert
queues drown, and why a quieter rule with a far lower FP rate often wins.

Placement decides which predicates are even computable:

- A **SPAN port** mirrors a switch port or VLAN. Cheap, but it drops under
  oversubscription and often shows one direction if the mirror is misconfigured.
- A **network TAP** sees the full duplex link, including frames the switch would
  not forward to you, at the cost of hardware.
- An **inline IPS** can drop, so it can break production and joins the
  availability path.
- A **host agent** sees process, user, and file context but not the network.

## Build

1. Pick one capture you may analyse: your own, a Wireshark sample, or a
   malware-traffic-analysis exercise. Record source and hash in `ids/00-source.md`.
2. Measure the baseline first: connections, top five talkers by bytes, protocol
   mix. Without a baseline your rule is a guess.
3. Write three candidate signatures as `tshark` predicates, each with a
   threshold: one port/protocol fact, one payload string, one behavioural count —
   say, distinct DNS names per source per minute.
4. Run each with `-Y`, count the hits, capture one frame number, and record
   expected and actual counts in `ids/signatures.md`.
5. For each, write the benign story that would also match and find it in the
   capture: a CDN, a backup job, a scanner you ran. Narrow until the benign case
   drops out, and keep both counts.
6. Build `ids/placement.md`: four rows for the positions above, three columns for
   TLS command-and-control with encrypted client hello, east-west SMB, and DNS
   tunnelling. Mark each cell visible, partial, or blind, with the reason.
7. Finish with three sentences: which behaviour your position cannot detect, what
   would be needed instead, and what you tell the commander who asks "did we see it?".

## Stretch

Take your noisiest signature and add a second threshold that halves the false
positives while missing one true case. Table both versions with counts, then
write the message you would send the rule's owner arguing for one of them.

## Traps

> [!WARNING]
> "No alert" is not "no activity". Asymmetric routing sends one direction past the
> sensor, NIC offload hands you packets with bad checksums, and an IPS that
> reassembles differently from the endpoint misses what it accepted.

> [!WARNING]
> A count without a window is meaningless. A hundred distinct DNS names is a
> normal browser minute and an alarm in ten seconds. Write threshold and interval
> together, always.
