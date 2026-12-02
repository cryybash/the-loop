---
day: 6
title: Test credentials and trust
minutes: 75
type: build
objective: Test default and weak credentials on an owned device and explain what secure boot would have prevented.
done_when:
  - "`06-credentials/findings.csv` has a row per finding with interface, account, evidence, default yes or no, impact, and the owned device it came from"
  - "a bounded attempt test records the lockout, delay, or rejection behaviour after at most three tries, and the test stops there"
  - "one finding states what secure boot does and does not fix, and any finding that needs physical access is labelled separately from a remote one"
sources:
  - title: NIST SP 800-213 — IoT device cybersecurity requirements
    url: https://csrc.nist.gov/pubs/sp/800/213/final
    kind: primary
  - title: NIST SP 800-193 — platform firmware resiliency
    url: https://csrc.nist.gov/pubs/sp/800/193/final
    kind: primary
  - title: OWASP — Internet of Things Top 10
    url: https://owasp.org/www-project-internet-of-things/
    kind: practice
---

## Why this matters

Default credentials are still the cheapest way into a device, and they are a
deployment failure rather than an exotic bug. Secure boot stops a modified
firmware from becoming persistent. Test the first without locking yourself out,
and describe the second without claiming it fixes authentication.

## The idea

A credential finding has three parts: interface, account, and evidence.
`admin:admin` on the web UI, a root shell on UART with no password, and an API
token baked into the app are different findings. Test each once, from the
interface a real user would use.

Defaults come from the manual, label, and firmware; a per-device label password
is stronger than a shared one. With a shadow hash, check a default offline:

```bash
# SHA-512-crypt: $6$salt$hash. Compare, do not crack.
openssl passwd -6 -salt 'SALT_FROM_SHADOW' 'admin'
```

A match proves the default is in the image; a mismatch proves nothing until the
salt, rounds, and algorithm match. Do not run a wordlist against the device.

Secure boot is a chain: immutable ROM verifies the bootloader, the bootloader
verifies the kernel, and the kernel verifies its root filesystem. Keys live in
fuses or OTP, and anti-rollback blocks a downgrade to a signed but vulnerable
version. That protects integrity at boot; it does not choose good passwords,
close telnet, or remove a debug header. A signed update applies the same idea to
a downloaded file.

## Build

1. Copy the ownership statement from session 01 into `06-credentials/README.md`.
2. Collect documented defaults from the manual, card, label, and support page.
   Record where each came from. Test web, SSH, telnet, RTSP, MQTT, and the API.
3. Test one account per interface with its documented default. Record the exact
   response and whether the device forces a password change. Do not try a list.
4. For a shadow hash, recompute the documented default with the same salt and
   algorithm. Record match or mismatch and the command.
5. Test lockout with an invented account: three failed attempts, then stop.
   Record delay, duration, log entry, and whether the UI reveals the account.
6. Check the updater for a signature path: `strings` it for `verify`, `signature`,
   `sha256`, or a public-key header. Do not install a modified image to test it.
7. Read the boot log from session 02 for verified-boot or fuse messages. On the
   QEMU substitute, record that secure boot is absent by design.
8. Write `findings.csv`: `id,interface,account,evidence,default,access,impact,fix`
   with `access` set to `remote`, `lan`, or `physical`.

A finding that needs the case open is still a finding, but not a remote
vulnerability. Put the precondition in the row before anyone reads the impact.

## Stretch

Download an update file and check for a detached signature or SHA-256 beside it.
If yes, verify with the published key; if no, that is a finding about the update
path, not a reason to install anything.

## Traps

> [!WARNING]
> Brute force is a denial-of-service attack on your own device and a fast way to
> lock the account you need. One default per account, three lockout attempts.

> [!WARNING]
> Changing the web UI password does not change telnet, SSH, or the API token.
> Test each interface and name the one a finding affects.
