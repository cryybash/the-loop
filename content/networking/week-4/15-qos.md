---
day: 15
title: QoS and queueing
minutes: 90
type: build
objective: Show how a queue changes latency and throughput under load.
build: >-
  Use tc on a veth pair to add a rate limit and a delay, measure with ping and iperf3 or a local
  transfer, then remove the qdisc and compare.
done_when:
  - qdisc show reports the rate and delay you added
  - the measured latency or throughput changes in the direction you predicted
  - removing the qdisc restores the baseline
sources:
  - title: Kernel documentation — networking
    url: https://www.kernel.org/doc/html/latest/networking/
    kind: primary
  - title: man7 — Linux man pages
    url: https://man7.org/linux/man-pages/
    kind: primary
  - title: Cloudflare Learning Center — networking
    url: https://www.cloudflare.com/learning/
    kind: practice
---

## Why this matters

"Fast" is two numbers, and they fail independently. A link can deliver 900 Mbit/s and
still make a video call unusable, because the queue in front of it is full and every
packet waits behind a bulk transfer. `tc` is how you reproduce that on one machine and
see which number moved. Once you have watched latency climb while throughput stayed
flat, bufferbloat stops being a word from a blog post.

## The idea

Every interface has a queueing discipline on its egress path. The default is a simple
FIFO-like qdisc; modern distros often use `fq_codel`, which is why a fresh link behaves
better than a saturated one with the same hardware. `netem` adds delay, jitter, loss, or
reordering. `tbf` is a token bucket: it permits a rate, allows a burst, and delays or
drops the rest. Whatever the qdisc, the queue holds packets and the delay they experience
is `backlog / drain rate` — capacity is not the same thing as latency.

```bash
tc qdisc add dev v0 root netem delay 50ms
tc qdisc replace dev v0 root tbf rate 10mbit burst 32kbit latency 400ms
tc -s qdisc show dev v0
ping -c 20 10.40.0.2
iperf3 -c 10.40.0.2 -t 5
```

Two facts save you hours. First, qdiscs are egress-only: to shape traffic entering an
interface you need an `ifb` device or a policer, because by the time the kernel can queue
the packet it has already arrived. Second, a delay applied to one side affects the
round trip even though only one direction is delayed, because the reply waits in that
queue. Predict which direction you are shaping before you measure.

## Build

Work in `~/lab/net/day15`. Two namespaces, `a` and `b`, over a veth pair.

1. Create the pair with `10.40.0.1/24` and `10.40.0.2/24`. Confirm `ping` and a small
   transfer work with no qdisc configured.
2. Record the baseline: `ping -c 20 10.40.0.2` and, if available, `iperf3 -c
   10.40.0.2 -t 5`. Save the RTT and the throughput with units.
3. Add 50 ms of delay on `a`'s egress: `tc qdisc add dev v0 root netem delay 50ms`.
   Run `tc qdisc show dev v0` and confirm the configured value. Predict the new RTT
   before you ping, then measure it.
4. Replace the qdisc with a token bucket: `tc qdisc replace dev v0 root tbf rate 10mbit
   burst 32kbit latency 400ms`. Measure throughput again. Compare with the baseline and
   with the configured rate, and explain the gap if there is one.
5. While the rate limit is active, run `ping` concurrently with the bulk transfer.
   Record the latency under load. This is the number users feel; the throughput number
   is the one they ask about.
6. Remove the qdisc with `tc qdisc del dev v0 root` and repeat both measurements.
   Confirm the baseline is restored, not just "better".
7. Write `qos.md` with a table: configuration, RTT, throughput, and latency under load.
   Add one sentence per row on which qdisc decision produced the change.

## Stretch

Replace the single tbf with an `htb` root and two classes — one rate-limited to 2 Mbit
and one to 8 — and use `tc filter` to place traffic on each by port. Send both flows at
once and show that one class stays responsive while the other saturates. Then explain
why this only works if the classification happens before the queue, not after it.

## Traps

> [!WARNING]
> Egress only. Applying `netem` on the receiving interface shapes the replies, not the
> requests, and `tc qdisc show` on an interface that only receives will look configured
> while measuring nothing. Check the direction with a capture before trusting a number.

> [!WARNING]
> A token bucket with a burst smaller than a few packets throttles far below the
> configured rate. `burst 32kbit` is not 32 kilobytes; read the unit. If throughput is
> an order of magnitude low, fix the burst before blaming the link.

> [!WARNING]
> veth interfaces report enormous speeds and support segmentation offload, so a
> "gigabit" measurement over veth may be measuring memory bandwidth. Disable offloads
> for the experiment (`ethtool -K v0 tso off gso off gro off`) or state that the number
> is relative.
