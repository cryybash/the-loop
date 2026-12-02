---
day: 3
title: Default deny, then justify every allow
minutes: 75
type: build
objective: Write a default-deny ruleset, predict its verdict for eight flows, and prove the prediction.
done_when:
  - "`fw/ruleset.nft` loads under `unshare -rn nft -c -f fw/ruleset.nft` with `policy drop` on both the input and output chains"
  - "`fw/decision.md` predicts all eight flows before you test them, and each verdict names the rule that decided it"
  - a flow to a port you never allowed is dropped and the drop counter increases, while the one legitimate flow your first draft broke works again with a narrow rule
sources:
  - title: NIST SP 800-41 Rev. 1 — Guidelines on Firewalls and Firewall Policy
    url: https://csrc.nist.gov/pubs/sp/800/41/r1/final
    kind: primary
  - title: nftables wiki — quick reference
    url: https://wiki.nftables.org/wiki-nftables/index.php/Quick_reference-nftables_in_10_minutes
    kind: primary
  - title: netfilter documentation
    url: https://www.netfilter.org/documentation/
    kind: practice
---

## Why this matters

A firewall ruleset is an argument about what should be possible, written in a
language where one misplaced line silently widens it. The failure is rarely a
missing rule; it is an allow added during an outage and never reviewed.

## The idea

**Default deny** means the policy is the set of exceptions, not the set of
blocks. Every allow needs a direction, an owner, and a reason; without all three
it is technical debt with a port number. Order matters too: the first matching
rule returns a verdict, so a broad `accept` above a specific `drop` makes the
drop unreachable — invisible in a diff, obvious in a counter.

Statefulness is the second idea: one rule covers the forward direction and its
replies, if it matches the original packet. The shape that usually works:

```nft
table inet filter {
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    iif lo accept
    tcp dport 22 ip saddr 192.0.2.0/24 accept
  }
  chain output {
    type filter hook output priority filter; policy drop;
    ct state established,related accept
    iif lo accept
    udp dport 53 accept
    tcp dport 443 accept
  }
}
```

`192.0.2.0/24` is documentation space: replace it with your management subnet.

## Build

1. Draft `fw/ruleset.nft` from a blank file: default-drop input and output
   chains, loopback, established traffic, SSH from one CIDR, DNS out, HTTPS out.
2. Write `fw/decision.md` first: eight flows — allowed SSH, wrong-subnet SSH, DNS
   reply, inbound 443, outbound 443, ICMP echo, a return, an unmentioned port.
3. Validate syntax: `unshare -rn nft -c -f fw/ruleset.nft`. The user namespace
   grants `CAP_NET_ADMIN` without root; on macOS run it in a Linux container.
4. Apply it in a throwaway namespace: `unshare -rn sh -c 'nft -f fw/ruleset.nft;
   nft list ruleset'`, then probe and diff `nft -s list ruleset` around the probe.
5. Find the legitimate flow your draft broke — usually DNS replies or ICMPv6
   neighbour discovery — and add the narrowest rule that restores it.
6. Record the drop counter before and after, and correct any wrong prediction.
   The wrong prediction is the useful line.

## Stretch

Give a second host an egress policy: default drop, the three destinations it
genuinely needs, and a change-ticket sentence for each allow. Then argue whether
the blanket `tcp dport 443 accept` above is too broad for a server.

## Traps

> [!WARNING]
> Dropping all ICMPv6 breaks IPv6 in ways that look like application bugs:
> neighbour discovery, router advertisement, and path MTU discovery need it.
> Allow the specific types, not the protocol.

> [!WARNING]
> `ct state established,related accept` at the top is correct. `ct state new
> accept` in the same position is default-allow wearing a default-deny hat.
