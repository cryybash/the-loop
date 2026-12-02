---
day: 5
title: Map the firmware filesystem
minutes: 75
type: build
objective: Map an extracted firmware filesystem and find the configuration and credential material a support engineer would need.
done_when:
  - "`05-fs/fs-map.md` lists the top-level directories and the files holding identity, network, update, and credential configuration, each with a path and one-line purpose"
  - "at least one candidate secret from a config or `strings` pass is classified as a hash, a default password, a key, or a placeholder, with the file and the evidence"
  - "an unidentifiable file stays unclassified with its `file` output and hash, and no symlink pointing outside the extracted root is followed"
sources:
  - title: OWASP FSTM — firmware security testing methodology
    url: https://github.com/scriptingxss/owasp-fstm
    kind: primary
  - title: Linux kernel — SquashFS
    url: https://www.kernel.org/doc/html/latest/filesystems/squashfs.html
    kind: primary
  - title: OpenWrt — security
    url: https://openwrt.org/docs/guide-developer/security
    kind: practice
---

## Why this matters

The extracted root filesystem is the device's configuration language: accounts,
services, update URLs, keys, and defaults. A port scan tells you what answers;
the filesystem tells you why. Support engineers read it; you need the same map
with provenance.

## The idea

Embedded Linux conventions are the map. `/etc/passwd` and `/etc/shadow` hold
accounts; `/etc/init.d` shows boot; `/etc/config` is OpenWrt's UCI tree. Other
vendors use `/etc/network`, `/etc/wireless`, or an `nvram` blob.

```bash
unsquashfs -d rootfs image.squashfs
find rootfs -xdev -type f | wc -l
find rootfs -xdev -type f -perm -4000 -print
grep -RIn --exclude='*.so*' -E 'password|passwd|secret|token|api[_-]?key' \
  rootfs/etc rootfs/www 2>/dev/null | head -100
strings -n 6 rootfs/usr/sbin/httpd | grep -iE 'admin|pass|key' | head
```

Read hash prefixes before calling something a password: `$1$` MD5-crypt, `$5$`
SHA-256-crypt, `$6$` SHA-512-crypt, `$2y$` bcrypt, `$y$` yescrypt. Plain
`admin:admin` is a default, `CHANGEME` is a placeholder, and a PEM private key
block is a key. Each has a different impact.

Do not follow symlinks blindly. Extracted images contain absolute links such as
`/etc/shadow`; `find -L` reads your host instead of the firmware. Stay inside the
tree with `-xdev` and skip targets that resolve outside `rootfs`.

## Build

1. Extract read-only and record the hash of the image you used. Open the tree
   with `unsquashfs -l` first, then `unsquashfs -d 05-fs/rootfs`.
2. Map the top level: `ls -la`, sizes, and the count of files. Note unusual
   directories, writable mount points, and anything under `/mnt` or `/data`.
3. Build the account table from `etc/passwd` and `etc/shadow`: user, UID, shell,
   hash prefix, locked state (`*` or `!`), and any UID 0 account besides root.
4. Find boot behaviour: list `etc/init.d`, `etc/rc.d`, and any systemd units.
   For each network-facing service, note the config file and the port.
5. Search for configuration and secrets with the `grep` and `strings` commands
   above. Open every hit by hand; a match is a lead, not a finding.
6. Classify each candidate in `05-fs/fs-map.md`: path, value type (hash, default,
   key, placeholder, unknown), evidence, and the interface it unlocks.
7. Check the web root for backup files, source maps, and hardcoded endpoints.
   `/www/cgi-bin` often contains the real authentication logic.
8. If a binary seems central, run `file` and `strings` only. Do not execute it:
   it is the wrong architecture and it is untrusted code.

The map is done when a reader can answer without opening the image: where
accounts live, what starts on boot, and where the update URL is configured.

## Stretch

Trace one service: init script to binary to config to listening port. Add the
chain to `fs-map.md`. A service with no visible config is usually set by the
bootloader environment or a vendor blob, which is a useful negative.

## Traps

> [!WARNING]
> `find -L` or a careless `cat` on an absolute symlink reads your workstation,
> not the firmware. Check link targets before opening them.

> [!WARNING]
> `strings` finds "password" in help text, log formats, and placeholder constants.
> Classify the value and context before it enters a findings table.
