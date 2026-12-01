---
day: 7
title: Logging and detection
minutes: 75
type: build
objective: Write one detection that fires on synthetic evidence and does not leak secrets.
cold_open: 2
done_when:
  - "`sec/detection.md` names the event, the fields, the threshold, and the false positives"
  - "`sec/detect.py` reads a log file and prints one alert per matching burst"
  - a benign burst and a malicious burst are both in `sec/test-events.log`, with the result explained
sources:
  - title: NIST SP 800-92 — log management
    url: https://csrc.nist.gov/pubs/sp/800/92/final
    kind: primary
  - title: MITRE ATT&CK — detection and analytics
    url: https://attack.mitre.org/
    kind: primary
  - title: OWASP — logging cheat sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
    kind: practice
---

## Why this matters

A log you cannot query is storage, and an alert nobody trusts is noise. Detection
is a contract: this event, this threshold, this time window, this response. Getting
the contract explicit is what turns "we should monitor that" into something a
person can test. It also lets you delete rules that never fire for a reason.

## The idea

Log the event, not the secret. Record who, what, when, where, and the outcome, plus
a correlation ID. Never record passwords, session tokens, full card numbers, or
the contents of a user's document. Sync clocks; a timeline built from three
unsynced hosts is fiction.

A detection has four parts: a data source, a condition, a window, and a response.
Write them down. Then write the false positives you expect before you tune it.

```text
source:   auth log, JSON fields user, src_ip, result
condition: result=failure for the same user from 5+ IPs in 10 minutes
window:   10 minutes, sliding
response: alert with user, IP list, first and last timestamp
```

## Build

1. Choose one event you can generate locally: failed logins, repeated 403s, a
   process starting from `/tmp`, or a DNS name resolving to a new address.
2. Write `sec/detection.md`: the four parts, the fields, the expected benign case,
   and the expected false positives.
3. Create `sec/test-events.log` with synthetic lines: one benign burst and one
   malicious burst. Do not use real usernames, IPs, or credentials.
4. Write `sec/detect.py` using only the standard library. It reads the log, groups
   by the key you chose, applies the window, and prints one line per alert with
   the evidence.
5. Run it. Tune until the benign burst does not fire and the malicious one does.
   Record both results.
6. Add one field that would make the alert more actionable, and one field you
   refuse to log because it is sensitive.

Do not build detection against a service you do not own. Synthetic logs are
enough for the contract.

## Stretch

Add a second condition that reduces false positives: a successful login after the
burst, or a new source ASN. Explain the trade between precision and recall in one
paragraph, with the alert volume you would accept.

## Traps

> [!WARNING]
> Logging the password or token "for debugging" creates a second secret store with
> weaker controls. Redact at the logger, not in the viewer.

> [!WARNING]
> A threshold without a window is not a detection. Five failures ever is not the
> same as five failures in ten minutes.

> [!WARNING]
> An alert with no owner and no response is a dashboard. Write who acts and what
> they do, even if the answer is "open a ticket".
