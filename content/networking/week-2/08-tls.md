---
day: 8
title: TLS handshakes and certificates
minutes: 90
type: build
objective: Terminate a TLS connection with your own certificate authority and break the chain on purpose.
cold_open: 2
done_when:
  - you can point at ClientHello and ServerHello, and say what stops being readable after ServerHello
  - curl --cacert root.pem succeeds against your CA and fails without it
  - a SAN mismatch and a missing intermediate each produce a distinct error you wrote down verbatim
sources:
  - title: RFC 8446 — TLS 1.3
    url: https://www.rfc-editor.org/rfc/rfc8446
    kind: primary
  - title: High Performance Browser Networking — TLS
    url: https://hpbn.co/
    kind: primary
  - title: Kurose & Ross — Wireshark labs
    url: https://gaia.cs.umass.edu/kurose_ross/interactive/
    kind: practice
---

## Why this matters

TLS is where "it won't load" stops being informative. `curl` prints
`unable to get local issuer certificate` and stops; the browser worked yesterday;
the same Python client fails against exactly one host. Nine times out of ten it is
one of three things: a name mismatch, an incomplete chain, or a clock. Being able
to mint a CA and break a chain deliberately is what turns a mysterious outage into
a two-minute diagnosis — and it is the same skill you'll use when you start
looking at certificate validation from the other side.

## The idea

TLS 1.3 does two jobs and finishes in one round trip. The key exchange gives both
sides a shared secret; the certificate chain binds a *name* to the public key that
proved possession of that secret. The chain is just signatures: leaf signed by an
intermediate, intermediate signed by a root, and the root already in your trust
store. Nothing in the leaf says "trusted" — your client decides that by building a
path it can walk to a root it already has.

The transcript is the useful part, because it shows where reading stops:

```bash
openssl s_client -connect example.com:443 -servername example.com \
  -tls1_3 -msg -showcerts </dev/null > tls.txt 2>&1
grep -E 'ClientHello|ServerHello|EncryptedExtensions|Finished' tls.txt

openssl x509 -noout -subject -issuer -ext subjectAltName -dates -in leaf.pem
openssl verify -CAfile root.pem -untrusted intermediates.pem leaf.pem
```

`ClientHello` is plaintext, which is why the SNI hostname and the cipher list are
visible to anything on the path. After `ServerHello`, every remaining handshake
message is inside an encrypted record: you see labels like `EncryptedExtensions`
and you see ciphertext. That is a 1.3 property, not a capture mistake — whoever
tells you to "just read the certificate exchange in Wireshark" learned on 1.2.

## Build

Work in `~/lab/tls`. The artifact is a working local HTTPS endpoint, a root CA,
and a small file of error strings you provoked on purpose.

1. Capture a public handshake to `tls.txt` with the first command above and find
   the three message labels. Note the size of `ClientHello` and the extensions you
   recognise — SNI and ALPN are both in there in the clear.
2. Split the `-showcerts` output into `leaf.pem`, `intermediates.pem`, and a root
   you already have: `awk` on the BEGIN/END markers is enough. Run
   `openssl verify -CAfile /etc/ssl/certs/ca-certificates.crt -untrusted intermediates.pem leaf.pem`.
3. Create a root CA (30 days is plenty for a lab):
   `openssl req -x509 -newkey rsa:2048 -nodes -keyout root.key -out root.pem -days 30 -subj "/CN=lab root"`.
4. Create an intermediate, signed by the root, with
   `-extfile <(printf "basicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign")`.
   Without those extensions your client will refuse to treat it as a CA.
5. Create the leaf: key, CSR with `-subj "/CN=lab.local"`, then sign it with the
   intermediate using `-extfile <(printf "subjectAltName=DNS:lab.local")`.
   `CN` is decoration; the SAN is what gets checked.
6. Serve it:
   `openssl s_server -accept 8443 -cert server.pem -cert_chain int.pem -key server.key -www -tls1_3`.
   Fetch it with
   `curl -sv --resolve lab.local:8443:127.0.0.1 --cacert root.pem https://lab.local:8443/`.
7. Break it twice. First, sign a second leaf for `other.local`, serve it, and curl
   `lab.local` — record the exact error. Then restart `s_server` without
   `-cert_chain` and curl again — record that error too. The two strings are
   different, and knowing which one you're looking at is the whole skill.
8. Put both error strings and the `openssl verify` line that proved the good chain
   into `chain-notes.md`, one paragraph each: what was checked, what failed.

## Stretch

Write a 15-line Python client with `ssl.create_default_context(cafile="root.pem")`
that connects to `lab.local:8443`, then pin the leaf's public key: hash the DER of
`getpeercert(binary_form=True)` and compare. Rotate the leaf certificate and watch
the chain still validate while your pin fails. That difference — chain validity
versus identity pinning — is why certificate pinning exists and why it hurts when
you rotate.

## Traps

> [!WARNING]
> `CN` is not checked for hostname matching any more; `subjectAltName` is. A cert
> with `CN=lab.local` and no SAN fails with a name-mismatch error that mentions
> the SAN, which reads like a completely different problem.

> [!WARNING]
> The server must send the intermediate. Browsers hide this because they cache
> intermediates they've seen, and because some build them from AIA URLs. `curl`
> and Python do not, so a chain that works in Chrome can fail in your client.

> [!WARNING]
> Certificate validity is wall-clock time. A suspended VM or a laptop that wakes
> with the clock behind produces `certificate is not yet valid` on a certificate
> you created a minute ago. Check `date` before you debug the chain.
