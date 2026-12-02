---
day: 14
title: SSH hardening and bastions
minutes: 90
type: build
objective: Disable password and root login, require keys, and jump through a bastion.
build: Harden sshd in a VM, prove the effective config with sshd -T, and configure ProxyJump through a bastion to a second host. Keep a console open during the change.
done_when:
- sshd -T shows no root login and no password authentication
- the key login works and a password attempt is refused
- ProxyJump reaches the second host without a second manual login
sources:
- title: OpenSSH manual
  url: https://www.openssh.com/manual.html
  kind: primary
- title: man7 — Linux man pages
  url: https://man7.org/linux/man-pages/
  kind: primary
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
---

## Why this matters

SSH is the door to every other control on the host, and it is the one service
attackers try first. Password authentication means the whole internet can guess;
root login means one guess is enough to own the machine; a bastion means the
private hosts never accept a connection from anywhere else. All three are
configuration changes you must be able to make without locking yourself out,
which is a skill in itself.

## The idea

`sshd` reads `/etc/ssh/sshd_config` and everything it includes, with the first
obtained value winning for most keywords, then applies `Match` blocks to the
connection being described. `sshd -T` prints the effective configuration after
parsing, which is the only honest answer to "what is actually set". Add
`-C user=...,host=...,addr=...` to evaluate it in the context of a specific
connection; without it you see only the global values and `Match` blocks are not
reflected.

Key authentication depends on file permissions as much as on the key: the
authorized keys file and its parent directories must not be writable by anyone
but the owner, or `StrictModes` refuses the key and logs a reason that is easy to
miss.

```bash
sshd -t
sshd -T | grep -Ei 'permitrootlogin|passwordauthentication|pubkeyauthentication'
sshd -T -C user=deploy,host=bastion,addr=10.0.0.5 | grep -i permitrootlogin
ssh -J bastion deploy@10.0.2.10
```

`ssh -J` opens a TCP tunnel through the bastion and then runs the normal SSH
handshake to the target, so the target sees the bastion's address and needs no
credentials for the jump host beyond what your local agent offers.

## Build

1. Create a non-root user with an `authorized_keys` file and prove key login
   works from a second terminal.
2. Write a drop-in in `/etc/ssh/sshd_config.d/` setting `PermitRootLogin no`,
   `PasswordAuthentication no`, and `PubkeyAuthentication yes`.
3. Run `sshd -t`. Then `daemon-reload` and restart the SSH service, keeping your
   existing session open.
4. Open a new session and confirm key login works; attempt a password login with
   `ssh -o PreferredAuthentications=password` and record the refusal.
5. Show `sshd -T` reporting the effective values, including a `-C` run that
   demonstrates a `Match` block if you add one.
6. Configure `~/.ssh/config` with a `ProxyJump` for the second host. Reach it with
   one command and show the connection chain in `ssh -v`.
7. Write `ops/ssh.md` with the config, the `sshd -T` lines, and the refusal.

## Stretch

Restrict the service account to one command with a forced command in
`authorized_keys`, then show that an interactive session is replaced by that
command. Explain why this is stronger than a shell restriction.

## Traps

> [!WARNING]
> On Ubuntu 22.10 and later, SSH is socket-activated: `ssh.socket` owns the
> listening address and starts an instance per connection. Restarting
> `ssh.service` leaves the socket bound where it was, so changes to `Port` or
> `ListenAddress` need `systemctl daemon-reload` followed by a restart of
> `ssh.socket`.

> [!WARNING]
> `sshd -T` without `-C` shows the global view, so a `Match` block that disables
> key auth for your user is invisible and the config "looks right". Always test
> the exact user, host, and address of the connection you care about, and keep a
> console session open until a new connection succeeds.
