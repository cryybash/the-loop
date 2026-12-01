---
day: 1
title: Initial access concepts
minutes: 90
type: build
objective: Design an initial-access chain you could defend, then build the harmless version in your lab.
cold_open: 1
done_when:
  - the matrix names what the target, proxy, mail gateway, and EDR each observe for all three deliveries
  - the lab lure uses your own branding and a host in the lab segment, with no real brand or logo anywhere
  - one ATT&CK technique ID per delivery is cited, and no packet leaves the lab segment
sources:
  - title: MITRE ATT&CK — initial access tactics and techniques
    url: https://attack.mitre.org/
    kind: primary
  - title: HackTricks — phishing and payload delivery anatomy
    url: https://book.hacktricks.wiki/
    kind: primary
  - title: TryHackMe — phishing and initial access rooms
    url: https://tryhackme.com/
    kind: practice
---

## Why this matters

Initial access is the only phase where you get one attempt and no second draft. It is
also where the engagement is usually decided: everything after the foothold is
patience and plumbing, but the foothold itself is a bet on a person, a browser, or a
service that has not been patched.

It is also the phase with the most legal exposure and the richest telemetry. That
combination is why red teamers who understand the delivery chain are worth more than
red teamers who know a payload: the first group can tell the client which of their
four controls actually fired.

## The idea

An initial-access chain has four parts that fail independently:

- **Pretext** — who you claim to be and why the target clicks. Weakest link, cheapest
  to fix.
- **Infrastructure** — domain, mail path, redirector, payload host. This is where
  defenders look first, and where a domain registered last week is a signal by itself.
- **Payload** — stage zero (the thing that gets executed) and stage one (what it
  fetches). Separate them; they have different lifetimes and different detections.
- **Execution primitive** — the thing that actually runs code: a macro, a shortcut, a
  signed installer, a browser, or a valid credential used from a new location.

Choose the cheapest chain that survives the target's controls, not the most
impressive one. In most environments that is now valid credentials, not an exploit:
phishing a session cookie or a password beats a document that the mail gateway strips
and Office refuses to run. The detection usually lives in exactly one of the four
parts — which is why you build the matrix before you build the lure.

```bash
# what a mail gateway checks before a human sees the message
dig +short TXT example.com                        # SPF: v=spf1 ... -all
dig +short TXT _dmarc.example.com                 # DMARC: p=reject / p=none
dig +short TXT selector1._domainkey.example.com   # DKIM public key present?
dig +short MX example.com                         # where mail is even accepted
# and the attacker-side question: is the lookalike already taken?
dig +short A examp1e.com
```

`p=none` in a DMARC record means the domain owner asked for reports and no
enforcement. That single line tells you more about the target's mail posture than a
port scan will.

## Build

Reuse the isolated lab from Cyber Core session 1. If it does not exist yet, build it
first — this session assumes a host-only segment, snapshots, and a signed `roe.yaml`.
Copy the ROE path into the first line of every document you produce today.

1. Open `delivery-matrix.md` and draw a 3×4 table: rows are credential phishing, a
   document payload, and a physical drop (USB or badge-borrow); columns are target,
   proxy, mail gateway, EDR. Fill it from memory first. You will correct it later, and
   the corrections are the lesson.
2. Write the lab lure page. Pick a hostname inside your segment — `login.lab.local`
   in `/etc/hosts` is enough — and write the HTML yourself: a form with an email and
   password field, your own invented product name, no real logo and no real brand.
   Serve it with a 25-line `http.server` handler that appends each POST body to
   `lure.log` with a timestamp.
3. Load the page from the target VM in a browser, submit fake credentials, and read
   `lure.log`. That is what the server sees. Now look at what the *proxy* would see:
   `tcpdump -i <lab-iface> -A port 80` while you submit again. Write both observations
   into the matrix.
4. Build the harmless payload. On the target, a script that writes a marker file and
   makes one HTTP request to a listener you run on the host-only IP
   (`nc -lvnp 8080`). No base64, no obfuscation, no reverse shell — you are testing the
   delivery path, not the payload.
5. Containment check before you deliver: turn NAT off on the target, start `tcpdump`
   on the lab interface, run the payload, then read the capture. Every destination must
   be in the lab subnet. If anything else appears, stop and fix the adapter; that
   packet was a real outbound connection from your machine.
6. Attach a technique ID to each row. Credential phishing is T1566.002, a document that
   requires a click is T1204.001, script execution is T1059. Cite the ATT&CK page, not
   a blog that mentions it.
7. Write one detection per delivery in the matrix: the proxy rule for the POST to your
   lure path, the mail gateway rule for a domain younger than thirty days with no
   DMARC, the EDR rule for a browser spawning a script interpreter. Each rule gets the
   log source, the field, and the false positive you would expect.
8. Close the document with a paragraph titled "what I would not do without written
   scope" — name the three actions you refused today and why. That paragraph is what
   separates this from a script-kiddie diary.

## Stretch

Implement the defender half. On a domain or lab DNS zone you control, publish SPF with
`-all` and a DMARC record at `p=reject`, then re-run your delivery and show the mail
path failing. Then add the rule most organisations still lack: block or quarantine
newly registered domains at the proxy, and write down what that rule would have done
to your own lure hostname.

## Traps

> [!WARNING]
> Never clone a real login page, logo, or brand for practice — not in a lab, not "just
> for a screenshot". It is a trademark problem, it is indistinguishable from a real
> phishing kit, and a working credential harvester is illegal to run regardless of
> intent. Invent the brand.

> [!WARNING]
> A payload that beacons to a public paste service, a free C2, or a colleague's server
> is not lab-contained. The traffic is real, the third party is real, and you have just
> sent attack traffic to somebody else's infrastructure. Listeners live on the lab
> segment or they do not exist.

> [!WARNING]
> Credentials are not access. MFA, conditional access, device compliance, and
> impossible-travel rules decide whether a stolen password becomes a session. Test that
> in the lab, and write the answer in the matrix instead of assuming the login screen
> was the whole control.
