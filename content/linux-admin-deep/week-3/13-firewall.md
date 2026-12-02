---
day: 13
title: nftables and default deny
minutes: 90
type: build
objective: Write a default-deny ruleset that allows one service and logs the rest.
build: Create an nftables table for a lab namespace with a default-drop input chain, allow SSH and one HTTP port, and log drops. Test allowed and denied traffic.
done_when:
- nft list ruleset shows the policy and the two allow rules
- allowed traffic succeeds and denied traffic is logged with a counter
- the ruleset is restored from a file after a reload
sources:
- title: nftables wiki
  url: https://wiki.nftables.org/
  kind: primary
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
---

## Why this matters

A host with no firewall is not "open by policy"; it is open by accident, and the
first service that binds `0.0.0.0` decides your exposure. A default-deny ruleset
inverts the default: a new listener is unreachable until someone writes a rule
for it, and every dropped packet leaves a counter you can read. That is the
posture you want before a host gets an address that the internet can see.

## The idea

nftables evaluates a packet against chains selected by hook and priority. An
`input` chain sees packets addressed to the host; `forward` sees routed packets;
`output` sees locally generated ones. A chain has a policy, applied when no rule
matches. The useful default is `policy drop` with an early accept for
`ct state established,related`, otherwise replies to your own outbound
connections are dropped and the host looks broken in a confusing way.

```nft
table inet filter {
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    iif "lo" accept
    tcp dport 22 accept
    tcp dport 80 accept
    limit rate 5/minute log prefix "input-drop " level warning
    counter
  }
}
```

The ruleset is a document. Load it from a file, check it with `nft -c -f`, and
apply it with `nft -f`. The running ruleset is not the file: a reload replaces
counters and any rule you added by hand.

## Build

1. Build the ruleset file with an `inet` table, a default-drop `input` chain, the
   established/loopback accepts, SSH, and one HTTP port.
2. Add a counter and a rate-limited log rule before the implicit drop. Without the
   limit, a scan can flood the journal.
3. Validate with `nft -c -f` and load with `nft -f`. Show the result with `nft
   list ruleset`.
4. From a second namespace or VM, prove the allowed port responds and an
   unlisted port does not.
5. Read the drop counter and the log line for the denied attempt. Record both.
6. Save the ruleset to `/etc/nftables.conf`, enable the `nftables` service, and
   reload. Confirm the counters reset and the policy survived.
7. Write `ops/firewall.md` with the ruleset, both test results, and the counter
   evidence.

## Stretch

Add a rate limit to the SSH accept (`tcp dport 22 ct state new limit rate
10/minute accept`) and show what happens to a rapid loop of connections. Then
explain why that is a mitigation and not an authentication control.

## Traps

> [!WARNING]
> Setting `policy drop` before the SSH accept locks you out of the host you are
> editing. Keep a console session open, add the accept rules first, then flip the
> policy, and test from a *new* connection rather than the one you already have.

> [!WARNING]
> `nft flush ruleset` empties the running ruleset immediately, and a reload from
> a file that is missing the SSH rule leaves the host unreachable after the next
> restart. Validate the file, keep the previous copy, and remember that counters
> are not evidence after a reload because they start again at zero.
