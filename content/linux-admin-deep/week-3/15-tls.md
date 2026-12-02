---
day: 15
title: Certificates and trust
minutes: 90
type: project
objective: Run a local CA, issue a server certificate, and make curl trust it for one command.
build: Create a local CA and server certificate with SANs, run a TLS server, verify the chain with openssl, and fetch it with curl --cacert. Then show the failure without the CA.
done_when:
- openssl verify succeeds against the local CA
- curl --cacert succeeds and the same request without it fails
- the certificate SANs include the name you requested, not only the CN
sources:
- title: Let's Encrypt documentation
  url: https://letsencrypt.org/docs/
  kind: primary
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Arch Wiki
  url: https://wiki.archlinux.org/
  kind: practice
---

## Why this matters

TLS failures are almost never about encryption. They are about identity: the name
in the certificate does not match the name you asked for, the chain does not lead
to a trust anchor the client accepts, or the client is not checking at all.
Running your own CA teaches the two halves separately, because you control both
the issuer and the trust store, and `curl` with and without `--cacert` shows you
exactly which half failed.

## The idea

A server certificate binds a public key to a set of names in the
`subjectAltName` extension. A client checks four things: the signature chain
leads to a trusted root, every certificate is inside its validity window, the
name it requested appears in the SANs, and the key usage permits the operation.
The `CN` is legacy; modern clients ignore it when a SAN is present.

Trust is a local decision. `curl --cacert ca.crt` adds your root to that one
invocation; without it, the system store is used and your private CA is an
unknown issuer. A wildcard covers exactly one label: `*.lab` matches `app.lab`
and not `a.b.lab`.

```bash
openssl req -x509 -newkey rsa:2048 -nodes -days 3650 \
  -keyout ca.key -out ca.crt -subj '/CN=lab-ca'
openssl req -newkey rsa:2048 -nodes -keyout srv.key -out srv.csr \
  -subj '/CN=app.lab'
printf 'subjectAltName=DNS:app.lab,IP:127.0.0.1\n' > san.cnf
openssl x509 -req -in srv.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -days 90 -extfile san.cnf -out srv.crt
openssl verify -CAfile ca.crt srv.crt
```

## Build

1. Create the CA key and self-signed certificate. Note where the key lives and
   set its mode to `0600`.
2. Create a server key and CSR with `subjectAltName` for the name you will use and
   for `127.0.0.1`. Sign it with the CA.
3. Inspect the result: `openssl x509 -in srv.crt -noout -text` and confirm the
   SANs, the issuer, and the validity dates.
4. Verify the chain with `openssl verify -CAfile ca.crt srv.crt`.
5. Serve it: `openssl s_server -accept 8443 -cert srv.crt -key srv.key -www`, and
   fetch with `curl --cacert ca.crt --resolve app.lab:8443:127.0.0.1
   https://app.lab:8443/`.
6. Repeat the same `curl` without `--cacert` and record the verification error.
   Then repeat with a name not in the SANs and record that different error.
7. Write `ops/tls.md` with the chain, the verify output, the successful fetch, and
   both failures with their exact messages.

## Stretch

Create an intermediate CA, sign the server certificate with it, and serve the
chain. Show that `openssl verify` needs `-untrusted intermediate.crt` while
`curl` needs the intermediate concatenated into the served file.

## Traps

> [!WARNING]
> `openssl verify` checks the chain, not the name. A certificate for
> `wrong.example` verifies perfectly against your CA and still fails in `curl`,
> because hostname matching is the client's job. Test with the client you will
> actually deploy.

> [!WARNING]
> Putting the name only in the `CN` produces a certificate that old tutorials
> accept and current clients reject. Some tools also drop the SAN when you
> re-sign a CSR without `-copy_extensions`, which turns a working certificate
> into a name-mismatch failure with no other change.
