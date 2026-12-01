---
day: 7
title: Packages and repositories
minutes: 75
type: build
objective: Install a package from a known repository, verify where every file came from, and remove it cleanly.
cold_open: 2
done_when:
  - "`ops/packages.md` records the package version, the repository it came from, and the owning package of the binary"
  - the package is removed and `dpkg -l <name>` shows no installed entry
  - installing a package that does not exist fails, and the exact error is in the report
sources:
  - title: Debian Handbook — package management
    url: https://www.debian.org/doc/manuals/debian-handbook/sect.apt-get.en.html
    kind: primary
  - title: Ubuntu Server documentation — package management
    url: https://documentation.ubuntu.com/server/how-to/software/package-management/
    kind: primary
  - title: Ubuntu packages — search
    url: https://packages.ubuntu.com/
    kind: practice
---

## Why this matters

Every installed package is code running with your service's privileges. "It works
on my machine" usually means "I installed something six months ago and forgot".
Before you add a package to a host, you should know which repository it comes from,
what version is pinned, and which package owns the binary you are about to run.
Before you remove one, you should know what depends on it.

## The idea

APT resolves dependencies and downloads `.deb` files. `dpkg` installs one file and
knows which package owns which path. `sources.list` and `sources.list.d/` define
where packages come from; a third-party repository is a trust decision, not a
convenience.

```bash
apt-cache policy ripgrep        # candidate and installed versions, repository
sudo apt-get update             # refresh metadata, not installed packages
sudo apt-get install -y ripgrep
dpkg -S "$(command -v rg)"      # which package owns this binary?
apt-mark showmanual | sort      # what you asked for, not dependencies
sudo apt-get remove -y ripgrep
```

`apt-get upgrade` upgrades installed packages; `dist-upgrade` may add or remove
packages to satisfy changes. Read the proposed list before you accept it. On a
server, unattended security upgrades are usually the right default; automatic
reboots are a separate decision.

## Build

In a disposable VM or container with apt:

1. Run `apt-cache policy ripgrep` and record the candidate version and repository.
2. Install it, then record `dpkg -S "$(command -v rg)"` and `rg --version`.
3. Write `ops/packages.md` with the package name, version, repository, owning
   package, and why you chose it over building from source.
4. Remove it and prove `dpkg -l ripgrep` no longer lists it as installed.
5. Try to install `definitely-not-a-real-package`, capture the error, and record
   whether apt changed anything before failing.
6. Run `apt-get autoremove --dry-run` and explain one package it would remove.

Do not add a third-party repository in this session. If you already have one,
record where it came from and whether its key is pinned.

## Stretch

Use `apt-mark hold` on a package, show that `apt-get upgrade --dry-run` keeps it
back, then `apt-mark unhold` it. Explain when holding is safer than pinning a
version in a config file.

## Traps

> [!WARNING]
> `apt-get update` does not upgrade packages. Mixing it up leaves you believing a
> security fix is installed when only the index was refreshed.

> [!WARNING]
> `dpkg -i` bypasses dependency resolution. It can leave a package half-installed
> and `apt-get -f install` is the repair path, not a second `dpkg -i`.

> [!WARNING]
> A `curl | bash` installer is not a package. It has no version, no signature, and
> no removal path. If you must use one, record the URL and checksum in the runbook.
