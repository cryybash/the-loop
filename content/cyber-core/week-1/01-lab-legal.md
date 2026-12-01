---
day: 1
title: Lab, legality, and rules of engagement
minutes: 120
type: build
objective: Build an isolated lab and write the authorization document that makes practice legal.
cold_open: 1
done_when:
  - the lab subnet is absent from the host routing table and the target cannot reach the internet
  - roe.yaml names every target, the window, the out-of-scope hosts, and three prohibited techniques
  - a rule-to-control table covers all eight rules from this session with evidence for each
sources:
  - title: Nmap book — legal issues and authorization
    url: https://nmap.org/book/legal-issues.html
    kind: primary
  - title: EFF — CFAA and the legal backdrop for security testing
    url: https://www.eff.org/issues/cfaa
    kind: primary
  - title: TryHackMe — guided rooms for a first lab target
    url: https://tryhackme.com/
    kind: practice
---

## Why this matters

The distance between a researcher and a defendant is a document and a network
topology. Not skill, not intent, not how careful you felt. A written scope and a
segment that cannot reach anything you do not own. Every technique in the next
eleven sessions assumes both exist. So does every legal story with a good ending.

This is also the session you will reread. When a scan targets the wrong subnet at
11pm, the document tells you it is wrong before the packet leaves the interface.
Build the habit now, while the lab is empty and nothing is at stake.

## The idea

Authorization is a sentence with a shape: *I, or the person who signed this, permit
these actions, against these assets, during this window, excluding these techniques.*
Everything else — the host-only adapter, the snapshot, the `umask`, the hash manifest
— is the technical expression of that sentence. When the sentence is missing, the
technology does not save you.

There are eight rules and they are not suggestions. They are the difference between
a lab and an incident:

1. **Own it, or have it in writing.** A signed scope or RoE that names hosts, ranges,
   time windows, and prohibited techniques. "It was on the internet" is not
   authorization.
2. **Know the statute.** US CFAA 18 U.S.C. §1030, the UK Computer Misuse Act 1990,
   EU Directive 2013/40/EU. A bug-bounty policy *is* authorization — read its scope
   as carefully as you would a contract, because that is what it is.
3. **Isolate the lab.** Host-only or NAT-only networks. No bridged adapters. Snapshots
   before every experiment.
4. **Never detonate live malware outside a dedicated VM.** No shared folders, no
   clipboard, no USB. Networking off, or through INetSim/FakeNet if the sample needs
   a fake internet.
5. **Practice only on sanctioned targets.** Your VMs, VulnHub, HTB, THM, pwn.college,
   deliberately vulnerable apps. That list is the whole list.
6. **Personal data in samples is still personal data.** GDPR and UK GDPR do not care
   that you found the file in a pcap. Hash it, keep it read-only at 0600, and do not
   upload it to a public sandbox on a whim.
7. **Redact before you publish.** Client names, internal IPs, credentials, flags. A
   writeup is a public artifact; treat it like one.
8. **Keep dated notes.** What you ran, where, and under whose authority. This is the
   document you produce when somebody asks, and the timeline you need for the report.

The RoE itself is short enough to keep in version control:

```yaml
engagement: home-lab-001
authorised_by: you@localhost        # a signature, not a vibe
targets: [10.10.10.0/24]           # host-only segment, never bridged
window: 2026-12-01T18:00/2026-12-02T02:00
out_of_scope:
  - 10.10.10.1                     # hypervisor gateway
  - 192.168.1.0/24                 # the physical LAN
prohibited: [dos, destructive-payload, credential-reuse]
evidence: read-only, sha256 manifest, mode 0600
kill_switch: revert snapshot, then bring the adapter down
```

Note what the fields force you to decide: who signed, what counts as a target, when
you stop, what you refuse to do even inside scope, and how you undo it. If you cannot
fill a field, you are not ready to start.

## Build

You need a hypervisor (VirtualBox, VMware, KVM — any), two VMs, and about ninety
minutes. The target can be Metasploitable 2, a VulnHub box, or a plain Debian with a
deliberately weak service. The attacker is Kali or any Debian with the tools.

1. Create a host-only or NAT-only network in the hypervisor. Attach both VMs to it and
   to nothing else. In VirtualBox this is "Host-only Adapter"; in VMware, "Host-only";
   in KVM, an isolated `virbr` with no forward. No bridged adapter, anywhere, ever.
2. Disable the creature comforts on both VMs: shared folders off, clipboard off,
   drag-and-drop off, USB passthrough off. These are the four channels a sample or an
   exploit uses to escape the box while you are looking at the terminal.
3. Boot both, then take a snapshot of each and name it `clean-2026-12-01`. Write the
   snapshot names in `roe.yaml` under `kill_switch`. A snapshot you cannot find is not
   a rollback plan.
4. Verify isolation with three checks and save the output to `isolation.txt`:
   - on the host, `ip route` and `ip -br addr` show no interface in the lab subnet
   - from the target, `ping -c1 1.1.1.1` fails (or is blocked at the gateway)
   - from the attacker, `ping` reaches the target and `ip route` shows only the lab
   If any check fails, fix the adapter before you continue. Do not "just test one
   thing".
5. Write `roe.yaml` from the template with your real subnet, your real window, and
   three techniques you prohibit (destructive payloads, denial of service, and reuse
   of any real credential are good defaults). Date it.
6. Write `scope.md` beside it: assets in scope with IP and role, assets explicitly out
   (hypervisor gateway, your workstation, the physical LAN, any cloud account),
   and the authorization statement — for your own hardware, that you own it, with the
   date. Five lines of prose, not a legal essay.
7. Build the rule-to-control table. Eight rows, three columns: rule, the control you
   actually implemented, and the evidence that proves it (a command output, a file
   mode, a snapshot name, a line in the RoE). Any row without evidence becomes a task
   in `open-controls.md` and a reason not to start session 2 yet.
8. Set up evidence handling: `umask 077`, `mkdir -m 0700 engagements/001/evidence`,
   files at 0600, and a `manifest.sha256` you regenerate with `sha256sum * >
   manifest.sha256` after adding anything. Anything you would not paste into a
   ticket goes in this folder and stays read-only.
9. Read `nmap.org/book/legal-issues.html` and write five lines in `scope.md` on what
   "authorized" means there, with the URL. Then read the CFAA overview on the EFF page
   and add one line: which of the eight rules would have prevented the cases described.
10. Commit `roe.yaml`, `scope.md`, `isolation.txt`, and the table. The lab is now a
    project, not a mood.

## Stretch

Write a second RoE for a target you do not own: a bug-bounty programme. Use the
programme's published policy as the authorization, quote its in-scope domains and
prohibited test types verbatim, and add the rule the policy does not state — what you
will do if you find something outside scope, like a leaked key or another customer's
data. That paragraph is the one that turns a finding into a disclosure instead of an
incident.

## Traps

> [!WARNING]
> A bridged adapter puts your exploit traffic on the physical LAN, where your
> housemate's laptop and your router live. "Just for a second" is how people scan
> networks they do not own. Check the adapter setting every session, not once.

> [!WARNING]
> "It's my own network" is false the moment the host has a bridged interface, the
> target is a cloud VM you share with a team, or the "target" is a real service you
> happen to have credentials for. Ownership is a property of the hardware and the
> account, not of your confidence.

> [!WARNING]
> A live sample with a shared folder or clipboard enabled is a sample with an exit.
> Detonate only in a VM with networking off or pointed at INetSim, and copy results
> out as text you typed, never as a mounted volume.
