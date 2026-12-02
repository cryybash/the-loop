---
day: 5
title: Containment, isolation, and preservation
minutes: 75
type: build
objective: Preserve volatile state, isolate a lab host, and record the containment decision with its trade-offs.
done_when:
  - "`contain/preserve.sh` refuses to run without `--confirm` and `CASE_ID`, and the refusal is recorded"
  - the volatile manifest verifies with `sha256sum -c` before and after isolation
  - "`contain/decision.md` names one rejected containment option, its cost, and what the chosen option does not fix"
sources:
  - title: NIST SP 800-61 — Computer Security Incident Handling Guide
    url: https://csrc.nist.gov/pubs/sp/800/61/r2/final
    kind: primary
  - title: RFC 3227 — Guidelines for Evidence Collection and Archiving
    url: https://www.rfc-editor.org/rfc/rfc3227
    kind: primary
  - title: SANS — Incident response posters
    url: https://www.sans.org/posters/
    kind: practice
---

## Why this matters

Containment is the moment an investigation starts costing someone money. Isolate
the wrong host and a production line stops; leave the right one connected and the
attacker keeps the session. The technical action is often one command. The hard
part is choosing it, preserving what disappears when you act, and writing down
what you deliberately did not do.

## The idea

Collect in order of volatility: CPU registers and cache, memory, swap, network
configuration and connections, running processes, filesystem metadata, disk
data, remote logs, and archival media. RFC 3227 is the canonical short version.
The practical rule: capture the things that vanish on reboot before you reboot,
and never power off a host to "contain" it unless there is no safer option.

Containment options are a ladder, not a switch:

- disable one account
- block one destination at the egress point
- isolate one host from the network but leave it powered and reachable by console
- isolate a network segment
- shut the service down

Each has a cost and a bypass. Blocking one IP leaves the implant's second channel
alive. Disabling one account leaves the session token valid until it expires.
Isolating the host may tip off the operator and destroy the chance to observe.
Choosing is a business decision with a technical component; write the trade-off
and the authorisation in the decision record.

## Build

Use a disposable Linux VM you own. Do not run this on a host you need.

1. Create `contain/` and `evidence/case-001/`. In `contain/volatility.md`, list the
   VM's volatile items and the command that captures each.
2. Write `contain/preserve.sh`. It must exit with a message unless both `CASE_ID`
   and `--confirm` are present. On success it writes `date -u`, `uptime`,
   `ps auxww`, `ss -tunap`, `last -F`, and `mount` into the case directory.
3. Hash the collected files into `manifest.sha256`, verify with `sha256sum -c`,
   and keep the refusal-path output as `refusal.txt`.
4. With `--confirm`, isolate the VM (`nmcli networking off`, or
   `ip link set <iface> down`), keeping the console session and the host powered.
5. Verify the manifest after isolation, run `uptime` to prove no reboot, and
   confirm there is no default route or external name resolution.
6. Write `contain/decision.md`: scope, evidence, chosen option, rejected option
   and its cost, who authorised it, rollback, and what the option does not fix.
7. Restore networking with `nmcli networking on` and record the time.

## Stretch

Add a second scenario where the account, not the host, is the containment
boundary. Write the decision record, and name the evidence you lose by acting in
that order.

## Traps

> [!WARNING]
> Pulling the power plug is not containment. It destroys memory, may interrupt
> encryption mid-write and make the disk unrecoverable, and tells you nothing
> about a second path. Isolate the network and keep the host running unless there
> is an immediate safety reason not to.

> [!WARNING]
> Containment scoped to the one indicator you can see is usually incomplete.
> Blocking a single destination IP while the credential that created the session
> remains valid leaves the attacker a working path. State the scope you checked
> and the scope you did not.
