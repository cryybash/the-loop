---
day: 7
title: Auth and crypto primitives
minutes: 75
type: build
objective: Tell hash, encryption, and encoding apart, then break a weak token lab.
cold_open: 2
done_when:
  - the forged token is accepted by the vulnerable verifier and rejected by the fixed one, with both logs shown
  - you crack three MD5 passwords from a 200-word list and can state the guesses per second
  - the scrypt rebuild reports cost per hash and the projected cost of a 10-million-guess attack
sources:
  - title: OWASP WSTG — authentication and session testing
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
  - title: OWASP Cheat Sheets — password storage and JWT handling
    url: https://cheatsheetseries.owasp.org/
    kind: primary
  - title: PortSwigger Academy — authentication and JWT labs
    url: https://portswigger.net/web-security
    kind: practice
---

## Why this matters

Most authentication bugs are vocabulary bugs. Somebody calls base64 "encryption" and
ships a config file full of plaintext. Somebody hashes passwords with MD5 because it
looks like a hash, and the whole user table falls to a laptop GPU in an afternoon.
Somebody verifies a JWT's signature *after* reading its claims, and an attacker edits
the claims.

You will meet all three in real reports. Today you build the smallest version of each
in your own lab, break it, and then write the sentence that describes what the
primitive actually guarantees. That sentence is the finding, and it is also the fix.

## The idea

Ask three questions about any value that looks protected:

- Can I reverse it without a key? Then it is **encoding** (base64, hex, URL). It
  protects nothing; it only changes the alphabet.
- Can I reverse it with a key? Then it is **encryption** (AES-GCM, ChaCha20). It
  protects confidentiality, and only if the key is handled properly.
- Is it one-way? Then it is a **hash**. Fast hashes (MD5, SHA-256) are for integrity
  and lookup tables. Slow hashes (scrypt, bcrypt, argon2id) are for passwords,
  because the defender's only lever is cost per guess.

Then separate three jobs that get conflated: **authentication** (who you are),
**authorization** (what you may do), and **integrity** (nothing changed). A JWT
signature gives you integrity and, at best, a claim about identity. It does not
encrypt anything. The header and payload are base64url — readable by anyone holding
the token, which is why a token in a URL is a token in somebody's proxy log.

```python
import base64, hashlib, hmac, json

tok = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJib2IifQ.c2ln"
h, p, sig = tok.split(".")
dec = lambda s: json.loads(base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)))
print(dec(h))                    # {'alg': 'HS256', 'typ': 'JWT'} — plaintext
print(dec(p))                    # {'sub': 'bob'}                  — plaintext

salt = b"\x00" * 16
print(hashlib.md5(b"hunter2").hexdigest())      # fast on purpose: that's the bug
print(hashlib.scrypt(b"hunter2", salt=salt, n=2**14, r=8, p=1).hex()[:32])
print(hmac.compare_digest("HS256", "HS256"))    # compare in constant time
```

The last line is not decoration. Comparing signatures with `==` leaks, byte by byte,
how much of a guess was correct. `compare_digest` does not.

## Build

Work in `engagements/002/auth/`, inside the lab from session 1. Everything you
attack, you wrote.

1. `uv init` a project, then write `jwtlab.py`. It issues a token:
   `base64url(header) + "." + base64url(payload) + "." + base64url(HMAC-SHA256(secret,
   first_two_parts))`. Payload is `{"sub": "bob", "role": "user"}`. Print it.
2. Write `verify_naive(token)`: decode the header, read `alg` from it, and dispatch.
   Support `HS256` (check the signature) and `none` (return the claims without
   checking) — because that is exactly what a naive library does when it trusts the
   token to describe how it was signed.
3. Attack it. Flip `role` to `admin`, set `alg` to `none`, drop the signature. Your
   verifier should accept it and print `admin`. Save the token and the output as
   `evidence/forged.txt`.
4. Fix it: allowlist `["HS256"]`, reject anything else with a logged `alg_rejected`
   event, verify the signature over the exact received bytes *before* decoding the
   payload, and compare with `compare_digest`. Re-run the forged token. It must fail,
   and the log line must be there.
5. Password store, part one: `users.json` with three users and `md5(password)` as hex.
   Write a 200-entry wordlist including those three passwords. Loop, hash, compare,
   time it. Record guesses per second and time-to-crack per user. This is your
   "before".
6. Password store, part two: replace MD5 with `hashlib.scrypt(password, salt=os.urandom(16),
   n=2**14, r=8, p=1)`, store `scrypt$16384$8$1$<salt-hex>$<hash-hex>`, one salt per
   user. Re-run the cracker. Measure the cost per hash and project: at your measured
   rate, how long for ten million guesses? Put the number in the report, not a
   feeling.
7. Write the verdict table, one row per primitive: base64, AES-GCM, bcrypt/scrypt,
   HMAC-SHA256, JWT-HS256. Columns: reversible without a key, reversible with a key,
   provides integrity, what it is actually for. Fill it from what you observed, not
   from the paragraph above.
8. Add two counters to the verifier: `alg_rejected` and `auth_fail`, written as one
   JSON line each with a timestamp. Replay steps 3 and 5 and confirm both fire. You
   will reuse these lines in session 9.

## Stretch

Add `kid` (key ID) handling to the verifier: a map from `kid` to key, unknown `kid`
rejected. Then write the failure mode in three lines — if you had implemented `kid` as
a filename, `kid=../../etc/passwd` would be a path traversal in an authentication
path. Key rotation is a lookup table, never a filesystem path.

## Traps

> [!WARNING]
> Base64 is not encryption. Anyone with the string has the data; the only thing you
> have hidden is that it was readable. If a config or a token is "encrypted" with
> base64, the finding is "credentials in plaintext", not "weak crypto".

> [!WARNING]
> Never trust the token to tell you how it was signed. `alg: none` and the
> HS256-signed-with-an-RSA-public-key confusion both come from the same mistake:
> letting the attacker choose the verification algorithm. Allowlist it, then verify
> before you parse a single claim.

> [!WARNING]
> MD5 and single-pass SHA-256 are fast, and fast is the vulnerability. A GPU does
> billions of them per second; a per-user salt changes nothing about that. Use a
> memory-hard KDF with a work factor you measured, and write the measurement into
> the report so the fix is not a matter of taste.
