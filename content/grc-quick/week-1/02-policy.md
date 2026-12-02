---
day: 2
title: A policy people can follow
minutes: 75
type: build
objective: Write a one-page access policy whose rules an auditor can test without asking you what they meant.
done_when:
  - "`policy/access-control-policy.md` is at most 600 words and has purpose, scope, roles, eight testable statements, an exception route, and a review date"
  - "every statement names a role, a population or system, and the evidence that would show compliance or violation"
  - "`policy/wording-review.md` rejects one vague statement and rewrites it with the missing elements named"
sources:
  - title: ISO/IEC 27001 — information security management
    url: https://www.iso.org/standard/27001
    kind: primary
  - title: NIST SP 800-53 — Security and privacy controls
    url: https://csrc.nist.gov/pubs/sp/800/53/r5/final
    kind: primary
  - title: CIS — Controls list
    url: https://www.cisecurity.org/controls/cis-controls-list
    kind: practice
---

## Why this matters

A policy is the cheapest control and the easiest to ignore. Fernbank has a forty-page template nobody has read, and nobody can say who approved the receptionist's access to the records system. The document exists; the rule does not operate.

One page that staff can follow and an auditor can test is worth more than a shelf of borrowed language. The policy is also where you decide, in advance, who may grant access and who may make an exception.

## The idea

Policies, standards, and procedures are different instruments. A **policy** states a rule, who it applies to, and why. A **standard** puts a number or threshold on it: review every quarter, eight characters, one business day. A **procedure** is the click path or the ticket template. Mixing all three produces a document that is too long to read and too vague to test.

The test for a policy statement is simple: can you imagine two artifacts, one proving compliance and one proving violation? If not, the statement is decoration.

```text
Weak:     Access must be secure.
Testable: The EHR system owner approves each role grant in writing;
          the IT lead reviews all active roles quarterly and records removals.
Evidence: approval tickets, quarterly review export, removal tickets.
```

Scope does real work. "All staff" is not a scope if the clinic also has contractors, locums, and a cleaning company with a badge. Name the populations and the systems, and say what is out of scope. Then give people a legitimate route to ask for a deviation; a policy with no exception path does not prevent exceptions, it hides them.

## Build

1. Create `policy/access-control-policy.md`. Put the owner role, version, and next review date at the top, and keep the whole document under 600 words.
2. Write purpose in two sentences, then scope: which roles and which systems are covered, and one explicit exclusion.
3. List the roles that can grant, approve, review, and remove access. A role, not a person's name.
4. Write eight statements. Each must name who does what, to which system or population, under what condition, and the evidence it leaves.
5. Add a break-glass path: emergency access can be granted by the on-call clinician, is logged, and is reviewed within one business day.
6. Point to `exceptions/` for deviations, and state who approves them and the maximum duration.
7. In `policy/wording-review.md`, quote one vague statement, name the missing role, object, condition, and evidence, then write the testable replacement.

## Stretch

Turn one policy statement into a standard with a number, and one into a procedure with numbered steps. Note which document each belongs in and why the policy should not contain either.

## Traps

> [!WARNING]
> Copying a template from another organisation imports scope you do not have and systems you do not run. The policy looks mature and is unowned. Borrow structure, not facts.

> [!WARNING]
> A policy that forbids everything with no exception route produces shadow access and informal workarounds. The exception process is part of the control, not a loophole in it.
