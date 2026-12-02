---
day: 10
title: Investigate, detect, report
minutes: 120
type: project
objective: Turn one capture into a timeline, an indicator set, a tested detection, and a report that states its limits.
done_when:
  - "`report/investigation.md` covers scope, timeline, flows, findings, and limitations, and every claim points at a frame, a flow, or a hash"
  - "`detection/rule.yml` is a Sigma rule and `detection/test.sh` exits zero, matching the malicious capture and returning nothing on the benign one"
  - every indicator carries a confidence and its source frame, and the report names at least one claim the capture cannot support
sources:
  - title: SigmaHQ — Sigma rule specification and repository
    url: https://github.com/SigmaHQ/sigma
    kind: primary
  - title: MITRE ATT&CK — technique mapping for the detection
    url: https://attack.mitre.org/
    kind: primary
  - title: The DFIR Report — intrusion write-ups with network evidence
    url: https://thedfirreport.com/
    kind: practice
---

## Why this matters

This is the loop the other nine sessions were parts of: a question, the evidence
that answers it, a detection that catches it next time, and a report someone can
act on without you in the room — and it shows judgement rather than recall.

## The idea

An investigation is an argument. Start with a question narrow enough to be wrong:
"did this host download an executable, and did it run?". Then evidence in time
order, then claims with a confidence, then limitations — not an apology, but the
boundary of what the evidence supports.

A detection is a hypothesis with a test. The rule says "if these fields look like
this, alert"; the test says "this capture matches, that one does not". Without the
second you have written a sentence, not a detection. Keep them in one directory
and run the test every time you touch the rule.

```yaml
title: DNS TXT query observed
logsource: {product: zeek, service: dns}
detection:
  selection: {qtype_name: TXT}
  condition: selection
level: experimental
```

Sigma is portable description, not an executable. The executable half is the
`tshark` predicate in `test.sh`, kept in step by hand — say so in the report.

## Build

1. **0–15 minutes, scope.** Pick one public exercise capture plus a benign capture
   from your own machine, and hash both. Write the question and three things a
   capture cannot tell you.
2. **15–40, timeline and flows.** Build the UTC timeline and flow table from
   session 8. Mark first contact, first transfer, last packet; name endpoints.
3. **40–55, findings.** Write three to five claims, each with a frame, flow, or
   hash, and a confidence. Carve transferred objects and hash them: the bytes
   prove transfer, never execution.
4. **55–80, detection.** Write the Sigma rule for what you would want alerted next
   time, then `detection/test.sh`: the equivalent `tshark -Y` filter must return
   rows on the malicious capture and nothing on the benign one.
5. **80–100, adversarial pass.** Make your own detection fail: different port,
   different SNI, chunked upload, renamed object. Each failure is a rule change or
   a documented limitation. Keep both.
6. **100–120, report.** Five sections: scope, timeline, findings with confidence,
   detection and its test result, limitations and next steps. Include both hashes,
   the tool versions, and the exact commands. Nothing in the report may cite
   evidence that is not in the repository.

## Stretch

Map each finding to an ATT&CK technique and mark where the mapping is a guess.
Then write the manager's paragraph: what happened, what it means, what you
recommend, what you are still unsure about — in that order.

## Traps

> [!WARNING]
> Infrastructure is not identity. A shared IP, a hosting ASN, or a JA3 hash fits a
> hundred unrelated actors. Attribute behaviour and tooling, and put a confidence
> next to every attribution or leave it out.

> [!WARNING]
> A detection tuned on one capture is a memory of that capture. Test on the benign
> file, then a second benign file, and record the false positives. Shipping a rule
> with an unmeasured FP rate teaches the next analyst to ignore your alerts.
