---
day: 23
title: Layer-by-layer troubleshooting
minutes: 90
type: build
objective: Diagnose an injected network fault and write the evidence chain.
build: >-
  Inject one fault (wrong route, blocked port, DNS failure, or MTU) in a lab. Work from name
  to link to transport to application, recording the first layer that fails.
done_when:
  - each step names the command and the observed result
  - the conclusion is the first failing layer, not the loudest symptom
  - the fix is applied and the original command now succeeds
sources:
  - title: man7 — Linux man pages
    url: https://man7.org/linux/man-pages/
    kind: primary
  - title: Wireshark User's Guide
    url: https://www.wireshark.org/docs/wsug_html_chunked/
    kind: primary
  - title: Cloudflare Learning Center — networking
    url: https://www.cloudflare.com/learning/
    kind: practice
---

## Why this matters

Every outage arrives as one loud symptom: the app times out. The temptation is to restart
the thing that complained. A ladder — name, route, link, transport, application — gives
each step one question and one command, so the first layer that fails is a fact rather
than a guess. It also stops you from "fixing" a healthy layer and calling the outage
intermittent.

## The idea

Order matters because each layer depends on the one below it. Resolve the name first; if
that fails, nothing above it can work and every later test is noise. Then ask the kernel
which route it would use, then whether the next hop is reachable at layer 2, then whether
the port answers, then whether the application returns a valid response.

```bash
dig +short app.lab
ip route get 10.50.2.10
ip neigh show 10.50.1.254
nc -vz -w 2 10.50.2.10 8080
curl -sv --max-time 5 http://10.50.2.10:8080/health
```

The error text carries the diagnosis. "Connection refused" means a host answered with a
reset — the route and link are fine and no process is listening, or a reject rule fired.
"Connection timed out" means nothing came back — a drop rule, a missing route, or a dead
host. "Network is unreachable" means the local kernel had no route at all. Three
different layers, three different next steps.

Caches make verification harder. DNS answers, ARP entries, and conntrack state all
outlive the fault. After a fix, test with a fresh name lookup, a flushed neighbour entry,
or a new source port; otherwise the old failure reproduces and you conclude the fix did
not work.

## Build

Work in `~/lab/net/day23`. Use the two-subnet lab from day 22 or build a minimal version.

1. Write a one-line success criterion: the exact command that must work, the exact output
   you expect, and from which host.
2. Confirm the criterion passes before injecting anything. A baseline that fails is a
   different exercise.
3. Inject one fault, chosen by someone else if possible: delete the default route on the
   client, add an nftables drop for the port, point the resolver at a dead address, or
   lower the path MTU below the response size.
4. Run the ladder from the top. For each step write the command and the observed result
   verbatim, and mark it pass, fail, or inconclusive. Do not skip a step because you
   "know" it is fine.
5. Stop at the first failing layer. Write one sentence naming it and the evidence.
   Distinguish what you observed from what you inferred.
6. Fix that layer only. Re-run the original success criterion, then re-run the full
   ladder to confirm the lower layers still pass.
7. Write `diagnosis.md`: the criterion, the injected fault, the ladder table, the first
   failing layer, the fix, and the evidence that the fix worked.

## Stretch

Ask someone to inject a fault you have not seen and diagnose it without looking at their
notes. Keep the ladder table as your only record. Then compare your first failing layer
with theirs; the disagreement is the most useful part of the exercise.

## Traps

> [!WARNING]
> `ping` failing does not mean the path is down. ICMP echo is commonly filtered while TCP
> works, and a host can be up with no route back. Use a TCP probe on the port you care
> about before declaring the network broken.

> [!WARNING]
> "Connection refused" is not a timeout. A reset proves the packet reached a host and
> something answered, so stop debugging DNS and routing and look at listeners and reject
> rules.

> [!WARNING]
> Cached state hides fixes. A DNS answer, an ARP entry, or an established conntrack flow
> can keep the old behaviour alive after the cause is gone. Verify with a fresh lookup or
> a new flow, and say which cache you cleared.
