---
day: 3
title: Networking for attackers
minutes: 90
type: build
objective: Map an unknown network from one foothold, then draw it well enough that someone else can navigate.
build: >-
  From a lab host with no documentation, enumerate interfaces, routes, neighbours, listening sockets,
  and reachable hosts, then produce `topology.md` with a diagram and one paragraph per segment.
done_when:
  - "the diagram names every reachable subnet, gateway, and host you actually touched"
  - "each host carries the command and port list that justify its existence"
  - "the hypervisor gateway is marked out of scope and you can say why you never scanned it"
sources:
  - title: "Nmap book — host discovery, ports, and scan strategy"
    url: https://nmap.org/book/
    kind: primary
  - title: "roadmap.sh — cyber security network section"
    url: https://roadmap.sh/cyber-security
    kind: primary
  - title: "SANS posters — network and protocol cheat sheets"
    url: https://www.sans.org/posters/
    kind: practice
---

## Why this matters

A foothold is a shell on one host and a set of questions: what else is here, what can
this host reach, and where does my authorization stop? Getting that wrong in a report
is embarrassing. Getting it wrong with a scan is how people touch a hypervisor, a
management network, or somebody else's subnet.

The output of this session is a document another operator can use without you in the
room. That constraint forces precision: every edge in the diagram has to be something
you observed, not something you assumed from a /24.

## The idea

Reachability is described by three tables and proven by a probe. Addresses come from
interfaces (`ip -br addr`), paths from routes (`ip route`), and local neighbours from
the ARP/ND table (`ip neigh`). None of them tells you what is alive; they tell you what
the kernel would try.

A segment is a broadcast domain bounded by a router. Every hop out of your current
segment crosses a boundary, and every boundary is an authorization question before it
is a technical one. Your RoE names targets and out-of-scope hosts; a route to
`10.10.10.1` is a route to the hypervisor, not an invitation.

```bash
ip -br addr; ip route; ip neigh
ss -tulpn
cat /etc/resolv.conf; cat /etc/hosts
for h in $(seq 1 20); do ping -c1 -W1 10.10.10.$h >/dev/null && echo "10.10.10.$h up"; done
```

Start with what the host already knows. Listening sockets tell you what the box offers;
the resolver and hosts file tell you what names it trusts; neighbour entries tell you
who it has spoken to recently, which is often the real topology rather than the
documented one.

## Build

You need the lab from session 1: attacker VM, target VM, host-only segment, no bridge.
The target has no documentation. Pretend the diagram does not exist, because for you it
does not.

1. Write down the RoE target line and the out-of-scope list before you run anything.
   Put both at the top of `topology.md` as a quoted block. If the address you are about
   to touch is not in the target line, stop.
2. Enumerate the local view: `ip -br addr`, `ip route`, `ip neigh`, `ss -tulpn`,
   `/etc/resolv.conf`. For each interface, write one line: address, segment, and what
   it is for.
3. Derive candidate addresses from the route table and the neighbour table only. Do not
   invent a /24 because the mask says so. Mark each candidate as "seen", "routed", or
   "guessed".
4. Prove liveness with the least noisy probe that answers the question: ICMP first, then
   a TCP connect to a port you already know is open. Record the command next to every
   host you add.
5. Scan only the addresses you have proven live and that appear in the RoE. A short
   port list per host is enough for this session; the full workflow is session 5.
6. For each host, attach the evidence: the command, the ports you saw, and one sentence
   on why it exists. A host with no evidence does not go in the diagram.
7. Draw the topology. Text is fine — a fenced block with segments, gateways, and hosts,
   or Graphviz if you prefer. Label the boundary between segments and mark the
   hypervisor gateway as out of scope.
8. Write one paragraph per segment: what it contains, what crosses into it, and which
   direction is filtered. If you cannot tell whether a flow is filtered, say so.
9. Add a short "unknowns" section: addresses you saw but did not scan, and why. That
   section is what stops the next person from filling the gap with a scan.

## Stretch

Take the diagram to a second lab host and have it reproduce one path you drew using only
the document. Every place it gets stuck is a missing command or a missing label. Fix the
document, not the reader. Then add the egress question: which of these hosts can reach
the internet, and what would that mean for data leaving the lab?

## Traps

> [!WARNING]
> The default gateway is a host, and in a lab it is usually the hypervisor. It appears
> in `ip route` because routing requires it, not because it is in scope. Scanning it
> crosses the boundary your RoE exists to protect — mark it out of scope and say why.

> [!WARNING]
> `ip neigh` is a cache, and `FAILED` or `INCOMPLETE` entries are not hosts. Reading
> the table as a host list produces a diagram full of addresses that never answered.
> Probe before you draw, and delete entries you cannot corroborate.

> [!WARNING]
> A `/24` in the interface mask is a local assumption, not network truth. The segment
> may be bridged, NATed, or routed more narrowly. Confirm with routes and probes, or
> you will report a subnet you never actually observed.
