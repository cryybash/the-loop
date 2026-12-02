---
day: 5
title: Credential attacks
minutes: 75
type: build
objective: Run a bounded credential test against a lab service and turn the result into a password policy and a detection query.
done_when:
  - "`red/05-credentials/attempt-log.md` lists the lab host, account set, three-password spray, lockout threshold, and stop time"
  - "`red/05-credentials/policy.md` maps three NIST SP 800-63B requirements to concrete settings and rejects one common rule with a reason"
  - "`red/05-credentials/detect.py` flags five failures from one source and stays quiet on a single mistyped password"
sources:
  - title: NIST SP 800-63B — Digital identity guidelines, authentication
    url: https://pages.nist.gov/800-63-3/sp800-63b.html
    kind: primary
  - title: MITRE ATT&CK — Brute Force
    url: https://attack.mitre.org/techniques/T1110/
    kind: primary
  - title: TryHackMe — password attacks and Windows authentication rooms
    url: https://tryhackme.com/
    kind: practice
---

## Why this matters

Credentials are still the cheapest way into most networks, and the defence is not
only a stronger password. It is a combination of length, a blocklist, rate limiting,
lockout that does not become a weapon, and detection that notices a spray before an
account falls. Testing this in a lab teaches you which control actually stops which
attack, and which one just annoys users.

## The idea

Four attacks get called cracking. Online guessing tries many passwords against one
account. Spraying tries a few common passwords across many accounts, under the
lockout threshold. Stuffing replays breach pairs. Offline cracking attacks a hash
with no rate limit except hardware.

Online attacks are constrained by lockout, throttling, MFA, and network position.
Spraying exists because one attempt per account per window can test a whole
organisation without locking anyone out. The defence is not 90-day rotation. NIST
SP 800-63B favours length, a blocklist, no forced rotation, and rate limiting with
MFA. Composition rules push people toward predictable patterns.

Detection must separate a mistype from a campaign. One failed login is normal; many
accounts failing from one source is a spray, and many failures against one account
is brute force. Both differ from a successful login after a long session.

```python
import csv, collections
rows = list(csv.DictReader(open("auth.csv")))
fails = collections.Counter(r["src"] for r in rows if r["result"] == "fail")
for src, n in sorted(fails.items()):
    if n >= 5:
        print(f"spray-like: {src} produced {n} failures")
```

Tune the threshold to the lab's baseline. Five is a starting point, not a law.

## Build

1. Use a lab service with at least five accounts: a TryHackMe or Hack The Box
   Academy room, or a local VM with test users you created. Never use real accounts.
2. Read the lab's lockout policy and write the threshold in `attempt-log.md`. Plan
   to stop at threshold minus one attempt per account, then wait out the window.
3. Build the account list from the lab's provided list only. Do not scrape names or reuse a breach list.
4. Run a three-password spray with a delay, using the lab's login form or a tool the lab provides. If you use hydra, point it only at the lab host and record the command.
5. Log every attempt: timestamp, account, result, and the remaining lockout budget.
   Stop when the budget is reached, even if you have passwords left.
6. Write `policy.md`: propose a minimum length, a blocklist check, no forced
   rotation, rate limiting, and MFA. Reject one common rule, such as 90-day rotation
   or symbol composition, and explain what it causes.
7. Write `detect.py` from the snippet and test it on two synthetic CSVs: one with a
   single failure and one with six failures across different accounts.
8. Add a detection for one account with many failures and explain why the two queries answer different questions.

## Stretch

Add two source addresses to the synthetic log and show why a per-source threshold
misses a distributed spray. Propose a per-account plus per-source correlation.

## Traps

> [!WARNING]
> Spraying without checking the lockout threshold is a denial-of-service against
> the lab. The control you are testing becomes the damage you cause.

> [!WARNING]
> Hashes from a real breach, or passwords reused from your own accounts, do not
> belong in a lab exercise. Use only credentials the lab generated for you.
