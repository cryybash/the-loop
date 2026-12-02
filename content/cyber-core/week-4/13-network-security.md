---
day: 13
title: Network security
minutes: 90
type: build
objective: Read a network path as an attack surface and place controls at the boundaries.
build: >-
  Map a small lab network, list the allowed flows, add a default-deny policy between two segments,
  and record what the policy does and does not stop.
done_when:
  - "the flow map names source, destination, port, and purpose"
  - "the ruleset allows the intended flows and denies the rest"
  - "the report names one threat the segmentation does not address"
sources:
  - title: "NIST — Cybersecurity Framework 2.0"
    url: https://www.nist.gov/cyberframework
    kind: primary
  - title: "MITRE ATT&CK"
    url: https://attack.mitre.org/
    kind: primary
  - title: "Blue Team Labs Online"
    url: https://blueteamlabs.online/
    kind: practice
---

## Why this matters

Most networks are not flat by design; they are flat by accumulation. A test box, a
database, and a build server end up on the same VLAN because it was easier, and then one
phished laptop can reach all three.

Segmentation is the control that limits how far a single compromise travels. It is also
the control most often claimed and least often tested, because a rule that allows
"management traffic" tends to allow everything.

## The idea

Segmentation is a policy about flows, expressed as default-deny plus explicit allows. A
flow is a five-tuple: source, destination, protocol, source port, destination port. If
you cannot write the flow down, you cannot allow it deliberately — you can only allow it
broadly.

Place the control at a boundary between zones with different trust levels: user devices
and servers, application and data, lab and management. Then measure what it actually
does. A default-deny forward chain stops new inbound connections between zones. It does
not stop a compromised host from using an allowed flow, lateral movement inside the same
zone, or data leaving through the resolver.

```bash
nft add table inet lab
nft 'add chain inet lab forward { type filter hook forward priority filter; policy drop; }'
nft add rule inet lab forward ct state established,related accept
nft add rule inet lab forward ip saddr 10.10.20.0/24 ip daddr 10.10.10.10 tcp dport 443 accept
nft add rule inet lab forward ip saddr 10.10.20.0/24 udp dport 53 accept
nft list ruleset
```

The `ct state established,related` rule is what makes the policy stateful: replies to
allowed flows come back without a second rule. Without it, a default-deny chain breaks
the connections you meant to permit.

## Build

Extend the lab from session 1 with a second segment: an "app" zone and a "user" zone,
with a Linux router or firewall VM between them.

1. Draw the zones and the hosts in each. For every host, write its role and the data it
   holds. This is the asset list the policy protects.
2. Write the flow map before touching the firewall: source, destination, port, purpose,
   and whether the flow is required or convenient. Convenience flows are the ones to
   challenge first.
3. Implement default-deny on the forward chain, plus the established/related rule, then
   add the required flows one at a time. After each rule, test the flow and record the
   command and result.
4. Test the negative case: from the user zone, attempt a connection to the database port.
   It must fail. Then attempt it from the app zone. It must succeed. Save both results.
5. Check the holes you did not intend: IPv6, ICMP redirects, and any `accept` rule above
   the drop policy. A default-deny chain with an earlier accept-all is decoration.
6. Write the "does not stop" section. Pick one threat the policy genuinely cannot address
   — an attacker using the allowed HTTPS flow to reach a vulnerable app, DNS tunnelling
   through the permitted resolver, or lateral movement between two hosts in the same
   zone — and explain why a different control is needed.
7. Add the detection: log dropped packets with a prefix, then read the log after your
   test to confirm the denial is visible. A block nobody can see is a block nobody can
   troubleshoot.

## Stretch

Add a third zone for management and move the firewall's own admin interface into it.
Then write the rule that lets you administer the firewall from management and nowhere
else, and test it from the user zone. Locking yourself out is a legitimate outcome; the
snapshot is your recovery.

## Traps

> [!WARNING]
> Default-deny on the forward chain does not secure the router itself. Its input chain is
> a separate policy, and an exposed SSH or web admin interface is reachable from every
> zone unless you say otherwise. Write both chains.

> [!WARNING]
> "Allow management" is how a segmentation project quietly becomes allow-any. Name the
> exact source, destination, and port for every admin flow, and log it. A rule justified
> by convenience will be the one an attacker uses.

> [!WARNING]
> Segmentation limits movement; it does not stop abuse of permitted flows. If the user
> zone may reach HTTPS on the app, a compromised user host may attack the app over HTTPS.
> Say so in the report rather than implying the boundary solves it.
