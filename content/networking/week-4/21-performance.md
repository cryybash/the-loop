---
day: 21
title: Network performance and bufferbloat
minutes: 90
type: build
objective: Measure RTT, throughput, and latency under load, then name the bottleneck.
build: >-
  Measure baseline RTT and throughput on a lab link, saturate it, measure latency again, and
  identify whether the bottleneck is the link, the queue, or the endpoint.
done_when:
  - baseline and loaded measurements are recorded with units
  - the report separates bandwidth from latency
  - the proposed fix is tested or explicitly left untested with a reason
sources:
  - title: Kernel documentation — networking
    url: https://www.kernel.org/doc/html/latest/networking/
    kind: primary
  - title: Beej's Guide to Network Programming
    url: https://beej.us/guide/bgnet/
    kind: practice
  - title: Cloudflare Learning Center — networking
    url: https://www.cloudflare.com/learning/
    kind: practice
---

## Why this matters

Users report "the network is slow" and mean at least three different things: a large
transfer is slow, every request takes a long time to start, or everything is fine until
someone runs a backup. Each has a different owner and a different fix. Measuring
bandwidth and latency separately, then repeating under load, is how you tell them apart
before changing a config.

## The idea

Bandwidth is capacity; latency is delay; throughput is what a particular flow achieves
given both. A TCP sender can only have `window` bytes in flight, so throughput is
bounded by `window / RTT`. On a long path, a single stream can leave a fast link idle —
the bandwidth-delay product is larger than the window — and that is a property of the
flow, not the link.

Queues turn bandwidth problems into latency problems. When arrivals exceed the drain
rate, packets wait, and the wait is `backlog / rate`. A deep buffer absorbs bursts and
then adds hundreds of milliseconds to every packet, which is bufferbloat. The fix is
usually an AQM such as `fq_codel` or a smaller queue, not more bandwidth.

```bash
ping -c 20 10.60.0.2
iperf3 -c 10.60.0.2 -t 10
ping -i 0.2 -c 50 10.60.0.2        # while iperf3 is running
ss -ti dst 10.60.0.2
tc -s qdisc show dev v0
```

The endpoint is the third suspect. A TLS handshake that takes 300 ms of CPU, a disk that
cannot feed the socket, or a single-threaded server all look like network delay from the
client. `ss -ti` shows the sender's congestion window, RTT estimate, and retransmissions;
if the window is small and there are no retransmits, the network is not the limit.

## Build

Work in `~/lab/net/day21`. Two namespaces over a veth pair, with a known shaper.

1. Establish a baseline with no qdisc: `ping -c 20` for RTT and `iperf3 -c ... -t 10` for
   throughput. Record both with units and note that the veth has no physical limit.
2. Add a rate limit you control: `tc qdisc replace dev v0 root tbf rate 20mbit burst
   64kbit latency 400ms`. Re-measure throughput and confirm it lands near the configured
   rate.
3. Start a saturating `iperf3` in the background and run the latency probe concurrently.
   Record the loaded RTT and compare it with baseline. This is the number that explains
   the complaint.
4. While loaded, run `ss -ti dst <peer>` and record cwnd, rtt, and retransmissions. Then
   `tc -s qdisc show dev v0` and record backlog and drops.
5. Decide the bottleneck: the shaper rate, the queue depth, or the endpoint. Write the
   evidence for your choice and one alternative you ruled out.
6. Apply one fix — replace tbf with `fq_codel` plus a rate, or reduce the queue — and
   re-measure latency under load. If you choose not to test a fix, write why.
7. Write `performance.md`: a table of baseline and loaded numbers, the bottleneck with
   evidence, the fix and its measured effect, and the limits of a veth lab.

## Stretch

Run the same test with two parallel iperf3 streams (`-P 2`) and compare total throughput
with the single-stream result. If the single stream was window-limited, the total should
improve without any change to the link. Then compute the bandwidth-delay product from
your measured RTT and explain the difference.

## Traps

> [!WARNING]
> A single-stream throughput number is a property of the flow, not the link. If RTT is
> high and the window is small, adding bandwidth changes nothing. Measure with parallel
> streams before declaring the link saturated.

> [!WARNING]
> `ping` under load measures the queue on the pinging host's egress, which may not be the
> queue the user cares about. Capture on both sides or probe from the direction that
> matters.

> [!WARNING]
> veth and loopback have no physical capacity and support segmentation offload, so
> absolute throughput numbers are meaningless. Use the lab to study the shape of the
> effect, and report ratios rather than "gigabits".
