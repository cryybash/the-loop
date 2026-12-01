---
day: 8
title: SSH and keys
minutes: 90
type: build
objective: Authenticate with a key, prove the file modes matter, and tunnel one local port.
cold_open: 2
done_when:
  - "`ssh -G <host>` shows the identity file and user you expect"
  - "the private key is 600 and `~/.ssh` is 700; chmod 644 on the key makes ssh refuse it"
  - "`ssh -N -L 8080:127.0.0.1:80 <host>` forwards the port, and `curl` through it works"
sources:
  - title: OpenSSH manual
    url: https://www.openssh.com/manual.html
    kind: primary
  - title: man7 — ssh_config(5)
    url: https://man7.org/linux/man-pages/man5/ssh_config.5.html
    kind: primary
  - title: Arch Wiki — SSH keys
    url: https://wiki.archlinux.org/title/SSH_keys
    kind: practice
---

## Why this matters

SSH is the door to every server you operate. Password authentication is a guess
that can be repeated; a key is a secret you can rotate and scope. Most "SSH is
broken" tickets are one of four things: permissions on the key, the wrong user,
the wrong port, or a host key that changed. You should be able to narrow those
from the client, without guessing on the server.

## The idea

`ssh-keygen` makes a key pair. The private key stays on your machine, mode 600.
The public key goes to the server, appended to `~/.ssh/authorized_keys`. The
server checks that the directory and file are not writable by anyone else; if they
are, it ignores the key. `ssh -v` shows the negotiation. `ssh -G host` prints the
effective client config after all includes and matches, which is better than
reading files and guessing.

```bash
ssh-keygen -t ed25519 -a 100 -C "ops@laptop" -f ~/.ssh/ops_ed25519
chmod 700 ~/.ssh && chmod 600 ~/.ssh/ops_ed25519
ssh-copy-id -i ~/.ssh/ops_ed25519.pub user@host
ssh -G host | grep -E '^(user|hostname|identityfile|port) '
ssh -N -L 8080:127.0.0.1:80 user@host
```

`-L` forwards a local port to a destination reachable from the server. `-N` means
"no command, just the tunnel". `-J` jumps through a bastion. `ProxyJump` in
`~/.ssh/config` is the same thing, written once.

## Build

Use a disposable VM with `openssh-server`, or `ssh localhost` if the container
runs sshd. Do not change sshd on a host you need.

1. Create a dedicated key with a passphrase. Record the fingerprint.
2. Install the public key for your test user. Confirm `ssh -i` works without a
   password prompt.
3. Break it on purpose: `chmod 644` the private key, try again, and record the
   exact refusal. Restore 600.
4. Run `ssh -G` and save the effective user, hostname, port, and identity file in
   `ops/ssh-notes.md`.
5. Open a local forward to a service on the remote loopback and fetch it with
   `curl`. Record the command and the response.
6. Add a `Host ops-lab` block to `~/.ssh/config` with `HostName`, `User`,
   `IdentityFile`, and `IdentitiesOnly yes`. Prove `ssh ops-lab` uses it.

## Stretch

Run `sshd -T` on a test VM and record `permitrootlogin`, `passwordauthentication`,
and `pubkeyauthentication`. Write the three-line config change you would make to
disable passwords and root login, and the restart command. Do not apply it to a
host you cannot console into.

## Traps

> [!WARNING]
> A key with mode 644 is refused by the client before the server sees it. The
> error is about permissions, not about the key being wrong.

> [!WARNING]
> `authorized_keys` and `~/.ssh` must not be group- or world-writable. A home
> directory that is 777 also breaks key auth, even when the files look correct.

> [!WARNING]
> `ssh -L` binds to localhost by default. `-L 0.0.0.0:8080:...` exposes the
> tunnel to your network. Do that only when you mean it, and know the firewall.
