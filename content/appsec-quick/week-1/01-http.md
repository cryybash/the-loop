---
day: 1
title: HTTP requests, responses, and state
minutes: 75
type: build
objective: Read a raw HTTP exchange and say where its state actually lives.
done_when:
  - "`lab/01-exchange.md` tabulates five exchanges with method, path, status, `Content-Type`, and body length taken from `curl -i`"
  - "an unknown path returns 404 with a body, and a `GET` to the write-only route returns 405"
  - "the visit cookie is absent on request 1, present on request 2, and the response changes because of it"
sources:
  - title: RFC 9110 — HTTP Semantics
    url: https://www.rfc-editor.org/rfc/rfc9110.html
    kind: primary
  - title: MDN — HTTP messages
    url: https://developer.mozilla.org/en-US/docs/Web/HTTP/Messages
    kind: primary
  - title: PortSwigger Web Security Academy — request practice in Burp
    url: https://portswigger.net/web-security
    kind: practice
---

## Why this matters

Every finding is a claim about a request the server accepted and a response it sent
back. If you cannot read the exchange without a framework in the way, you cannot
reproduce the claim, and if you cannot reproduce it, you cannot fix or prove it.

## The idea

HTTP is a text protocol with a small shape: a request line, headers, a blank line,
and an optional body. The response repeats it with a status line. The method says
what you want, the path says where, and the headers make the body interpretable.
Nothing in the protocol remembers you between requests.

```http
POST /notes HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/x-www-form-urlencoded
Content-Length: 21

title=first+note
```

State is an illusion built on the client. The server sends `Set-Cookie`, the
browser stores it and replays it as `Cookie` on later requests, and the server
looks the value up in its own store. That makes the cookie a bearer credential:
whoever holds the value is treated as the user. It also means the server's memory
is the real session, and the cookie is only the key.

Two details matter. The status line is part of the contract: clients, caches, and
scanners branch on it, so a 200 with "error" in the body is a lie they believe.
`Content-Type` decides how the body is parsed; the same bytes as HTML and as JSON
are different responses.

## Build

1. Create `lab/` and write `laboriginserver.py` from a blank file using
   `http.server.BaseHTTPRequestHandler`.
2. Add `GET /` returning HTML, `GET /notes` returning JSON, and `POST /echo`
   returning the request body. Every other path returns 404 with a short body.
3. Run it on `127.0.0.1:8000`. Make `GET /echo` answer 405, not 404: the path
   exists, the method does not.
4. Capture five exchanges with `curl -i`: both GETs, one 404, the 405, and a POST
   with a body; record status, `Content-Type`, and length in `lab/01-exchange.md`.
5. Send one request by hand so you see both directions:
   `printf 'GET / HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n' | nc 127.0.0.1 8000`.
6. Add a `visit` cookie: set it when absent, and return "welcome back" when the
   request already carries `visit=1`. Use `curl -c lab/jar -b lab/jar` so the
   cookie survives between calls.
7. Add a paragraph to the table: which parts of the exchange are protocol, which
   are state, and where each piece is stored. Then delete `lab/jar` and show the
   server forgets you.

## Stretch

Add an `ETag` to `GET /notes` and answer `If-None-Match` with 304 and no body.
Explain why a 304 still needs the same cache headers as the 200 it replaces.

## Traps

> [!WARNING]
> `curl -i` shows response headers but not the request. Use `-v` or raw `nc` when
> the question is what the client actually sent; mixing them up is how people
> misread where a cookie came from.

> [!WARNING]
> A 200 with an error in the body is not success. Status codes drive caching,
> retries, and scanners, so a rejected login returned as 200 is invisible to every
> client that is not a human reading the page.
