---
day: 6
title: HTTP and TLS
minutes: 90
type: build
objective: Read a request and a TLS handshake well enough to name the failing layer.
cold_open: 2
done_when:
  - "`net/http.md` shows the request line, the response status, and the headers that control caching and length"
  - "the TLS record shows the protocol version, cipher, and certificate subject for the local server"
  - "one failure (wrong port, bad certificate, or wrong hostname) is recorded with the exact client error"
sources:
  - title: RFC 9110 — HTTP Semantics
    url: https://www.rfc-editor.org/rfc/rfc9110.html
    kind: primary
  - title: RFC 8446 — TLS 1.3
    url: https://www.rfc-editor.org/rfc/rfc8446.html
    kind: primary
  - title: man7 — openssl-s_client(1)
    url: https://man7.org/linux/man-pages/man1/openssl-s_client.1.html
    kind: practice
---

## Why this matters

A TLS failure looks like an HTTP failure from the application's point of view: the
request never got a response. To fix it you need to know whether the TCP connection
opened, whether the handshake completed, whether the certificate matched the name,
and whether the server rejected the request. `curl -v` and `openssl s_client` expose
those stages in order.

## The idea

HTTP is a text protocol: a request line, headers, a blank line, and an optional
body. The response has a status line, headers, and a body. Status classes tell you
who should act: `2xx` success, `3xx` redirect, `4xx` client/request problem,
`5xx` server problem.

TLS wraps TCP. The handshake negotiates a version and cipher, authenticates the
server with a certificate, and derives keys. The certificate must be valid for the
name you requested, currently valid, and signed by a chain the client trusts. SNI
tells the server which name you want before it chooses a certificate.

```bash
curl -v http://127.0.0.1:8080/
curl -vI https://example.com/
openssl s_client -connect 127.0.0.1:8443 -servername localhost
```

`curl -v` prints `Connected to`, `TLS handshake`, the request, and the response
headers. If it stops before `TLS handshake`, the problem is TCP or a filter. If it
fails during the handshake, it is TLS or the certificate. If it gets a response,
the network did its job.

## Build

Use a disposable VM. For the TLS half, generate a local certificate; do not
disable verification against a real site.

1. Start `python3 -m http.server 8080 --bind 127.0.0.1`. Fetch `/` with `curl -v`
   and record the request line, status, `Content-Length`, and `Content-Type`.
2. Make a request for a missing path and record the status and body. Explain why
   `404` is not a network failure.
3. Create a self-signed certificate:
   `openssl req -x509 -newkey rsa:2048 -nodes -keyout net/key.pem -out
   net/cert.pem -days 2 -subj "/CN=localhost"`.
4. Run `openssl s_server -accept 8443 -cert net/cert.pem -key net/key.pem -www`.
5. Connect with `openssl s_client -connect 127.0.0.1:8443 -servername localhost`
   and record the protocol, cipher, and certificate subject and dates.
6. Try the same connection with `-servername wrong.example` and record the
   verification error. Explain what the client checked.
7. Write `net/http.md` with the four stages (TCP, TLS, request, response) and where
   each failure appeared.

## Stretch

Use `curl --resolve localhost:8443:127.0.0.1 --cacert net/cert.pem https://localhost:8443/`
to make the self-signed certificate trusted for one command. Then remove `--cacert`
and show the failure. Never add a test certificate to the system trust store.

## Traps

> [!WARNING]
> `curl -k` turns off verification. It is a debugging tool, not a fix, and it
> hides the exact failure you are trying to understand.

> [!WARNING]
> A certificate can be valid and still wrong for the name: the subject alternative
> names must include the host you requested, not just the CN.

> [!WARNING]
> An HTTP `500` means the request reached an application. Restarting the network
> stack will not fix it; read the server log and the response body.
