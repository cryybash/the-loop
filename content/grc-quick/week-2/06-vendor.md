---
day: 6
title: Ask a vendor for evidence
minutes: 75
type: build
objective: Build a vendor questionnaire whose answers can be verified against artifacts, not assurances.
done_when:
  - "`vendors/ehr-vendor-questionnaire.md` has twelve questions, each naming the artifact requested and an acceptance test"
  - "one vague question is rejected and rewritten, and at least one answer is rated claimed rather than verified because the artifact is missing"
  - "one GDPR Article 28 processor term is requested with a concrete acceptance test"
sources:
  - title: NIST SP 800-161 — Cybersecurity supply chain risk management
    url: https://csrc.nist.gov/pubs/sp/800/161/r1/final
    kind: primary
  - title: GDPR Article 28 — Processor obligations
    url: https://gdpr.eu/article-28-processor/
    kind: primary
  - title: NIST — Privacy Framework
    url: https://www.nist.gov/privacy-framework
    kind: practice
---

## Why this matters

Fernbank can outsource processing but not the duty. The records vendor holds the patient data; the clinic still answers to patients, the regulator, and its insurer. A vendor's confidence is not evidence, and a signed contract is not proof that the service works the way the contract says.

The questionnaire is where you decide what you will accept as proof before the vendor answers. Without that, every "yes" becomes a pass and every risk becomes a feeling.

## The idea

Vendor assurance has a hierarchy. An independent report, such as a SOC 2 Type II, is strong evidence for the controls in its scope and period. A certification is useful if you read its scope. A penetration-test summary is a snapshot. A completed questionnaire is self-attestation. A verbal assurance is a conversation.

Read the artifact, not the badge. For a SOC 2 report, check the scope, the period, the service covered, the auditor's opinion, and the exceptions. A report for the vendor's payroll product says nothing about the EHR. A report that ends before the incident you care about needs a bridge letter.

Ask for the evidence, not the feeling.

```text
Weak:   Do you encrypt patient data?
Strong: Provide the encryption standard and key-management policy for data
        at rest in the EHR production environment, plus the last configuration
        test result. Accept: AES-256, keys in a managed KMS, test within 12 months.
```

Rate each answer **verified**, **claimed**, or **missing**. "Claimed" is a finding: the vendor says it, but you have not seen the artifact. For a processor, Article 28 also requires terms on breach notification, subprocessor authorisation, deletion or return, and assistance with the clinic's own obligations.

## Build

1. Create `vendors/ehr-vendor-questionnaire.md` with twelve questions.
2. Group them: data handling, access, encryption, logging, incidents, subprocessors, backups, deletion, certification, breach notice, audit rights, continuity.
3. For each row, write the question, the artifact requested, the acceptance test, a sample answer labelled as the exercise vendor's response, and the rating. The answers are invented for the exercise, not taken from a real vendor.
4. Add one rejected question — "Are you secure?" — and rewrite it into a request for a specific artifact.
5. Mark one answer "claimed" because the artifact is missing, and name what would upgrade it to verified.
6. Include at least one Article 28 term: breach notification without undue delay, subprocessor approval, or deletion on exit. Give it an acceptance test with a number or a named document.

## Stretch

Take one vendor claim and design a verification that does not depend on the vendor's cooperation: a configuration check, a contract clause with an audit right, or a customer reference question that asks for an incident date rather than an opinion.

## Traps

> [!WARNING]
> Treating SOC 2 as a pass-fail badge hides the important parts: scope, period, exceptions, and whether the service you buy is covered at all. Read the report's boundaries before you cite it.

> [!WARNING]
> A questionnaire answered only by the vendor is self-attestation. If every row is "yes" and no artifact is attached, you have measured confidence, not control.
