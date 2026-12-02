---
day: 19
title: DNS depth and negative caching
minutes: 90
type: build
objective: Query authoritative servers directly and explain a negative answer and its TTL.
build: >-
  Use dig +norecurse and +trace against a zone you control or a lab resolver. Record the delegation,
  the authoritative answer, an NXDOMAIN with its SOA, and the negative TTL.
done_when:
  - the answer and authority sections are distinguished correctly
  - the NXDOMAIN response includes the SOA used for negative caching
  - a changed record is observed after the TTL expires, not before
sources:
  - title: RFC 1035 — Domain Names
    url: https://www.rfc-editor.org/rfc/rfc1035.html
    kind: primary
  - title: man7 — Linux man pages
    url: https://man7.org/linux/man-pages/
    kind: primary
  - title: Cloudflare Learning Center — networking
    url: https://www.cloudflare.com/learning/
    kind: practice
---

## Why this matters

DNS changes are routinely declared "done" while half the internet still has the old
answer, and a deleted name keeps resolving for reasons nobody can explain. Both are the
same mechanism: caching bounded by a TTL, including a TTL for the *absence* of a name.
Reading the authority section and the SOA is how you predict when a change will be
visible instead of waiting and hoping.

## The idea

A DNS response has up to four sections. `ANSWER` holds records for the question.
`AUTHORITY` holds records that describe the zone — NS records in a referral, or the SOA
in a negative answer. `ADDITIONAL` carries glue such as the address of a nameserver.
The `AA` flag says the responding server is authoritative for the name; a referral has no
`AA` and no answer, only NS records pointing elsewhere.

```bash
dig +trace www.example.com
dig @<auth-server> www.example.com +norecurse
dig @<auth-server> does-not-exist.example.com +norecurse
dig @<auth-server> example.com SOA +norecurse
```

Negative answers come in two shapes. `NXDOMAIN` means the name does not exist at all.
`NODATA` means the name exists but has no record of the requested type — the response is
`NOERROR` with an empty answer and an SOA in authority. Both are cacheable, and RFC 2308
defines the negative TTL as the smaller of the SOA record's own TTL and the SOA MINIMUM
field. That is why deleting a record does not make it disappear: resolvers keep the
`NXDOMAIN` for that TTL.

TTLs also count down. A recursive resolver returns the remaining time, not the zone's
configured value, so two queries a minute apart legitimately show different numbers. If
you need to know the zone's value, ask the authoritative server.

## Build

Work in `~/lab/net/day19`. Use a domain you control, or run a local authoritative server
(`nsd`, BIND, or dnsmasq with `--auth-zone`) on loopback and query it with `-p`.

1. Run `dig +trace www.example.com` and save it. Mark the referral from the root, the
   referral from the TLD, and the authoritative answer. Note which responses set `AA`.
2. Repeat the chain by hand with `+norecurse` against each server. For the root and TLD
   responses, record the `AUTHORITY` section and the glue in `ADDITIONAL`. Confirm there
   is no answer record for the name at those hops.
3. Query the authoritative server for the name directly and record the answer, its TTL,
   and the `AA` flag. Then query your normal resolver twice, a minute apart, and record
   the TTL decreasing.
4. Ask the authoritative server for a name that does not exist. Capture the response and
   confirm it is `NXDOMAIN` with an SOA in `AUTHORITY`. Compute the negative TTL as
   `min(SOA TTL, SOA MINIMUM)` and write it down.
5. Ask for an existing name with a type it does not have (for example `TXT` on a host
   with only `A`). Confirm `NOERROR` with an empty answer and an SOA — the `NODATA`
   case, which is not the same as `NXDOMAIN`.
6. Change one record in your zone with a short TTL (60 seconds is enough). Query the
   resolver immediately, at 30 seconds, and after 70 seconds. Record when the new value
   appears and explain the old value's lifetime.
7. Write `dns-depth.md`: the delegation chain, the two negative cases with their SOA and
   computed TTL, and the change timeline with timestamps.

## Stretch

Add a CNAME in front of the record and trace the chain: the resolver follows the alias
and returns both records, but the TTL you see is the minimum along the path. Then delete
the target and observe whether the alias produces `NXDOMAIN` or `NODATA`, and explain
why the distinction matters to a client that treats them differently.

## Traps

> [!WARNING]
> The TTL in a recursive answer is the remaining cache lifetime, not the zone's
> configuration. Comparing two answers and concluding the TTL is "wrong" is a common
> false alarm; query the authoritative server for the configured value.

> [!WARNING]
> `NXDOMAIN` and `NODATA` are different answers, and both are cached. A monitoring check
> that treats an empty answer as "record missing" will report an outage for a name that
> exists with a different type.

> [!WARNING]
> `dig +trace` ignores your resolver and starts at the root, so it tells you nothing about
> what your resolver has cached. Use it to study delegation, and a plain `dig` to study
> what clients actually receive.
