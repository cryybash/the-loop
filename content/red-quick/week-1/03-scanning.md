---
day: 3
title: Active scanning
minutes: 75
type: build
objective: Scan an authorised lab range, prove the scan stayed in scope, and turn the results into a service inventory with a detection rule.
done_when:
  - "`red/03-scanning/scan.log` records the command, start and end time, range, and one service and version per live lab host"
  - "`red/03-scanning/scan.sh` refuses an address outside the lab CIDR before nmap starts"
  - a detection query flags more than 20 distinct destination ports from one source in 60 seconds and ignores a single SSH connection
sources:
  - title: NIST SP 800-115 — Technical guide to information security testing and assessment
    url: https://csrc.nist.gov/pubs/sp/800/115/final
    kind: primary
  - title: MITRE ATT&CK — Network Service Discovery
    url: https://attack.mitre.org/techniques/T1046/
    kind: primary
  - title: TryHackMe — network security and Nmap rooms
    url: https://tryhackme.com/
    kind: practice
---

## Why this matters

Scanning converts a list of names into a list of listening services, and that list
is what every later phase works from. It is also the phase where beginners do the
most damage: a fast scan against the wrong range, or against a fragile service, can
take a system down. The professional version is bounded, logged, and reproducible.

## The idea

An active scan sends packets to the target. A TCP connect scan completes the
three-way handshake; a SYN scan sends the first packet and tears it down, which is
why it needs raw-socket privilege. Version detection is more informative and more
intrusive, and UDP is slower and lossy because there is no handshake.

Results are hypotheses. An open port proves a listener, not a vulnerability, an
unpatched host, or the product the banner claims. Every inventory row needs
evidence and confidence, and every scan needs the command that produced it. MITRE
calls this Network Service Discovery (T1046), a normal admin and attacker action,
which is exactly why detection needs a baseline.

```python
import csv, collections
rows = [r for r in csv.DictReader(open("conn.csv")) if r.get("proto") == "tcp"]
by_src = collections.defaultdict(list)
for r in rows:
    by_src[r["src"]].append((float(r["ts"]), int(r["dport"])))
for src, hits in by_src.items():
    hits.sort()
    for ts, _ in hits:
        ports = {p for t, p in hits if ts <= t < ts + 60}
        if len(ports) >= 20:
            print(f"scan-like: {src} touched {len(ports)} ports/min")
            break
```

The detector is deliberately simple: a port fan-out in a short window. It will false-positive on a load balancer health check; that is what the baseline is for.

## Build

1. Reuse the scope guard. Write `red/03-scanning/scan.sh` so it validates the target and exits non-zero on refusal.
2. Discover live hosts in the lab range with `nmap -sn`, then save the output.
3. Scan the top 1,000 TCP ports with version detection on the live hosts. Run one
   full TCP scan against a single lab host, not the whole range.
4. Record each command, start and end time, and target in `scan.log`. Include the
   nmap output file name so the result is reproducible.
5. Build a service inventory table: host, port, protocol, service, version, owner,
   evidence, confidence. Mark anything you cannot identify as `unknown`.
6. Compare the inventory with the lab build sheet. An unexpected listener is a
   finding; a missing expected service is also a finding.
7. Write the detector from the snippet and test it against two synthetic CSVs: one
   scan and one ordinary SSH session. Save both results.
8. Run the guard against an address one octet outside the range and paste the refusal into the log.

## Stretch

Add the top 50 UDP ports and explain the difference. Then allowlist health-check
sources and show the false positive disappearing without hiding the scan.

## Traps

> [!WARNING]
> "It is in the same /24" is not permission. A scan of a neighbouring address can
> reach a different owner's system even when the range looks contiguous.

> [!WARNING]
> High-rate or aggressive scans can exhaust connection tables and crash fragile
> services. Availability is part of scope; a lab box you broke is still a failure.
