---
day: 29
title: Runbooks and handover
minutes: 90
type: build
objective: Write a runbook that a stranger can follow to start, check, and recover the lab host.
build: 'Write a runbook for the service and host you built: purpose, owner, start/stop, health, logs, common failures, rollback, and escalation. Have someone follow it with the notes closed.'
done_when:
- every command has an expected result
- the rollback is tested and the result recorded
- the reader completed the runbook without asking a question
sources:
- title: NIST SP 800-123 — server security
  url: https://csrc.nist.gov/pubs/sp/800/123/final
  kind: primary
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
- title: Linux Foundation — Introduction to Linux
  url: https://training.linuxfoundation.org/training/introduction-to-linux/
  kind: practice
---

## Why this matters

The host you built is only as good as the document that lets someone else run it.
At 02:00 the on-call does not want architecture, they want the command that
restarts the service and the output that means it worked. A runbook is that
document: short, tested, with an expected result for every command and a rollback
that someone has actually performed. Writing it is also the best audit of your own
setup, because every step you have to remember is a gap.

## The idea

A runbook is organised around tasks, not around the system. The reader arrives
with a symptom and needs the shortest safe path to a decision. Each command has an
expected result, so the reader can tell "it worked" from "it did nothing". Each
failure mode has a first action and an escalation point. Rollback is a tested
procedure, not a sentence.

```markdown
**Start and stop**
systemctl start app.service
# expect: active (running) within 10 s; `systemctl is-active` prints active

**Health**
curl -fsS http://127.0.0.1:8080/healthz
# expect: HTTP 200 and {"ok":true}; a 503 means the database is unreachable

**Logs**
journalctl -u app.service -n 50 --no-pager
# expect: recent request lines; look for "panic" or repeated restarts
```

The test of a runbook is a reader who has not seen the host, with your notes
closed, completing it without asking a question. Every question they ask is a
missing step or a missing expected result.

## Build

1. Write `ops/runbook.md` with these sections: purpose and owner, what the service
   does, start, stop, restart, health check, logs, common failures, rollback,
   escalation, and review date.
2. For every command, add the expected result as a comment or a line beneath it.
   Include the command that *proves* it worked, not just the command that acts.
3. List at least three common failures with a symptom, a first check, and a first
   action. Use failures you have actually seen in this course.
4. Write the rollback as numbered steps with the command that confirms the
   rollback succeeded.
5. Test the rollback for real and record the time it took.
6. Hand the runbook to someone who has not used the host. Have them start, check,
   break, and recover the service with your notes closed. Record every question.
7. Fix the gaps, re-test, and save the final version with the date and the owner.

## Stretch

Add a one-page "first five minutes" card at the top: three commands, three
expected outputs, and the escalation contact. Explain why the card is the part
people will actually read.

## Traps

> [!WARNING]
> A command without an expected result cannot be verified, so the reader either
> skips it or assumes success. "Run `systemctl restart app`" is half a step; add
> what `active (running)` and a working health check look like.

> [!WARNING]
> A rollback that has only been described is a wish, and a runbook with no owner
> or review date is stale the day it ships. Test the rollback, date the document,
> name the owner, and treat a failed test as a bug in the runbook rather than in
> the reader.
