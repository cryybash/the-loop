---
day: 5
title: DNS and names
minutes: 75
type: build
objective: Trace one name to an address and explain each cache that answered.
cold_open: 2
done_when:
  - "`net/dns.md` records the resolver, the record type, the answer, and the TTL"
  - "a second query returns faster or from cache, and you can say which cache answered"
  - "an NXDOMAIN answer is recorded with its response code and the name that failed"
sources:
  - title: RFC 1035 — Domain Names
    url: https://www.rfc-editor.org/rfc/rfc1035.html
    kind: primary
  - title: man7 — resolv.conf(5)
    url: https://man7.org/linux/man-pages/man5/resolv.conf.5.html
    kind: primary
  - title: Cloudflare Learning — what is DNS
    url: https://www.cloudflare.com/learning/dns/what-is-dns/
    kind: practice
---

## Why this matters

"The site is down" often means "the name resolved to the wrong address", "the
resolver is unreachable", or "the TTL kept a stale answer alive". A browser hides
all of that. DNS is also the first outbound request most tools make, which makes
it a useful place to test whether the problem is names, routing, or the service
itself.

## The idea

A resolver asks a hierarchy: the root, the TLD, and the authoritative server for
the zone. Answers are cached with a TTL. Your stub resolver reads
`/etc/resolv.conf` (or systemd-resolved), sends a query to the configured server,
and caches nothing itself. The recursive resolver does the walking and caching.

```bash
cat /etc/resolv.conf
dig example.com A +noall +answer
dig example.com AAAA +short
dig +trace example.com          # walk the delegation yourself
getent hosts example.com        # what the C library returns
```

`A` maps a name to IPv4, `AAAA` to IPv6, `CNAME` is an alias, `MX` is mail, and
`TXT` holds arbitrary text used for verification and policy. `NXDOMAIN` means the
name does not exist; `SERVFAIL` means the resolver or an authoritative server
failed; a timeout means you did not get an answer at all. Those are different bugs.

## Build

Install `dnsutils` or `bind9-dnsutils` in a lab VM if `dig` is missing.

1. Record `/etc/resolv.conf` and whether systemd-resolved is in use
   (`resolvectl status`).
2. Query `example.com` for `A` and `AAAA`. Record the answer, TTL, and resolver.
3. Query again immediately and compare the TTL. Explain which cache decremented it.
4. Query a name that cannot exist, such as `does-not-exist.invalid`, and record
   the status line. Do not use a real domain you do not control for failure tests.
5. Query a `CNAME` you control, or inspect one from a domain you are allowed to
   query. Record the chain and the final address.
6. Write `net/dns.md` with the commands, answers, and a one-paragraph explanation
   of the difference between `NXDOMAIN`, `SERVFAIL`, and a timeout.

If you are offline, run a local resolver in a container and point `dig @127.0.0.1`
at it; the record types and response codes are the same.

## Stretch

Change the resolver to a public one you trust and repeat the query. Compare the
answer and the path (`traceroute` or `mtr` to the resolver). Explain what changed
and what did not.

## Traps

> [!WARNING]
> Editing `/etc/hosts` to "fix" a name hides the real DNS failure and affects only
> the machine you edited. Record it, then remove it.

> [!WARNING]
> A cached `NXDOMAIN` is also a cache entry. Creating the record does not make the
> old answer disappear before its negative TTL expires.

> [!WARNING]
> `ping name` succeeding does not prove the application's DNS path works if the
> application uses a different resolver, container, or network namespace.
