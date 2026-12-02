---
day: 4
title: XSS and CSRF
minutes: 75
type: build
objective: Turn stored text into markup and a state change into a forgeable request, then close both.
done_when:
  - "a note titled `<img src=x onerror=alert(document.domain)>` fires before the fix and renders as text after it, with the escaped form visible in view-source"
  - "a form on another local port that posts to `/notes/delete` without the token gets 403; with the token it deletes only that user's note"
  - "HTML responses carry `Content-Security-Policy: default-src 'self'; frame-ancestors 'none'`, and an inline test script is blocked while `/static/app.js` still runs"
sources:
  - title: OWASP — Cross Site Scripting Prevention Cheat Sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html
    kind: primary
  - title: OWASP — Cross-Site Request Forgery Prevention Cheat Sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html
    kind: primary
  - title: PortSwigger Web Security Academy — XSS and CSRF labs
    url: https://portswigger.net/web-security/cross-site-scripting
    kind: practice
---

## Why this matters

These bugs are the classic pair because they fail in opposite directions. XSS is
the server trusting text enough to make it code in someone else's browser; CSRF is
the server trusting a request because the browser attached a cookie. Both are
common and both are routinely "fixed" with something that narrows the symptom.

## The idea

Output encoding is context-specific. A value that is safe between HTML tags is not
safe inside an attribute, a URL, or a `<script>` block. The correct move is to
encode at the sink, for that sink, at render time. Store the raw text; encode when
you emit it.

```python
import html

def render_note(note):
    return (
        f"<h1>{html.escape(note['title'])}</h1>"
        f"<div>{html.escape(note['body'])}</div>"
    )
```

CSRF works because the browser sends cookies with cross-site requests, and the
same-origin policy stops *reading* the response, not *sending* the request. The
control is a per-session token the attacker cannot read, compared on the server,
plus `SameSite` as a second layer. `SameSite=Lax` is not a fix on its own:
same-site subdomains and some top-level navigations still send cookies.

CSP is a backstop, not an encoder: `default-src 'self'` without `'unsafe-inline'`
blocks inline payloads but does not neutralise text the page writes into the DOM.

## Build

1. Add `GET /notes/<id>` and render title and body into HTML with an f-string.
2. Create a note through the form with the `onerror` payload, open it in a browser,
   and record the alert. Save the exact stored value to `lab/04-findings.md`.
3. Fix the render with `html.escape(..., quote=True)` at output time. Reload: the
   payload is text and view-source shows `&lt;img`.
4. Add the CSP header, move inline script to `/static/app.js`, then add a
   temporary inline-script page: the console refuses it and the external file runs.
5. Start a second server on `127.0.0.1:9000` serving `evil.html`: a form that
   auto-submits `POST /notes/delete` to port 8000. Delete a note without touching
   the real app. It works because cookies are site-scoped, not port-scoped.
6. Add a per-session CSRF token to the delete form and compare it with
   `hmac.compare_digest`; a missing or wrong token returns 403, cookie `SameSite=Lax`.
7. Re-run the cross-port form: 403. Submit the real form: the note is deleted.

## Stretch

Add a Markdown-ish feature that allows `<b>` and `<a href>`. Write the sanitiser
as an allowlist of tags and URL schemes, then try to get `javascript:` and an
`onclick` attribute through it. Explain why "escape everything" and "allow some
HTML" need different code paths.

## Traps

> [!WARNING]
> `html.escape` inside an attribute or a `<script>` block is not enough. Each
> context has its own grammar; a `javascript:` URL passes HTML escaping and still
> executes when clicked.

> [!WARNING]
> A CSRF token that is only a cookie is not a check. The server must compare a
> submitted value against a value bound to the session; accepting any cookie the
> browser sends is exactly the bug you are trying to fix.
