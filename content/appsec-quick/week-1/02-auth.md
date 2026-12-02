---
day: 2
title: Authentication and sessions
minutes: 75
type: build
objective: Build password login with a server-side session and show what a stolen token can do.
done_when:
  - "a correct password returns 200 with `Set-Cookie: sid=...; HttpOnly; SameSite=Lax`, and a wrong password returns 401 with no `Set-Cookie`"
  - "the `sessions` table stores a token hash and a user id, never a password or a raw token"
  - "replaying a deleted or unknown `sid` returns 401, while a valid one returns only that user's record"
sources:
  - title: OWASP — Password Storage Cheat Sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
    kind: primary
  - title: OWASP — Session Management Cheat Sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html
    kind: primary
  - title: PortSwigger Web Security Academy — authentication labs
    url: https://portswigger.net/web-security/authentication
    kind: practice
---

## Why this matters

Login is the one feature every app has and almost every app gets subtly wrong. The
bugs are rarely a missing check; they are a weak hash, a token that survives
logout, a session id that does not change when privilege does. See the whole
chain — password, hash, session record, cookie — before reviewing someone else's.

## The idea

Authentication is a one-time proof of identity. A session is a server-side record
that the proof happened recently. The cookie is only the key to that record, which
is why losing it is equivalent to losing the login.

Passwords are never stored in plaintext. Store a random salt and a slow, memory-hard
derivation, then compare in constant time. The salt is not secret; slowness is what
makes offline guessing expensive.

```python
import hashlib, hmac, os

def hash_password(pw: str) -> str:
    salt = os.urandom(16)
    key = hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${key.hex()}"

def verify(pw: str, stored: str) -> bool:
    _, salt, key = stored.split("$")
    got = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt),
                         n=2**14, r=8, p=1, dklen=32)
    return hmac.compare_digest(got.hex(), key)
```

The token must be unpredictable (`secrets.token_urlsafe(32)`), sent `HttpOnly`, and
looked up server-side. Store `sha256(token)` so a dump does not hand over live
sessions. Rotate on login so a planted id does not inherit the authenticated
session; logout deletes the row, because clearing the cookie is cosmetic.

## Build

1. Add `users(id, email, pw_hash, role)` and `sessions(token_hash, user_id,
   expires)` to `notes.db`.
2. Add `python3 app.py --add-user alice` using `getpass`; store only the scrypt
   string, so no password lands in shell history.
3. Implement `POST /login`: verify the password, create a token, store its hash
   with a one-hour expiry, and set `sid` with `HttpOnly; SameSite=Lax; Path=/`.
4. Return 401 with no cookie for either a wrong password or an unknown user.
5. Add `GET /me`, which returns the email only when `sid` maps to an unexpired
   session. Everything else returns 401.
6. Record five attempts in `lab/02-auth.md`: right password, wrong password, no
   cookie, edited cookie, expired row. Use `curl -i -c lab/jar -b lab/jar`.
7. Implement `POST /logout`, delete the row, and replay the old cookie. It must
   return 401.

## Stretch

Add a login throttle: five failures per account per fifteen minutes, stored in a
table and cleared on success. Explain why it does not make a fast hash acceptable.

## Traps

> [!WARNING]
> Clearing the cookie is not logout. If the `sessions` row survives, a copied
> cookie still authenticates; the server owns the session, not the browser.

> [!WARNING]
> Never build the session id from a username, a timestamp, or `random`. Use
> `secrets`, and rotate on login — a pre-set id that stays valid after
> authentication is session fixation, and the attacker who set it is now inside.
