---
day: 13
title: Wireless basics
minutes: 75
type: read
objective: Read an 802.11 association and count the EAPOL messages yourself.
build: >
  Scan with `iw dev scan`, then open a sample WPA capture and number the beacon, probe, association,
  and the four EAPOL frames. Explain why WPA2-PSK is offline-guessable and WPA3-SAE is not.
done_when:
  - the four EAPOL messages are numbered with their roles stated
  - you can point at the field an offline attack guesses against
  - you can explain what SAE changes about that guess
sources:
  - title: Wireshark sample captures — including WPA handshakes
    url: https://wiki.wireshark.org/SampleCaptures
    kind: practice
  - title: tcpdump manual — monitor-mode capture
    url: https://www.tcpdump.org/manpages/tcpdump.1.html
    kind: primary
---

## Why this matters

Wireless is the one link where the medium is shared with everyone in radio range, so
"connected" and "secure" are separate questions. A user reports that Wi-Fi drops every
few minutes; the useful evidence is in management frames and the four-way handshake, not
in the signal bars. Reading an association and a WPA exchange is also the fastest way to
understand what a passphrase actually protects.

## The idea

802.11 has three frame classes: management (beacons, probes, authentication,
association), control (ACKs, RTS/CTS), and data. A client learns about a network from
beacons, which carry the SSID and the RSN information element describing the security
suite. It then probes, authenticates, and associates; only after association does the
link-layer security exchange begin.

WPA2-Personal runs a four-way handshake. The AP sends message 1 with a random value
(ANonce). The client replies with message 2 containing its own nonce (SNonce) and a MIC.
The AP sends message 3 with the group key and another MIC, and the client acknowledges
with message 4. Both sides derive the pairwise key from the pre-shared key and both
nonces, and the MIC proves they derived the same thing.

```text
msg1  AP -> STA   ANonce
msg2  STA -> AP   SNonce + MIC
msg3  AP -> STA   GTK + MIC
msg4  STA -> AP   ACK
PMK  = PBKDF2(passphrase, SSID, 4096, 256)
PTK  = f(PMK, ANonce, SNonce, AP MAC, STA MAC)
```

That structure is why WPA2-PSK is offline-guessable. An eavesdropper who captures
messages 1 and 2 has both nonces and both MAC addresses. For each candidate passphrase
they can compute the PMK, derive the PTK, and check the MIC in message 2 — all locally,
with no further contact with the network. WPA3-SAE replaces the pre-shared key exchange
with a password-authenticated key exchange bound to a fresh commit, so a captured
exchange does not hand you a value you can test guesses against offline in the same way.
The passphrase still matters; the attack economics change.

## Build

This is a read-and-annotate session. Use your own adapter for the scan and a public
sample capture for the handshake.

1. Run `iw dev` to find your wireless interface, then `iw dev <iface> scan` (root
   required) and save the output. Identify one BSS, its channel, its signal, and whether
   it advertises WPA2, WPA3, or both.
2. Download a WPA handshake sample from the Wireshark wiki. Note the source URL and the
   channel; a capture from the wrong channel contains beacons and nothing else.
3. Filter management frames with `wlan.fc.type_subtype == 0x08` for beacons and `0x00`
   for association requests. Find the beacon for the target SSID and read the RSN
   information element. Write down the cipher and authentication suites it advertises.
4. Find the probe request and response, then the authentication and association
   request/response pair. Put them in order with frame numbers, and note that all of
   this happens before any key is derived.
5. Filter `eapol` and number the four messages. For each, record direction, frame
   number, and which nonce or key it carries. If the capture is missing a message, say
   which one and what that prevents you from doing.
6. Point at the field an offline guess verifies: the MIC in message 2. Explain in your
   notes which inputs an attacker needs and which of them are visible in the capture.
7. Write `wireless.md`: the association sequence, the four EAPOL roles, the offline
   attack's inputs, and one paragraph on what SAE changes. Cite frame numbers for every
   claim.

## Stretch

With a sample capture whose passphrase is published with the sample, derive the PMK in
Python with `hashlib.pbkdf2_hmac("sha1", passphrase, ssid, 4096, 32)` and confirm it
against the capture's documented value. Then explain why an attacker with a capture but
no passphrase is doing exactly this computation, once per candidate — and why a long
random passphrase changes the cost from minutes to infeasible.

## Traps

> [!WARNING]
> Monitor mode captures carry a radiotap header, so link-layer offsets are not Ethernet
> offsets. Any parser that assumes the frame starts at the MAC header will misread the
> first bytes; check the radiotap length field before slicing.

> [!WARNING]
> Wireshark's "handshake" detection needs the right pair of messages, usually 1 and 2.
> A capture with only the last two frames is still useful for other analysis but cannot
> verify a passphrase guess, and the UI may label it "partial" without explanation.

> [!WARNING]
> Capturing other people's wireless traffic is not a lab exercise. Use your own network
> or a published sample; the radio range does not make the traffic yours.
