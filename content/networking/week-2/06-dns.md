---
day: 6
title: The DNS resolution chain
minutes: 75
type: build
objective: Walk a resolution by hand and name every server in the chain.
build: >
  Run `dig +trace` for a domain and `dig +norecurse` against each server it names, capturing
  port 53 as you go. Then break `/etc/resolv.conf` on purpose, prove the failure, and fix it.
done_when:
  - you can name root, TLD, and authoritative servers for one domain, in order
  - your capture shows the query going to your resolver, not to the root
  - you can describe the exact failure that broken `resolv.conf` produces
sources:
  - title: RFC 1035 — Domain Names, wire format and recursion
    url: https://www.rfc-editor.org/rfc/rfc1035
    kind: primary
  - title: Kurose & Ross — Wireshark labs (DNS)
    url: https://gaia.cs.umass.edu/kurose_ross/interactive/
    kind: practice
---

## Why this matters

Name resolution fails in ways that look like network failure: the page spins, `curl`
prints a name-resolution error, and the IP still pings. Knowing the chain — stub
resolver, recursive resolver, root, TLD, authoritative — tells you which of those five
you are actually testing, and which one is lying. It also stops the classic mistake of
blaming the root servers for a broken local config.

## The idea

Your host runs a stub resolver. It reads `/etc/resolv.conf`, sends one query with the
Recursion Desired bit set to the first `nameserver`, and waits. The recursive resolver
does the walking: it asks a root server, gets a referral to the TLD servers, asks one of
those, gets a referral to the zone's authoritative servers, and asks one of those for the
answer. The reply comes back with the answer cached for its TTL.

`dig +trace` does not use your resolver's recursion. It starts at the root itself and
follows referrals, printing each server it asks. That makes it excellent for seeing the
delegation chain and useless for proving what your resolver did — the queries it sends
are your host's, addressed directly to the root.

```bash
dig +trace example.com
dig @<root-server> example.com +norecurse
dig @<tld-server> example.com +norecurse
dig @<authoritative-server> example.com +norecurse
```

The recursive answer carries the `RA` flag (recursion available); a referral has no
answer section and lists NS records in `AUTHORITY`. The authoritative answer sets `AA`.
Failure modes are equally specific: no reachable resolver gives "Temporary failure in
name resolution" after a timeout, `SERVFAIL` means the resolver tried and could not
finish (upstream timeout or DNSSEC bogus), and `NXDOMAIN` is a real, cacheable answer
that the name does not exist. Short names get search domains appended according to
`ndots`, which is why `ping wiki` can succeed where `dig wiki` fails.

## Build

Work in `~/lab/net/day06`. Do the capture before the breakage.

1. Run `dig +trace example.com` and save the output. Mark the root server, the TLD
   server, and the authoritative server, and note which of them returned a referral and
   which returned an answer.
2. Start `sudo tcpdump -i any -n port 53 -w dns.pcap`. In another shell, run
   `dig example.com` and then `dig +trace example.com`. Stop the capture.
3. Compare the two halves of the capture. The plain query goes to your configured
   resolver; the trace queries go to the root and TLD addresses directly. Write the
   distinction down in one sentence.
4. Re-run the chain by hand with `+norecurse` against each server from step 1. Confirm
   that the root and TLD replies contain no answer for the name, only referrals.
5. Back up `/etc/resolv.conf`, then replace its contents with a single unreachable
   nameserver such as `nameserver 192.0.2.1`. Run `dig example.com`, `curl -v
   http://example.com/`, and `getent hosts example.com`. Record each error verbatim.
6. Restore the file and confirm all three work again. Note which tool recovered first
   and why.
7. Write `dns-notes.md` with the server chain, the exact broken-config error, and one
   sentence on the difference between `NXDOMAIN`, `SERVFAIL`, and a timeout.

## Stretch

Point `dig` at a public resolver and ask for a name that does not exist under a domain
you control, with `+norecurse`. Then ask the authoritative server directly and compare
the `AUTHORITY` section, the SOA record, and the TTL. You have just found the negative
cache entry that will make the name stay dead after you create it.

## Traps

> [!WARNING]
> `dig` bypasses `/etc/hosts`, `nsswitch.conf`, and search domains. `curl` and `ping`
> do not. A name can resolve for `dig` and fail for the application, and the fix belongs
> in nsswitch, not in DNS.

> [!WARNING]
> `+trace` is not evidence about your resolver. It queries the root directly, so a
> corporate or container network that blocks outbound port 53 will make `+trace` fail
> while ordinary resolution works fine. Capture both before drawing a conclusion.

> [!WARNING]
> A `TC` (truncated) flag means the answer did not fit in UDP and the client should
> retry over TCP. If your capture filter only covers UDP 53, a large response looks like
> a missing answer. Check for the retry before blaming the server.
