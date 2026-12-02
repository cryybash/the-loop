---
day: 13
title: Authentication and sessions
minutes: 90
type: build
objective: Implement login, logout, and session expiry without inventing crypto.
done_when:
- passwords use a memory-hard hash with a per-user salt
- the session is random, expiring, and invalid after logout
- a wrong password and an expired session both fail closed
sources:
- title: OWASP ASVS
  url: https://owasp.org/www-project-application-security-verification-standard/
  kind: primary
- title: NIST SP 800-63B
  url: https://pages.nist.gov/800-63-3/sp800-63b.html
  kind: primary
- title: PortSwigger Web Security Academy
  url: https://portswigger.net/web-security
  kind: practice
---

## Why this matters

Authentication is the one place where "close enough" is a breach. A password hash
that is too fast, a session token that is guessable or never revoked, a login that
tells an attacker which emails exist — each is a small decision with a large blast
radius. The good news is that none of this needs invention: the algorithms are
published, the libraries are vetted, and the job is wiring them correctly.

## The idea

Passwords are stored as a memory-hard hash with a per-user salt, never encrypted
and never recoverable. `argon2id` (or bcrypt with a cost you measured) makes each
guess expensive; the salt makes precomputed tables useless. Verify with the
library's compare function so the comparison is constant-time and the parameters
are read from the stored string, which lets you raise the cost later without
invalidating old hashes.

Sessions are a random token plus server-side state. The token goes to the client;
the server stores a hash of it with a user id and an expiry. Logout deletes the
row, so the token dies immediately — unlike a signed cookie, which stays valid
until its expiry no matter what you do.

```python
import hashlib
from argon2 import PasswordHasher
from secrets import token_urlsafe
from datetime import datetime, timedelta, timezone

hasher = PasswordHasher()
stored = hasher.hash(password)                       # salt and params included
hasher.verify(stored, password)                      # raises on mismatch

raw = token_urlsafe(32)                              # 256 bits of entropy
session_id = hashlib.sha256(raw.encode()).hexdigest()
expires_at = datetime.now(timezone.utc) + timedelta(hours=12)
```

Store the hash, return the raw token. A stolen database then gives an attacker
nothing they can replay, and a log line that captures the token does not hand over
a live session.

## Build

1. Add a `users` table with a unique email and a `password_hash` column. Hash with
   `argon2id`; do not write your own salt-and-hash loop.
2. Add a `sessions` table: hashed token, user id, `created_at`, `expires_at`,
   `revoked_at`. Index the hashed token.
3. Implement login: look up by email, verify the hash, create a session, return the
   raw token in a cookie with `HttpOnly`, `Secure`, and `SameSite`.
4. Implement logout: mark the session revoked and delete the client cookie. Verify
   the old token is rejected afterwards.
5. Implement the dependency that resolves a request to a user: reject missing,
   unknown, expired, and revoked tokens, all with the same response.
6. Test the four failure paths: wrong password, unknown email, expired session,
   token after logout. Each must fail closed and take a similar amount of time.
7. Test that the same password hashed twice produces different stored strings, and
   that both verify. That is the salt working.

## Stretch

Add a second factor with TOTP: store the secret encrypted at rest, require a code
after the password, and make the session record which factors were satisfied. Then
decide whether a stolen session token should require re-authentication for
sensitive operations, and implement one such gate.

## Traps

> [!WARNING]
> `sha256(password)` with a shared salt is not a password hash. It is fast by
> design, which is exactly wrong. Use a memory-hard function and let the library
> manage salts and parameters.

> [!WARNING]
> A session that is only a signed cookie cannot be revoked before it expires.
> Logout that deletes the cookie client-side leaves a valid token in an attacker's
> hands. Keep server-side state, or keep expiries very short.

> [!WARNING]
> Login that returns "no such user" for an unknown email and "wrong password" for a
> known one is a user enumeration oracle. Return one message and one status for
> both, and keep the timing comparable.
