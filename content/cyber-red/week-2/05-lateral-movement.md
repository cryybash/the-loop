---
day: 5
title: Lateral movement
minutes: 90
type: build
objective: Turn one host's identity into access on another, then find yourself in the logs.
cold_open: 2
done_when:
  - a shell on the second host is reached without the plaintext password, with a timestamped transcript
  - the 4624 logon appears on the target host, and your query returns it and not the baseline noise
  - two controls that would have broken the chain are named with their configuration location
sources:
  - title: MITRE ATT&CK — T1550.002, use alternate authentication material
    url: https://attack.mitre.org/
    kind: primary
  - title: SigmaHQ — logon and lateral movement rules to start from
    url: https://github.com/SigmaHQ/sigma
    kind: primary
  - title: GOAD — practice domain for the whole week
    url: https://github.com/Orange-Cyberdefense/GOAD
    kind: practice
---

## Why this matters

The moment you have one host, the interesting question changes. It is no longer "how
do I get in" but "what does this machine's identity unlock, and how far does that
reach". Lateral movement is where a single phished laptop becomes a domain
compromise — and it is the noisiest phase of an intrusion, which makes it the phase
where a careless operator gets caught.

For you the payoff is double. You will run the technique, and you will write the
query that would have found you. That query is the deliverable a client actually
keeps.

## The idea

On Windows and Active Directory, access is frequently a **hash, a ticket, or a
token** — not a password. NTLM authentication proves knowledge of the hash, so the
hash *is* the credential. That is pass-the-hash: no cracking, no plaintext, just a
value you copied out of memory or the SAM database, replayed against a service that
trusts it.

Three transports matter, and they leave different footprints:

- **SMB** — admin shares (`C$`, `ADMIN$`), service creation, `psexec`-shaped tools.
  Loud: a service install is event 7045 and a new process under `services.exe`.
- **WMI** — `wmic process call create`, quieter on disk, still a process creation and
  a DCOM connection.
- **WinRM** — `winrs`, PowerShell remoting, port 5985. Blends into admin traffic,
  which is exactly why it is popular.

The detection is almost never "mimikatz ran". It is a shape: an NTLM network logon
(type 3) from a workstation to a workstation, using a local administrator account,
outside the baseline of who logs on where. Add the second shape: the same account
touching several hosts inside an hour.

```kusto
SecurityEvent
| where EventID == 4624
| where LogonType in (3, 9)
| where AuthenticationPackageName =~ "NTLM"
| where TargetUserName !endswith "$"
| summarize Logons = count(), Hosts = dcount(Computer),
            First = min(TimeGenerated), Last = max(TimeGenerated)
    by Account = TargetUserName, Source = IpAddress, bin(TimeGenerated, 1h)
| where Logons > 3 and Hosts > 1
```

Read it as a question, not a rule: *which non-machine account authenticated with NTLM
to more than one host in an hour?* In a quiet lab that is you. In a real estate it is
you plus the backup service account you forgot to exclude — which is why you tune it
against a baseline before you believe it.

## Build

You need a domain: GOAD, or two VMs (a DC and a member server) with one local admin
account you created. Snapshot both before you start.

1. Confirm the domain and your starting identity: `nltest /dsgetdc:lab.local`,
   `whoami /user`, `whoami /groups`. Write the output into `transcript.md` with a
   timestamp. You are about to need that baseline.
2. Collect the baseline first. On the DC and the member, export the last hour of
   Security log (4624, 4625, 4672) with no activity from you. Note what a normal logon
   looks like: which logon type, which package, which process. If your lab has no
   baseline, you cannot tell a detection from noise later.
3. Get a hash from a host you own. On the member server: `reg save HKLM\SAM sam.hive`
   and `reg save HKLM\SYSTEM system.hive` (elevated), then parse them offline with
   `impacket-secretsdump -sam sam.hive -system system.hive LOCAL`. Record the account
   and its NTLM hash. This is a lab host; the hash is yours to hold.
4. Pass the hash. From the attacker box:
   `impacket-psexec -hashes :<NTHASH> LAB\administrator@10.10.10.20` (or
   `impacket-wmiexec` for the quieter transport). Run `whoami` and `hostname` in the
   session. That is the artifact: a shell on a second host with no plaintext password
   anywhere in your command line.
5. Find yourself. On the *target* host, open Event Viewer and filter 4624 for the last
   ten minutes, or query your SIEM. Locate the logon: type 3, `NTLM`, your account,
   source IP = the first host, `LogonProcessName` = `NtLmSsp`. Screenshot it and paste
   the XML into `transcript.md`.
6. Write the detection. Start from the KQL above, run it over your collected window,
   and confirm it returns exactly your event plus the baseline accounts. Add filters
   for machine accounts (`$`) and for the service account that legitimately touches
   many hosts. Write the false-positive note in the same file.
7. Name the controls that break it, with their location:
   - LSA protection (`RunAsPPL`) — stops the memory read that produced the hash
   - Credential Guard — keeps derived secrets out of LSASS reach
   - `Restrict NTLM` policy — removes the authentication path entirely
   - LAPS — makes local admin passwords unique per host, so one hash is worth one host
   - tiered administration — domain admin never logs on to a workstation
   Configure two of them in the lab if you can, re-run step 4, and record what changed.
8. Map to ATT&CK and add the rows to the technique matrix from Cyber Core session 10:
   T1550.002 (pass the hash), T1021.002 (SMB/Windows Admin Shares), T1569.002 (service
   execution). One line each on the observable that proves it.
9. Revert both VMs to the snapshot. Keep `transcript.md`, the detection, and the event
   XML as evidence; delete the hives.

## Stretch

Do the same chain with Kerberos: use the hash to request a TGT (overpass-the-hash),
then a service ticket (pass-the-ticket), and note which events appear — 4768, 4769,
and a 4624 with the Kerberos package instead of NTLM. Then explain why the NTLM-only
query above misses you, and write the second detection that catches both: an account
authenticating to multiple hosts in a short window, regardless of package.

## Traps

> [!WARNING]
> A hash does not check the scope document. It works just as well against a host you
> do not own, and the command looks identical. Read the IP out loud and match it to
> `roe.yaml` before every single use — this is the exact habit that separates lab work
> from an incident.

> [!WARNING]
> Using a Domain Admin account for everything "because it's a lab" builds the habit
> that gets you caught, and it is the loudest signal you can generate: DA logons on a
> workstation are a detection nearly everywhere. Use tiered accounts in the lab,
> including when it is inconvenient.

> [!WARNING]
> The 4624 event is written by the host that *accepted* the logon, not the one that
> started it. Querying the attacker box shows nothing and will convince you the
> technique is invisible. Also check clock skew between hosts before you conclude a
> timeline is wrong.
