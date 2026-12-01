---
day: 3
title: Identity and authentication
minutes: 75
type: build
objective: Review a login flow for the four ways authentication fails, and write the fix for each.
cold_open: 1
done_when:
  - "`sec/auth-review.md` covers credential storage, session handling, recovery, and MFA"
  - each finding names the exact check that would catch a regression
  - one weak password policy is replaced with a length-first policy and a reason
sources:
  - title: NIST SP 800-63B — digital identity guidelines
    url: https://pages.nist.gov/800-63-3/sp800-63b.html
    kind: primary
  - title: OWASP — authentication cheat sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
    kind: primary
  - title: PortSwigger — authentication labs
    url: https://portswigger.net/web-security/authentication
    kind: practice
---

## Why this matters

Authentication is the one control that stands between an anonymous request and
someone else's data. It is also where teams make the same four mistakes: storing
passwords reversibly, letting a session outlive its purpose, making recovery weaker
than login, and treating MFA as a checkbox. A short review of those four catches
more real risk than a long list of exotic attacks.

## The idea

Authentication answers "who are you", and identity is a claim backed by evidence.
Passwords are one factor; a hardware key is another; a device posture can be a
third. Factors should be independent: two passwords are not two factors.

Store passwords with a memory-hard, salted hash (Argon2id, scrypt, or bcrypt with
an appropriate cost), never with a reversible cipher or a fast hash. A session
token is a bearer credential: random, high entropy, scoped, expiring, and revoked
on logout and privilege change. Recovery is authentication by another route; it
must not be easier to abuse than the front door.

```text
login:     identify -> verify -> issue session
session:   random 128+ bits, HttpOnly, Secure, SameSite
recovery:  out-of-band proof, single use, short expiry, notify
MFA:       something you have + something you know or are
```

## Build

Pick a login flow you own or a lab app.

1. Write `sec/auth-review.md` with four sections: credential storage, session
   handling, recovery, MFA.
2. For each, record what the app does, the failure mode, and the fix. Cite the
   configuration or code path, not a guess.
3. Check the password policy. Replace composition rules ("one upper, one symbol")
   with a length floor, a breached-password check or blocklist, and no forced
   rotation. Explain the trade.
4. Check session expiry, cookie flags, logout invalidation, and what happens after
   a password change.
5. Check recovery: token entropy, single use, expiry, and whether it notifies the
   account owner.
6. Add one automated check per finding: a test, a config assertion, or a script
   that fails when the setting regresses.

If you are reviewing a third-party app, only inspect flows you are allowed to use.
Do not attempt account takeover on an account you do not own.

## Stretch

Design a passkey or hardware-key login for the same app. Name what changes in
recovery and what new support burden appears. Explain why "something you have"
is not automatically phishing-resistant.

## Traps

> [!WARNING]
> SHA-256 with a salt is still a fast hash. It is cheap to brute-force at scale.
> Use a password-hashing function designed for the job.

> [!WARNING]
> A JWT that cannot be revoked is a session that outlives logout. Either keep a
> revocation list or use opaque server-side sessions.

> [!WARNING]
> Security questions are a second password with a smaller search space. Prefer
> out-of-band recovery or a recovery code you generated and stored.
