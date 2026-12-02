---
day: 6
title: Triage an alert in fifteen minutes
minutes: 75
type: build
objective: Take three alerts from a capture to written dispositions, each backed by evidence a peer can rerun.
done_when:
  - "`case/06-alerts.md` holds three alerts, each with a disposition, a UTC timeline, one reproducible filter, and the frame that supports the decision"
  - at least one alert is closed as benign true positive, and the discriminator that separated it from the malicious story is named
  - every record carries the capture hash and the exact command, so a peer reproduces the same frames without asking you
sources:
  - title: NIST SP 800-61 Rev. 3 — Incident response recommendations
    url: https://csrc.nist.gov/pubs/sp/800/61/r3/final
    kind: primary
  - title: MITRE ATT&CK — technique vocabulary for what fired
    url: https://attack.mitre.org/
    kind: primary
  - title: malware-traffic-analysis.net — public exercise captures
    url: https://www.malware-traffic-analysis.net/
    kind: practice
---

## Why this matters

A tier-one queue is a decision problem under a clock, not a research problem. The
output is a disposition with a trail: what fired, what you checked, what you ruled
out, and the next step. That trail is the only auditable part of the job.

## The idea

An alert is a claim, not a fact. Four questions, in this order: what fired and on
which entity; is the telemetry trustworthy; what would this look like if benign;
what is the cheapest check that separates the two stories.

Dispositions are a closed vocabulary, and using it precisely is half the work:

- **True positive** — happened and was not wanted.
- **Benign true positive** — happened and was expected; the rule is noisy, not wrong.
- **False positive** — the rule misfired; the behaviour did not happen.
- **Inconclusive, escalate** — the data cannot separate the stories.

Network triage adds an edge host triage lacks: direction. A server opening an
outbound connection to a rare address is a different finding from the same bytes
arriving inbound, and only the capture tells you which happened.

```text
alert:      outbound TLS to a new host from a file server
entity:     10.0.0.12 -> 203.0.113.9:443   fired_at: 2026-04-02T09:14:07Z
telemetry:  pcap full, 09:12-09:20; no host logs for this window
benign:     backup agent uploading to a new endpoint
discriminator: SNI, cert issuer, bytes-out/bytes-in ratio
evidence:   frame 812 (ClientHello), frame 903 (5.1 MB response)
disposition: inconclusive -> escalate
```

## Build

1. Pick one capture you may analyse. Write three alert texts as if a sensor
   produced them: one malicious, one benign, one ambiguous, all based on flow
   metadata rather than traffic you have already read.
2. Hash the capture and put the hash, your timezone, and the tool versions at the
   top of `case/06-alerts.md`. Note the capture's UTC start time.
3. Before opening any packet, write for each alert the entity, the benign story,
   and the one check that would separate the stories. Commit to this prior.
4. Run the check, record the filter, frame numbers, and result. If it is
   inconclusive, take the next cheapest check and record that too.
5. Decide within fifteen minutes per alert. Record disposition, one evidence
   pointer, and a confidence of low, medium, or high.
6. For the escalated one, write the exact question the next tier must answer and
   the data they need. "Suspicious traffic" is not a question.
7. Correct any wrong prior in place: the wrong hypothesis and the evidence that
   killed it beat a tidy record.

## Stretch

Take the noisy alert and write the tuning note its owner needs: a threshold, an
allowlist, or a field the rule should have used. Estimate what it would have
suppressed among your other two, and whether it would hide the escalated one.

## Traps

> [!WARNING]
> Capture timestamps are UTC; your terminal, SIEM, and ticket are probably not.
> Normalise before you build a sequence, or you will invent an attack at four in
> the morning and a benign login after it.

> [!WARNING]
> A screenshot without its filter is not evidence, and a copied packet summary is
> not either. If a reviewer cannot rerun the command against the hashed file, the
> record is an opinion.
