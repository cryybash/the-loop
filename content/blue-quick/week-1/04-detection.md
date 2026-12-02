---
day: 4
title: Detection logic and precision
minutes: 75
type: build
objective: Write one Sigma rule and measure its precision and recall against a labelled synthetic event set.
done_when:
  - "`detection/rule.yml` is valid YAML with title, id, status, logsource, detection, and falsepositives"
  - "`python3 detection/eval.py` prints TP, FP, FN, precision, and recall over at least 40 labelled events"
  - the benign admin burst is not alerted while the malicious burst is, and you state the alert volume you would accept
sources:
  - title: SigmaHQ — Sigma rule repository
    url: https://github.com/SigmaHQ/sigma
    kind: primary
  - title: Sigma specification — rule format
    url: https://github.com/SigmaHQ/sigma-specification
    kind: primary
  - title: detection.fyi — Sigma rule search
    url: https://detection.fyi/
    kind: practice
---

## Why this matters

A detection is a small program that makes a decision about every event, forever.
Most of the craft is not the condition; it is deciding what the rule must not fire
on, and the cost when it does. Precision and recall turn "this seems good" into a
number you can defend.

## The idea

For a labelled set, four counts: true positives (alerted and malicious), false
positives (alerted and benign), false negatives (missed and malicious), true
negatives (quiet and benign). Then:

```text
precision = TP / (TP + FP)      when it fires, how often is it right?
recall    = TP / (TP + FN)      of the malicious events, how many did it catch?
```

Precision is the analyst's workload; recall is the attacker's freedom. You cannot
maximise both, so write down the trade: perfect recall at 200 alerts a day is an
outage in the SOC.

Sigma is a portable rule format, not an execution engine. Implement the subset you
use — logsource, field matches, condition — in about forty lines of Python to see
what a real backend interprets.

```yaml
title: Encoded PowerShell from an Office parent
id: 6f1c2b7e-lab-only
status: experimental
logsource: {category: process_creation, product: windows}
detection:
  selection: {Image|endswith: '\powershell.exe', CommandLine|contains: '-EncodedCommand'}
  filter_maintenance: {ParentImage|endswith: '\backup-agent.exe'}
  condition: selection and not filter_maintenance
falsepositives: [Signed backup agents that encode wrapper arguments]
```

## Build

1. Create `detection/events.jsonl` with 40+ labelled synthetic process events: a
   benign admin burst of encoded commands, a malicious burst, and ordinary noise.
2. Write `detection/rule.yml` using the Sigma shape above. Keep the condition to
   `selection and not filter_maintenance` so your evaluator stays small.
3. Write `detection/eval.py` with PyYAML. Implement only `endswith`, `contains`,
   and exact matches. Print the confusion matrix and both metrics.
4. Run it, add the maintenance filter, re-run, and record both scores in
   `detection/results.md`.
5. Compute alert volume at 50k events/day and decide whether to ship.
6. Test on five held-out events once and report that score separately.

## Stretch

Add a threshold variant: five encoded invocations per host per ten minutes.
Measure it, then explain what it misses using the events it dropped.

## Traps

> [!WARNING]
> `CommandLine|contains: '-enc'` also matches `-Encoding utf8`, a completely
> normal PowerShell argument. Match the token you mean, or anchor on the argument
> boundary.

> [!WARNING]
> A rule tuned on the events you wrote learned your generator. If every malicious
> sample shares the same parent and path, the score measures the test set, not the
> behaviour. Hold out events, and include a benign event that matches the
> malicious one in every field except the discriminator.
