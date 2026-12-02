---
day: 6
title: Active Directory basics
minutes: 75
type: build
objective: Map users, groups, and Kerberos exposure in a lab domain, then write the detection that would catch the enumeration.
done_when:
  - "`red/06-ad/ad-map.md` lists the domain, domain controller, five users, one nested group path, and one kerberoastable service account"
  - a detection query for anomalous 4769 or 4768 activity fires on the lab event and not on the normal logon baseline
  - a host outside the lab domain is excluded with a written reason and never queried
sources:
  - title: MITRE ATT&CK — Steal or Forge Kerberos Tickets
    url: https://attack.mitre.org/techniques/T1558/
    kind: primary
  - title: GOAD — Game of Active Directory lab
    url: https://github.com/Orange-Cyberdefense/GOAD
    kind: practice
  - title: HackTricks — Active Directory methodology
    url: https://book.hacktricks.wiki/
    kind: primary
---

## Why this matters

Active Directory is the control plane for most enterprise networks. It decides who
can log on where, which service can read which file, and which account is worth
stealing. You cannot reason about a red-team path without the directory map, or
defend it without knowing what normal enumeration and Kerberos traffic look like.

## The idea

A domain is an administrative boundary. The domain controller holds accounts and
issues Kerberos tickets. Access is granted to SIDs, not names, and group nesting
hides inherited rights.

Kerberos has three moves worth knowing. The client asks the DC for a ticket-granting
ticket (AS-REQ, 4768), then for a service ticket for a specific service principal
name (TGS-REQ, 4769). A service account with an SPN can have its ticket requested by
any authenticated user; the ticket is encrypted with a key derived from the service
account password and can be cracked offline. That is kerberoasting. Accounts without
pre-authentication can be attacked with an AS-REP reply instead.

Both are configuration weaknesses. Fix them with managed service accounts, long
random service passwords, AES-only encryption, least privilege, and ticket monitoring.

```powershell
Get-ADDomain | Select-Object DNSRoot, DomainSID
Get-ADUser -Filter * -Properties ServicePrincipalNames |
  Where-Object ServicePrincipalNames |
  Select-Object SamAccountName, ServicePrincipalNames
Get-ADGroupMember "Domain Admins" -Recursive |
  Select-Object name, objectClass
```

These read-only queries need RSAT and a lab domain you built or a GOAD range; never point them at an employer's directory.

## Build

1. Build or start a lab domain: GOAD, or one Windows Server evaluation DC plus a
   workstation. Record the build sheet and keep the range isolated.
2. Run the queries above and save the raw output. Map the domain, the DC, five
   users, and the groups that matter.
3. Draw one nested group path from a normal user to a privileged group. Explain
   what effective access the nesting grants and where the tier boundary is.
4. Find service accounts with SPNs. Note which are privileged, their password age
   if the lab exposes it, and whether AES or RC4 is in use.
5. Request one service ticket for a lab SPN with the lab's provided client, and
   record the encryption type. Do not crack a hash that did not come from the lab.
6. Write `ad-map.md`: principal, type, privilege, path, exposure, detection, and
   the defender fix.
7. Write the detection: 4769 with RC4 (`0x17`) for an account that normally uses
   AES, or many distinct SPNs requested by one user in a short window; plus 4768
   with pre-authentication disabled. Test it against exported lab events.
8. Name one host outside the domain and write why it is out of scope. Do not query
   it to "confirm".

## Stretch

Map a path from a help-desk group to a Tier 0 asset through nested groups and
delegation. Explain why "Domain Users" is not a harmless group in that path.

## Traps

> [!WARNING]
> Directory enumeration is loud. Every LDAP query and ticket request can be logged;
> "read-only" does not mean invisible or authorised outside the lab.

> [!WARNING]
> Group membership is not the same as access. Token filtering, deny-logon rights,
> and tiering can block a path that looks open on the diagram.
