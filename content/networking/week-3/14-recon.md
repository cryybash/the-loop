---
day: 14
title: Recon and scanning, legally
minutes: 90
type: ship
objective: Scan a host you own, twice, and account for every packet you sent.
build: >
  Run `nmap -sS`, `-sT`, and `-sV` against a host in your own lab, then write a twenty-line
  Scapy SYN scanner and diff its traffic against nmap's. Finish with a one-page scope and findings
  report.
done_when:
  - the Scapy scanner finds the same open ports as nmap
  - you can name the differences in the packets each tool sent
  - the report states the authorized scope and the window you ran in
sources:
  - title: Nmap Network Scanning — scanning methodology
    url: https://nmap.org/book/
    kind: primary
  - title: Nmap — legal issues and authorization
    url: https://nmap.org/book/legal-issues.html
    kind: practice
  - title: EFF — CFAA and computer crime law
    url: https://www.eff.org/issues/cfaa
    kind: practice
---

## Why this matters

A port scan is a sequence of ordinary packets with unusual intent, and the difference
between reconnaissance and an incident is authorization, not technique. Doing this on a
host you own teaches both halves: you see exactly what the scanner sends, and you write
down the scope before you send it. That habit is what keeps a penetration test from
becoming a legal problem.

## The idea

`-sT` asks the kernel to `connect()`, so the full three-way handshake completes and the
application sees the connection. `-sS` builds the SYN itself, reads the SYN-ACK or RST,
and never completes the handshake; a SYN-ACK means open, an RST means closed, and no
reply means filtered or dropped. `-sV` goes further: after finding a port it sends
service-specific probes and matches the responses against a fingerprint database.

```python
from scapy.all import IP, TCP, RandShort, sr1

for port in range(1, 1025):
    probe = IP(dst="10.30.0.10") / TCP(sport=RandShort(), dport=port, flags="S")
    reply = sr1(probe, timeout=1, verbose=0)
    if reply is None:
        continue
    if reply.haslayer(TCP) and reply[TCP].flags == "SA":
        print(port, "open")
    elif reply.haslayer(TCP) and reply[TCP].flags == "RA":
        print(port, "closed")
```

The three tools produce different evidence. Your Scapy loop sends one SYN per port and
no ACK; nmap paces, retries, randomises order, and can add decoys or fragmentation.
`-sV` leaves application-layer traces in the target's logs. The point of the diff is not
that one is "better" — it is that the packet trace is the ground truth, and each tool's
defaults are visible in it.

Scope is a written artefact. It names the targets (addresses, ranges, hostnames), the
allowed techniques, the time window, and who authorized it. A scan outside that window
is not covered by the same permission, even if the target is identical.

## Build

Work in `~/lab/net/day14`. Every target is a namespace or VM you created.

1. Write `scope.md` before anything else: target addresses, ports, techniques allowed,
   start and end time, and the name of the person who authorized it. If you are the
   owner, say so explicitly.
2. Start a target with a few listeners: `python -m http.server 8080`, an SSH daemon if
   available, and one closed port you know about. Note which ports should appear open.
3. Run `nmap -sS -p 1-1024 <target>` and save the normal and XML output. Run `-sT` over
   the same range, then `-sV` on the ports found open.
4. Capture each run separately with `tcpdump -ni <iface> -w nmap-sS.pcap 'host <target>'`
   and repeat for `-sT`. Keep the filters narrow so the files stay reviewable.
5. Write `synscan.py` using the block above. Run it against the same target and save the
   output. It should find the same open ports; if it does not, explain the difference
   before changing the code.
6. Capture the Scapy run and compare the three traces: number of packets per port,
   whether the handshake completed, source ports, retries, and timing. Write the diffs
   into `packets.md`.
7. Write `findings.md`: the scope, the open ports, the service guesses, the evidence
   (capture plus filter), and the limits — what a scan from one vantage point cannot
   tell you.

## Stretch

Add a UDP scan for one service and explain why UDP results are slower and less certain
than TCP: no handshake, ICMP port-unreachable may be rate-limited, and "open|filtered"
is an honest answer rather than a defect. Then compare `-T2` and `-T4` timings against
the packet trace and show the retransmissions each one causes.

## Traps

> [!WARNING]
> Authorization is specific. A cloud provider's metadata address, a colleague's laptop,
> or a "test" range that turns out to be routed elsewhere is out of scope even if the
> command is identical. Read the target list twice before running.

> [!WARNING]
> "Filtered" is an inference from silence, not a state you observed. A firewall drop, a
> rate limiter, and a host that is simply down all look the same in a SYN scan. Say
> which one the evidence supports.

> [!WARNING]
> `-sV` sends probes that can crash fragile services or trigger intrusion detection.
> Run it only on hosts you own, and treat a version match as a guess until you confirm
> it with a banner or a direct request.
