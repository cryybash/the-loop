---
day: 18
title: TLS handshake internals
minutes: 90
type: build
objective: Read a TLS 1.3 handshake and say which fields are encrypted and which are not.
build: >-
  Capture a TLS 1.3 connection with tcpdump and openssl s_client -msg, identify ClientHello,
  ServerHello, and the encrypted records, and map the certificate to the chain.
done_when:
  - the handshake messages and their order are recorded
  - the report names what an observer can see and what they cannot
  - the certificate chain and SANs are verified with openssl
sources:
  - title: RFC 8446 — TLS 1.3
    url: https://www.rfc-editor.org/rfc/rfc8446.html
    kind: primary
  - title: man7 — Linux man pages
    url: https://man7.org/linux/man-pages/
    kind: primary
  - title: Wireshark User's Guide
    url: https://www.wireshark.org/docs/wsug_html_chunked/
    kind: primary
---

## Why this matters

TLS 1.3 is deliberately opaque, and that changes what an operator can answer. "Is the
certificate wrong?" may be unanswerable from a capture, because the certificate is
encrypted; "is the server slow at TLS or at the application?" is answerable from record
sizes and timing. Knowing exactly where the readable part ends is what stops you from
promising an on-path investigation you cannot deliver.

## The idea

TLS has two layers. The record layer frames everything with a content type, version, and
length; the handshake layer carries messages inside records. In TLS 1.3, `ClientHello`
and `ServerHello` are plaintext records, and everything after `ServerHello` —
`EncryptedExtensions`, `Certificate`, `CertificateVerify`, `Finished` — travels inside
application-data records that are encrypted with keys derived during the handshake.

```bash
openssl s_client -connect example.com:443 -servername example.com -tls1_3 \
  -msg -showcerts </dev/null > tls.txt 2>&1
tshark -r tls.pcap -Y 'tls.handshake.type == 1' \
  -T fields -e tls.handshake.extensions_server_name -e tls.handshake.extensions_alpn_str
tshark -r tls.pcap -Y 'tls.record.content_type' -T fields -e tls.record.content_type
```

`ClientHello` leaks the server name (SNI), the offered cipher suites, the supported
groups, the key share, and the ALPN list. `ServerHello` selects one of each. From then
on an observer sees record lengths, direction, and timing: enough to guess the
application protocol and the size of the certificate chain, not enough to read the
certificate, the request, or the response.

The chain is still checkable, just not from the wire. `s_client -showcerts` prints what
the server sent; `openssl verify` walks leaf to intermediate to root; `openssl x509
-noout -ext subjectAltName` shows the names the certificate is valid for. The server
must send the intermediate, because clients rarely have it — a chain that validates in a
browser can fail in `curl` for exactly that reason.

## Build

Work in `~/lab/net/day18`. Use a host you are allowed to connect to.

1. Start `sudo tcpdump -i any -s 0 -w tls.pcap 'tcp port 443'`, then run
   `curl -s https://example.com/ -o /dev/null`, then stop the capture.
2. Run `s_client` with `-msg` as above and save the output. Find the `ClientHello` and
   `ServerHello` labels and the point where the readable message names stop.
3. List the handshake messages in order with their direction. Mark each as plaintext or
   encrypted. Explain why `EncryptedExtensions` is a separate message from the
   extensions inside `ServerHello`.
4. Use `tshark` to extract the SNI and ALPN from the capture. Then try to extract the
   certificate with `-Y 'tls.handshake.type == 11'` and explain the result.
5. Split the `-showcerts` output into leaf and intermediates with `awk` on the BEGIN/END
   markers. Verify the chain with `openssl verify -CAfile
   /etc/ssl/certs/ca-certificates.crt -untrusted intermediates.pem leaf.pem`.
6. Print the leaf's subject, issuer, SANs, and validity with `openssl x509 -noout
   -subject -issuer -ext subjectAltName -dates`. Confirm the hostname you used appears in
   the SAN, not the CN.
7. Write `tls-observer.md`: a two-column table of what an on-path observer can see and
   cannot see, with a capture field or command for each row, and the verified chain.

## Stretch

Capture the same connection forced to TLS 1.2 with `-tls1_2` and diff the two. List every
message that was readable in 1.2 and is encrypted in 1.3, then explain why an
interception appliance that relies on reading the certificate stops working without
being explicitly trusted.

## Traps

> [!WARNING]
> Session resumption skips the certificate entirely. A resumed handshake may show a PSK
> exchange and no `Certificate` message, and that is correct behaviour, not a broken
> server. Clear the session cache before you compare handshakes.

> [!WARNING]
> `s_client` without `-servername` sends no SNI. A server hosting many names will answer
> with a default certificate and the validation error will be about the wrong host — a
> test artefact, not a server problem.

> [!WARNING]
> HTTP/3 runs over QUIC on UDP 443. A `tcp port 443` filter captures nothing for an
> HTTP/3-only client, and the absence of a TLS handshake is not evidence that TLS is
> missing. Check the transport before you conclude.
