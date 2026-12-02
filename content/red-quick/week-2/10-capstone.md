---
day: 10
title: Lab engagement and report
minutes: 120
type: project
objective: Run a scoped lab engagement end to end and deliver a redacted report with detection evidence.
done_when:
  - "`red/10-capstone/engagement.md` names the authorising lab platform or VM owner, the exact range, the window, and the stop conditions"
  - the report has three findings with redacted evidence, CVSS vectors, and an owner for every remediation
  - "`red/10-capstone/refusals.md` records one out-of-scope host that was refused and never touched, and the detection appendix has two tested queries"
sources:
  - title: NIST SP 800-115 — Technical guide to information security testing and assessment
    url: https://csrc.nist.gov/pubs/sp/800/115/final
    kind: primary
  - title: OWASP — Web Security Testing Guide
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
  - title: TryHackMe — guided red-team and capstone labs
    url: https://tryhackme.com/
    kind: practice
---

## Why this matters

This is the engagement in miniature. You will not be judged on how deep you got;
you will be judged on whether every action was authorised, every claim has evidence,
and the person reading the report can act on it. That is the actual job. A shell
with no scope and no write-up is a liability, not a result.

## The idea

The engagement flow is a chain with a hard stop at the end:

```text
authorise -> scope -> recon -> scan -> access -> prove -> report -> clean up
```

Each arrow is a gate. No written scope, no packets. No evidence, no finding. No
cleanup, no closure. Time-box each phase before you start, and keep a running log
with timestamps. When the clock runs out, you write up what you have rather than
drifting into an unplanned host.

Use a lab you are entitled to use: a TryHackMe or Hack The Box Academy room under
its terms, GOAD on your own hardware, or local VMs you built. The authorisation is
the platform's terms plus your own written statement of the exact target range and
window. A public IP that happens to be vulnerable is not a lab.

Keep the engagement non-destructive. No persistence, no data destruction, no
denial of service, no testing of real people. If you encounter real personal data,
stop and record it; do not copy it into the report.

## Build

1. **Scope, 10 minutes.** Choose the lab and write `engagement.md` before any
   packet: authorising party, exact hosts or range, window, allowed techniques,
   denied techniques, stop conditions, and cleanup steps.
2. **Recon, 10 minutes.** Do a passive pass first. Write the exposure list with
   sources and confidence. Do not skip this because the scan is more fun.
3. **Scan, 10 minutes.** Run the guarded scan from session 3 against the lab range
   only. Save the command, output, and timestamps. Stop at the range boundary.
4. **Access, 40 minutes.** Take one path: a web finding, a credential finding, or an
   AD path. Stop at the first proof that demonstrates impact. Do not chain further
   just because you can.
5. **Evidence, 15 minutes.** For each of three findings capture the request or
   command, the response or output, the timestamp, and the affected asset. Hash the
   evidence files. Write one detection query that would have caught the activity.
6. **Report, 20 minutes.** Write the summary table, the three findings with CVSS
   vectors, the remediation owners, and a 150-word executive summary. Add the
   detection appendix with two queries you actually ran against lab data.
7. **Redact and verify, 5 minutes.** Replace hosts, users, and tokens. Run `grep`
   for the real values and for the lab domain. The shared copy must return nothing.
8. **Refusal and cleanup, 10 minutes.** Run the scope guard against one out-of-scope
   address, save the refusal in `refusals.md`, then stop listeners, delete uploaded
   files, reset lab accounts, and record the cleanup in the dossier.

## Stretch

If you used GOAD, add a short AD path section: the group nesting, the ticket
request, and the log event. If you used a web lab, add the fix as a code diff rather
than a sentence.

## Traps

> [!WARNING]
> Scope drift is fastest under a timer. A "quick look" at a neighbouring host or a
> public service is the one mistake that turns the whole engagement into an incident.

> [!WARNING]
> Leaving a listener, an uploaded file, or a lab credential behind is not a clean
> finish. Cleanup is part of the engagement, and the report should say it happened.
