---
day: 5
title: Scanning and enumeration
minutes: 90
type: build
objective: Turn a port list into a service map and a prioritised target list.
build: >-
  Run a staged nmap workflow (`-sn`, `-sS`, `-sV`, `-sC`, then targeted scripts) against your lab
  segment and write `scan-report.md` with the flags, what each stage added, and the top three targets.
done_when:
  - "the report states which flags you used, why, and what `-T4` cost you in noise"
  - "every open port has a service, a version, and a hypothesis about what it enables"
  - "the scan targeted only in-scope addresses, with the ROE line and target file quoted"
sources:
  - title: "Nmap book — the full methodology"
    url: https://nmap.org/book/
    kind: primary
  - title: "Hack The Box Academy — enumeration paths"
    url: https://academy.hackthebox.com/
    kind: practice
  - title: "TryHackMe — guided scanning rooms"
    url: https://tryhackme.com/
    kind: practice
---

## Why this matters

A port list is not a finding. `22/tcp open ssh` tells a client nothing they can act on,
and it tells you nothing about where to spend the next hour. The work is turning
states into services, services into versions, and versions into hypotheses about what
is reachable from where.

This is also the session where noise becomes visible. Every packet you send is a log
line on the target and a possible alert in somebody's SIEM; the scan that finishes in
thirty seconds because of `-T4` is not free.

## The idea

Scanning is a funnel, and each stage exists to make the next one smaller.

1. **Discovery** (`-sn`) — which addresses answer at all. Cheap, and it keeps the later
   stages from spraying a dead range.
2. **Port state** (`-sS` or `-sT`, `-p-` if you must) — open, closed, or filtered. Filtered
   means no answer or an explicit reject from a middlebox; it is not the same as closed,
   and it is the state that produces most wrong conclusions.
3. **Service and version** (`-sV`) — probe what answered and read the banner. Version
   detection is a guess with a confidence label; treat it as such.
4. **Targeted scripts** (`-sC`, then specific `--script` names) — ask the service
   questions you already have a hypothesis about. This is not a fishing expedition.

```bash
nmap -sn -iL targets.txt -oA out/01-discovery
nmap -sS -p- --min-rate 500 -iL out/01-discovery.gnmap -oA out/02-ports
nmap -sV -sC -p 22,80,443 10.10.10.20 -oA out/03-services
```

Put every in-scope address in `targets.txt` by hand from the RoE. Do not build it from
a route table, a neighbour cache, or a `/24` — the file is a copy of the authorization,
and the scan reads the authorization.

## Build

1. Quote the RoE target line and window at the top of `scan-report.md`. Write
   `targets.txt` from that line, one address per line, then `wc -l` it and check the
   number against the RoE by eye.
2. Run discovery and save all three output formats (`-oA`). Note how many addresses
   answered and whether any address answered that you did not expect. An unexpected
   host is a scope question, not a bonus target.
3. Run the port stage against live hosts only. Record the timing template, the reason
   for it, and the elapsed time. If you use `-T4`, note what it does: shorter timeouts
   and retries, which converts slow answers into "filtered".
4. Re-run any host with filtered ports at a slower template before you draw a
   conclusion. A port that appears open on the second pass and filtered on the first was
   never filtered; it was dropped.
5. Run version detection on the open ports. For each port record the service, the
   version string, the confidence nmap reports, and your own read of the banner.
6. Pick the three services with the most plausible path forward and write one paragraph
   each: what it is, who should be able to reach it, what an attacker would try first,
   and what evidence you would need before claiming it is exploitable. Speculation is
   allowed here only if it is labelled as a hypothesis.
7. Run one targeted script only after you can state the hypothesis it tests. Record what
   the script asked and what came back; do not run the `vuln` category and paste the
   output as findings.
8. Write the "what each stage added" section: one line per stage, the count of new facts.
   If a stage added nothing, say so — that is a result, and it argues for a cheaper next
   scan.
9. Add a noise appendix: the target's view of you. Check the web server log and
   `auth.log` on the lab target for the scan's traces, and note which stage produced the
   most entries.

## Stretch

Repeat the port stage with `-T2` and compare the port states and elapsed time. Then write
the paragraph a client needs: which timing template you would use on a production
network, and what you would tell their SOC before starting. The answer is not "faster".

## Traps

> [!WARNING]
> `-T4` and `-T5` shorten timeouts, so a slow service looks filtered. The conclusion
> "port 8443 is closed" is then wrong, and every downstream hypothesis built on it is
> wrong too. Confirm ambiguous states with a slower pass before you publish them.

> [!WARNING]
> `-p-` against a range you did not mean to include is both slow and loud, and it is the
> fastest way to scan an out-of-scope gateway. Derive the target file from the RoE, then
> check it, then scan. Never let nmap pick targets from a subnet expression.

> [!WARNING]
> Version detection is a banner guess. A service can lie, a proxy can answer for
> something else, and a backported patch leaves the old version string in place. Write
> "reports as nginx 1.18" rather than "is nginx 1.18".
