---
day: 6
title: Secure headers, cookies, and CORS
minutes: 75
type: build
objective: Audit the lab app's response headers, set the ones that change browser behaviour, and prove each effect.
done_when:
  - "`lab/06-headers.md` shows `curl -s -D - -o /dev/null` before and after for CSP, `X-Content-Type-Options`, `Referrer-Policy`, and `frame-ancestors`"
  - "the session cookie is `HttpOnly; SameSite=Lax; Path=/` and `Secure` on the TLS listener, with the localhost exception written down"
  - "a preflight from `http://127.0.0.1:9000` is rejected while the app's own origin is allowed, and `Access-Control-Allow-Credentials: true` never appears with a wildcard origin"
sources:
  - title: OWASP — HTTP Headers Cheat Sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html
    kind: primary
  - title: MDN — Cross-Origin Resource Sharing (CORS)
    url: https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS
    kind: primary
  - title: PortSwigger Web Security Academy — CORS labs
    url: https://portswigger.net/web-security/cors
    kind: practice
---

## Why this matters

Headers tell the browser how to behave, and reviewers skip them because nothing
visibly breaks when they are missing. A missing `nosniff` turns a text upload into
a script; a loose CORS rule turns an authenticated API into a cross-origin read.
Neither shows up in a functional test.

## The idea

Response headers reduce the impact of a mistake elsewhere: CSP restricts where
scripts come from, `nosniff` stops MIME sniffing, `Referrer-Policy` limits referrer
leaks, and `frame-ancestors` stops framing. They are defence in depth; they do not
repair a sink.

Cookie attributes change who can read and send the cookie. `HttpOnly` blocks JavaScript,
`Secure` blocks cleartext, `SameSite` limits cross-site sending, and `Path`/`Domain`
set scope; a session cookie needs the first three.

CORS relaxes the same-origin policy for *reads*: the server names which origins may
read responses and the browser enforces it. It is not authentication or
authorisation, and a wildcard with credentials is invalid.

```python
self.send_header("Content-Security-Policy",
                 "default-src 'self'; frame-ancestors 'none'")
self.send_header("X-Content-Type-Options", "nosniff")
self.send_header("Referrer-Policy", "no-referrer")

origin = self.headers.get("Origin")
if origin in ALLOWED_ORIGINS:            # exact strings, never a substring match
    self.send_header("Access-Control-Allow-Origin", origin)
    self.send_header("Vary", "Origin")
```

## Build

1. Run `curl -s -D - -o /dev/null http://127.0.0.1:8000/` and copy every header
   into `lab/06-headers.md`; most will be missing. That is the baseline.
2. Add CSP, `nosniff`, `Referrer-Policy: no-referrer`, and `frame-ancestors
   'none'` on HTML responses. Re-run the audit and add the after column.
3. Add `HttpOnly`, `SameSite=Lax`, and `Path=/` to `sid`. Generate a one-day cert
   with `openssl req -x509 -newkey rsa:2048 -nodes -keyout lab/key.pem -out
   lab/cert.pem -days 1 -subj "/CN=localhost"`; serve it on 8443, check with `curl -k`, add `Secure`.
4. Do not send HSTS for `localhost`: it buys nothing and is annoying to undo.
5. Add `GET /api/notes` that reflects any `Origin` with `Allow-Credentials: true`.
   Send a preflight: `curl -i -X OPTIONS -H 'Origin: http://127.0.0.1:9000' -H
   'Access-Control-Request-Method: GET' http://127.0.0.1:8000/api/notes`.
6. Replace reflection with an exact allowlist containing only the app's own
   origin. Repeat the preflight and confirm no allow header comes back.
7. Show a substring check accepting `http://127.0.0.1:9000.attacker.test`; keep exact match.

## Stretch

Add `Cross-Origin-Opener-Policy: same-origin` and
`Cross-Origin-Resource-Policy: same-origin`, then open a popup from the second local
server. Explain which capability each removed and why neither replaces the CSRF token.

## Traps

> [!WARNING]
> `Access-Control-Allow-Origin: *` with `Allow-Credentials: true` is rejected by
> browsers and signals copy-paste. Worse is reflecting any `Origin` while allowing
> credentials; that lets any site read authenticated responses.

> [!WARNING]
> HSTS applies to the whole host for the `max-age` you set, including other ports. A
> long max-age on a host you also use for plain HTTP locks you out until the browser
> cache expires; start short and know how to clear it.
