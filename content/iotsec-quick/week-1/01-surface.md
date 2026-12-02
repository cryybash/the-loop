---
day: 1
title: Map the attack surface
minutes: 75
type: build
objective: Inventory every externally reachable interface on a device you own and rank it by what it exposes.
done_when:
  - "`01-surface/ports.csv` lists each observed TCP or UDP port, the command that saw it, and the service name you confirmed"
  - "`01-surface/radios.csv` names each radio, its band or protocol, default state, and the label or settings page that proves it, or records that the device has none"
  - "the document opens with an ownership and authorisation statement, and any device on the network that is not yours is excluded from the scan"
sources:
  - title: OWASP — Internet of Things Top 10
    url: https://owasp.org/www-project-internet-of-things/
    kind: primary
  - title: NIST IR 8259A — IoT device cybersecurity capability core baseline
    url: https://csrc.nist.gov/pubs/ir/8259/a/final
    kind: primary
  - title: OWASP FSTM — firmware security testing methodology
    url: https://github.com/scriptingxss/owasp-fstm
    kind: practice
---

## Why this matters

A device's attack surface is not the feature list in the brochure. It is the set
of interfaces that answer when someone else starts talking: ports, radios, cloud
endpoints, and the update path. The list separates findings that matter remotely
from findings that need a screwdriver, and every impact claim points back to it.

## The idea

Sort every interface by who can reach it with no credentials. Physical access is
the strongest precondition and the easiest to overstate as a remote bug. LAN
services come next, radios are a broadcast surface with their own pairing rules,
and cloud paths carry the device's identity. The update path is a surface because
it accepts code.

```bash
# On the lab LAN, against the one address you reserved for your device.
nmap -sT -Pn -p- --min-rate 500 192.168.1.50 -oN tcp.txt
nmap -sU -Pn --top-ports 50 192.168.1.50 -oN udp.txt
nmap -sV -Pn -p 22,23,80,443,554,1883,8080 192.168.1.50 -oN services.txt
```

`-Pn` skips host discovery because many devices ignore ICMP. `-sT` completes the
handshake instead of half-opening. `-sU` needs root. Scan only the address you
reserved; a full sweep of the house is somebody else's device.

Rank each entry on reach (physical, LAN, radio, internet) and authentication
(none, default, per-device, certificate): forced first-login password change is
not the same finding as telnet with no login.

## Build

1. Create `01-surface/` and write `README.md` with the model, hardware revision,
   firmware version, serial number, and one sentence: "I own this device and
   accept that I may brick it." If it belongs to someone else, stop and get
   written permission.
2. Photograph the label and every connector: USB, SD, Ethernet, audio, reset
   pinhole, exposed header. Note whether reset is recessed or labelled.
3. Put the device on an isolated lab network, reserve its address, then run the
   three scans and keep the raw output under `scans/`.
4. Confirm each open port by hand: HTTP title, SSH banner, RTSP `OPTIONS`, MQTT
   refusal. Write `ports.csv` with `port,proto,service,evidence,reach,auth,notes`.
5. Inventory radios in `radios.csv` from the label and settings: Wi-Fi bands,
   Bluetooth or BLE, Zigbee or Thread, sub-GHz, cellular, RFID. Note default state
   and whether disabling each breaks setup.
6. Find the cloud path: the broker or API hostname in the app or on the device.
   If it is not visible yet, write `unknown` for the `strings` pass in session 05.
   Do not block or probe the vendor's servers.
7. Record the update path and whether a signature is checked before applying.
   "The manual does not say" is a valid entry.

## Stretch

Disable the cloud connection in settings, reboot, and repeat the scan and DNS
observation. The interesting result is a device that keeps talking with the local
UI switched off.

## Traps

> [!WARNING]
> Scanning the whole subnet finds your neighbour's printer and their camera. It
> is also the fastest way to lose the authorisation you need. Reserve one address
> and scan only that.

> [!WARNING]
> A closed TCP port is not proof that nothing is listening. The service may be
> UDP, bound to IPv6, firewalled from your subnet, or started only when the app is
> open. Write "not observed from this network" instead of "closed".
