---
day: 8
title: Assemble the assurance pack
minutes: 120
type: project
objective: Assemble a six-part assurance pack and defend one control decision with evidence and its strongest counterargument.
done_when:
  - "`assurance/assurance-pack.md` has the six sections, and every risk, control, and evidence ID it references exists in its source file"
  - "the decision memo cites at least two evidence items, states the strongest counterargument, and gives a residual risk and review date"
  - "one unsupported claim is removed or marked unverified with the evidence that would close it, and a reader can trace decision to control to evidence in under five minutes"
sources:
  - title: NIST — Cybersecurity Framework 2.0
    url: https://www.nist.gov/cyberframework
    kind: primary
  - title: NIST SP 800-37 — Risk management framework
    url: https://csrc.nist.gov/pubs/sp/800/37/r2/final
    kind: primary
  - title: AICPA & CIMA — SOC 2 overview
    url: https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2
    kind: practice
---

## Why this matters

The assurance pack is the artifact you leave behind. A director, an auditor, or a client should be able to follow a claim to its evidence without you in the room. This is the course's proof: not that you know the vocabulary, but that your documents survive a stranger.

Fernbank has eight sessions of material by now: a risk statement, a policy, a control matrix, audit requests, an exception, a vendor questionnaire, and a register. The capstone is not a summary of them. It is the argument that connects them.

## The idea

An assurance pack is an argument in six parts: scope, risks, controls, evidence, exceptions, and one decision. Each part answers a question the reader will ask in order. What system and data are we talking about? What could go wrong? What are we relying on? How do we know it operated? What is still outside the line? What are we asking you to decide?

Traceability is the whole trick. Use one ID scheme across the pack: `R-` for risks, `C-` for controls, `E-` for evidence, `EXC-` for exceptions. A claim without an ID is an opinion. A control without evidence is a design intention.

```text
Claim:    Access to the EHR is reviewed quarterly.
Control:  C-04, detective, quarterly, IT lead.
Evidence: E-07 review tickets for Q1-Q4; E-08 leaver-to-disabled sample.
Test:     Re-performed ten leavers; all disabled within one business day.
Result:   Pass, with one exception, EXC-2026-001, on a legacy host.
```

The decision memo is the centrepiece. State the decision, the claim it rests on, the evidence, the strongest counterargument, the residual risk, the conditions, and the review date. The strongest counterargument is not a strawman; it is the objection a sceptical director would actually raise. If you cannot state it, you do not understand the decision yet.

Separate design from operation everywhere. A signed policy proves intent. A review ticket with a date proves the review happened. Both are useful; only one supports "the control operated".

## Build

1. Create `assurance/assurance-pack.md` with six numbered sections: scope and system, top risks, control summary, evidence index, exceptions, decision memo.
2. In scope, name the fictional system, the data it holds, and what is out of scope. Say plainly that Fernbank is fictional and no real records are used.
3. Pull the top three risks from the register. Do not restate all ten.
4. Summarise the controls that treat those risks and point to the evidence index. Each evidence row names the artifact, the period, the owner, and the result.
5. Include the exception that affects the decision, with its expiry and compensating control.
6. Write the decision memo: the decision, the claim, two evidence items, the strongest counterargument, residual risk, conditions, and review date.
7. Run the cross-reference check. Every ID must resolve; every claim must have evidence or be marked "unverified" with what would close it.
8. Red-team your own pack: find one claim that has no evidence, then remove it or mark it unverified with the artifact that would close it. Write one sentence explaining what changed.
9. Do the five-minute trace: start at the decision, follow the control ID, then the evidence ID. If you cannot do it in five minutes, the pack is not finished.

## Stretch

Write the two-sentence board summary: the decision, the residual risk, and the date you will return. Then write the question you expect the board to ask and the evidence you would bring to answer it.

## Traps

> [!WARNING]
> A scrapbook pack appends every document and never states the argument. The reader cannot tell what is being asserted, so the pack looks thorough and proves nothing.

> [!WARNING]
> Claiming operating effectiveness from design documents is the most common assurance failure. A policy, a screenshot of a setting, and a signed approval show intent; they do not show that the control ran every time.
