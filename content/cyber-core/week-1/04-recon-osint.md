---
day: 4
title: Recon and OSINT (passive)
minutes: 75
type: build
objective: Build a target dossier from public sources without sending a packet to the target.
build: >-
  Assemble `dossier.md` using only passive sources: DNS records, certificate transparency,
  job posts, ASN data, and public filings. Every fact carries a source URL and a confidence mark.
done_when:
  - "no probe reached the target's infrastructure, and the dossier says how you know"
  - "the dossier names three hosts, two technologies, and one plausible person, each with evidence"
  - "every item is marked verified, inferred, or stale, with the date you checked it"
sources:
  - title: "SANS OSINT and reconnaissance posters"
    url: https://www.sans.org/posters/
    kind: primary
  - title: "HackTricks — external recon methodology"
    url: https://book.hacktricks.wiki/
    kind: primary
  - title: "TryHackMe — OSINT rooms"
    url: https://tryhackme.com/
    kind: practice
---

## Why this matters

Most of what you need to know about a target is already published: certificate logs,
DNS, job adverts, filings, the vendor page that lists the stack. Collected properly,
that material shapes a test plan before you touch anything and gives the client a
picture of their own exposure they cannot get from a scanner.

Collected carelessly, it is a privacy problem and a false-confidence problem. The
discipline in this session is not finding facts; it is recording where each fact came
from, how sure you are, and when you checked.

## The idea

Passive means your packets never reach the target's infrastructure. You query third
parties — a certificate transparency log, a public DNS resolver, a registry, a job
board — and the target never sees your address. That definition is operational, not
moral: one `curl` to the target's homepage makes the whole exercise active.

Work only on a domain you own or one the engagement authorises. For practice, register
a cheap lab domain, put a couple of records on it, and treat that as the target. Do not
practise on a real organisation because it is interesting.

Confidence is a property of the evidence, so mark every line:

- **verified** — you saw it in a primary record you can re-query today (a DNS answer, a
  CT log entry, a filing).
- **inferred** — consistent with evidence but not directly observed (a job post naming
  a framework suggests the stack; it does not prove the version).
- **stale** — was true when published, may not be now (a 2023 job advert, a certificate
  that expired).

```bash
dig +short NS example.com
dig +short TXT _dmarc.example.com
curl -s "https://crt.sh/?q=%25.example.com&output=json" \
  | jq -r '.[].name_value' | sort -u
whois -h whois.radb.net -- '-i origin AS64500' | head
```

Each of those goes to a resolver or a third-party service, not to the target's web
server. Write down which one, because "passive" is a claim you have to be able to
defend.

## Build

1. Create `dossier/` with a `README.md` that states the authorization: the domain you
   own or the engagement reference, and the date range of the collection.
2. Start with DNS: apex A/AAAA, NS, MX, TXT (including SPF and DMARC), and any CNAME
   chains. Record the exact query and the resolver you used. `dig` output is evidence;
   a screenshot of a web tool is not.
3. Pull certificate transparency for the apex and its subdomains. CT gives you names
   that existed, not names that resolve today — mark every hit accordingly and resolve
   nothing from the target's own servers.
4. Look up the ASN and netblock for the apex address using a public registry. Record
   the ASN, the announcing organisation, and the allocation date. This is where you
   learn whether the target is on its own range or a shared host.
5. Read public material: the organisation's site (cached or from a third-party archive
   if fetching live would touch them), job adverts, engineering blog posts, and filings.
   Extract technologies, team names, and role titles.
6. Write the three-host section: for each host, the name, the evidence (CT entry, DNS
   record, job post), and its confidence. Do not promote an inferred host to verified
   because it "looks right".
7. Write the two-technology section the same way. "Uses Kubernetes" needs a source; a
   job advert asking for Kubernetes operators is an inference, not proof of production
   use.
8. Name one plausible person by role — "the platform lead" is often enough — with the
   public source that supports it. Keep it to business context. You are building a
   contact path for an authorized engagement, not a profile of a private individual.
9. Close with a collection log: every request you made, the service it went to, the
   timestamp, and a sentence on why it cannot have reached the target. That paragraph
   is how you answer done-when item one.
10. Add a "gaps" list: what you could not establish passively, and what active step
    would be needed. The next session is allowed to fill those gaps; this one is not.

## Stretch

Take one inferred fact and try to upgrade it to verified using only passive sources. If
you cannot, write the paragraph explaining why the inference is the honest ceiling.
Then add a second, conflicting source and record how you resolved the conflict — or
why you left both marks in place.

## Traps

> [!WARNING]
> Plenty of "OSINT" tools are not passive. Screenshot services, some threat-intel APIs,
> and URL expanders fetch the page from their own infrastructure, which is still a
> request to the target. Read what the tool does before you point it at a domain; the
> target cannot tell your proxy from you.

> [!WARNING]
> DNS brute-forcing is active reconnaissance. Your resolver asks the target's
> authoritative nameserver for each candidate name, and that nameserver logs it. If the
> dossier claims "no packet reached the target", a wordlist run against their zone
> makes the claim false.

> [!WARNING]
> A certificate entry proves a name was issued, not that it resolves, and a 2022 job ad
> proves a technology was in use then. Marking either as current turns a good dossier
> into a wrong one. Date every item and re-check before you rely on it.
