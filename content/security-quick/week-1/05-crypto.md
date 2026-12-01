---
day: 5
title: Crypto primitives
minutes: 90
type: build
objective: Choose the right primitive for integrity, authenticity, and confidentiality, and name the misuse.
cold_open: 1
done_when:
  - "`sec/crypto-notes.md` maps four jobs to four primitives with one misuse each"
  - "`sec/verify.py` proves a hash, an HMAC, and a signature check with fixed test vectors"
  - the report explains why a hash is not a MAC and a MAC is not a signature
sources:
  - title: NIST — cryptographic standards and guidelines
    url: https://csrc.nist.gov/projects/cryptographic-standards-and-guidelines
    kind: primary
  - title: RFC 8446 — TLS 1.3
    url: https://www.rfc-editor.org/rfc/rfc8446.html
    kind: primary
  - title: Cryptopals — crypto challenges
    url: https://cryptopals.com/
    kind: practice
---

## Why this matters

Most crypto incidents are not broken algorithms. They are the wrong primitive,
a reused nonce, a comparison that leaks timing, a hash used as a password store,
or a homemade protocol. You do not need to implement AES to review a design. You
need to know which job each primitive does and refuse the ones that do not fit.

## The idea

Four jobs, four tools:

- **Integrity**: a hash (SHA-256) detects accidental change. It has no key, so
  anyone can recompute it.
- **Integrity plus authenticity**: a MAC (HMAC-SHA-256) uses a shared key. Both
  sides can produce it, so it cannot prove which one did.
- **Authenticity to a third party**: a signature (Ed25519, ECDSA) uses a private
  key to sign and a public key to verify.
- **Confidentiality**: authenticated encryption (AES-GCM, ChaCha20-Poly1305)
  protects the data and detects tampering. A bare block cipher does not.

```python
import hashlib, hmac
h = hashlib.sha256(b"data").hexdigest()
m = hmac.new(b"key", b"data", hashlib.sha256).hexdigest()
hmac.compare_digest(m, m)          # constant-time comparison
```

Never invent a construction from a hash and a key. Use HMAC or a modern AEAD.
Never reuse a nonce with the same key in GCM or ChaCha20-Poly1305. Compare secrets
with a constant-time function. For passwords, use Argon2id, scrypt, or bcrypt, not
SHA-256.

## Build

1. Write `sec/verify.py` using only the standard library. It must:
   - compute a SHA-256 digest for a fixed input and compare it with a known vector;
   - compute an HMAC-SHA-256 and show that changing one byte of the message or key
     changes it;
   - verify a signature. Use `openssl` to generate a key and sign a file, then call
     `openssl dgst -verify` from the script, or use `cryptography` if it is already
     installed.
2. Write `sec/crypto-notes.md` mapping the four jobs to primitives. For each, give
   one misuse and the symptom you would see in review.
3. Add a section on TLS: what it gives you (confidentiality, integrity, server
   authentication), what it does not (client authentication by default, endpoint
   security, application authorization).
4. Explain why `hash(secret + message)` is not a safe MAC and what to use instead.
5. Run the script from a clean shell and record the output in the notes.

Do not use real secrets. Use generated test keys and delete them when done.

## Stretch

Break the comparison: write a naive `==` check and a constant-time check, then
explain why the timing difference is hard to measure locally but still matters for
remote attackers. Do not build a timing attack against a service you do not own.

## Traps

> [!WARNING]
> Encryption without authentication can be modified in transit. Use an AEAD mode
> or combine encryption with a MAC correctly; do not invent the combination.

> [!WARNING]
> A nonce is not a secret, but it must be unique per key. Reuse in GCM leaks the
> authentication key and can expose plaintext.

> [!WARNING]
> A signature proves possession of a private key, not that the content is true or
> safe. Verify what was signed and whether the signer is trusted for that purpose.
