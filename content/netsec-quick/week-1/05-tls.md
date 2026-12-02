---
day: 5
title: TLS metadata without decryption
minutes: 75
type: build
objective: Extract identity and fingerprint facts from TLS handshakes and state what each one can prove.
done_when:
  - "`tls/05-handshakes.md` lists, per connection, SNI, offered version, cipher count, JA3, and certificate subject, issuer, and validity dates, each with a frame number"
  - one connection is flagged for a certificate fact — expired at capture time, self-signed, or name mismatch — and the flag names the field that shows it
  - the table groups connections by JA3, and the file explains either why two programs share a hash or why one library changed hash between versions — and why that is evidence of tooling, not intent
sources:
  - title: RFC 8446 — TLS 1.3
    url: https://www.rfc-editor.org/rfc/rfc8446.html
    kind: primary
  - title: Wireshark display filter reference — TLS
    url: https://www.wireshark.org/docs/dfref/t/tls.html
    kind: primary
  - title: Salesforce JA3 — TLS fingerprinting
    url: https://github.com/salesforce/ja3
    kind: practice
---

## Why this matters

Almost everything you care about is encrypted, so most of your evidence is
metadata: who connected, what name they asked for, which library they used, what
certificate the server offered. Those facts are useful and weak. "Same JA3,
different IPs, so the same client build" is valuable; "the JA3 proves it was
malware" is a liability.

## The idea

The ClientHello is plaintext. Before any key is agreed, the client sends its
version, cipher suites, and extensions — including the server name when it is not
connecting by IP. That list fingerprints the client library and its configuration.
JA3 hashes a canonical string of version, ciphers, extensions, curves, and point
formats, so two programs on the same TLS stack usually share a hash, and one
program changes hash after a library upgrade.

Certificates are identity claims from the server, and TLS 1.3 encrypts them, so
from a capture you often see the handshake but not the certificate. When you do
see it, read the SAN rather than the legacy CN, check the validity window against
the capture timestamp, and record whether the chain is self-signed.

```bash
tshark -r f.pcap -Y "tls.handshake.type==1" -T fields \
  -e frame.number -e ip.dst -e tls.handshake.extensions_server_name \
  -e tls.handshake.ja3
```

Newer Wireshark computes `tls.handshake.ja3`; older versions show raw values under
`-V`.

## Build

1. Capture five TLS connections you initiated: two `curl` requests to different
   hosts, a browser tab, a `python3 -c` client using `ssl`, an `openssl s_client`
   session. Record the commands in `tls/00-methods.md`.
2. Extract, per connection, the SNI, the offered version, and the cipher count.
3. Add JA3 and group the table by hash. Record which programs share a hash and
   which do not; if none do, repeat one client in a container with a different
   OpenSSL build and compare the two hashes.
4. For each handshake that carries a certificate, record subject, issuer, SAN,
   `notBefore`, `notAfter`, signature algorithm, and self-signed status, quoting a
   frame number for each row.
5. Compare `notAfter` with the capture's start time, not with today. Flag anything
   outside the window and say which field proves it.
6. Write the interpretation per row: what the metadata supports and the one claim
   it does not. "Client build X, connecting to name Y" is supportable; "Operator
   Z" is not.
7. Add a short note on what decryption would require: a `SSLKEYLOGFILE` from your
   own client, which Wireshark can load. Never plan to decrypt someone else's.

## Stretch

Capture the same host twice, once with curl and once in a container with a
different base image. Compare JA3 and cipher lists, then write three sentences on
telling "new software" from "same software, updated library" — and where you
would need host telemetry.

## Traps

> [!WARNING]
> Encrypted Client Hello removes the SNI from the wire, and a client connecting by
> IP never sends one. A missing SNI is not evidence of hiding on its own.

> [!WARNING]
> Certificate dates are evaluated against the capture time. A certificate that
> expired last week was valid in a capture from last month, and calling it expired
> in the report is an error that reaches the statement before anyone notices.
