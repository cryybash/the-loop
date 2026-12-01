---
day: 5
title: Units and the service manager
minutes: 90
type: build
objective: Write a user unit, control it with systemctl, and read its state without guessing.
cold_open: 1
done_when:
  - "`systemctl --user is-active tick.service` prints active and `is-enabled` prints enabled"
  - the journal shows at least two timestamp entries written by the unit
  - "`systemctl --user disable --now tick.service` stops it and a second start works again"
sources:
  - title: systemd manual — systemd.service
    url: https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
    kind: primary
  - title: systemd manual — systemctl
    url: https://www.freedesktop.org/software/systemd/man/latest/systemctl.html
    kind: primary
  - title: Arch Wiki — systemd
    url: https://wiki.archlinux.org/title/Systemd
    kind: practice
---

## Why this matters

Sooner or later every "just run it in a terminal" process dies with the terminal,
fails to start on boot, or restarts in a loop nobody watches. A unit file is the
contract that makes a process operable: what to run, as whom, when to restart, and
where its logs go. You will read far more units than you write, so the goal is to
look at one and predict what the service manager will do.

## The idea

A unit has sections. `[Unit]` describes ordering and dependencies. `[Service]`
describes the process. `[Install]` describes what `enable` means. `WantedBy=` is
not "run now"; it is "create this symlink so the target pulls the unit in".

```ini
[Unit]
Description=Tick
After=default.target

[Service]
Type=simple
ExecStart=%h/ops/tick.sh
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
```

`systemctl start` acts now. `systemctl enable` acts at the next boot (or login,
for user units). `enable --now` does both. `status` shows the last exit code and
the most recent log lines; `journalctl -u` shows the history. If a unit fails,
read the first error, not the last line of a restart loop.

## Build

Use a VM or a container that runs systemd. If `systemctl --user` cannot connect,
run `loginctl enable-linger "$USER"` or use a VM; do not fake the unit test.

1. Create `ops/tick.sh` that appends an ISO timestamp to `ops/tick.log` and exits 0.
2. Create `~/.config/systemd/user/tick.service` with `Type=simple`,
   `ExecStart=%h/ops/tick.sh`, and `Restart=on-failure`.
3. Run `systemctl --user daemon-reload`, then `enable --now tick.service`.
4. Add a `tick.timer` that runs it every 30 seconds, or change the script to loop
   with `sleep 10` and use `Type=simple`. Pick one model and say why.
5. Record `systemctl --user status`, `is-enabled`, and `journalctl --user -u
   tick.service -n 10` in `ops/unit-notes.md`.
6. Break it on purpose: point `ExecStart` at a missing file, reload, start, and
   read the failure. Fix it and prove recovery.

## Stretch

Add `ProtectSystem=strict`, `PrivateTmp=yes`, and `NoNewPrivileges=yes` to the
unit, reload, restart, and run `systemd-analyze security --user tick.service`.
Record the exposure score before and after and name the two settings that changed
it most.

## Traps

> [!WARNING]
> Editing a unit file does nothing until `daemon-reload`. `restart` alone runs the
> old definition and produces a confusing "why is my change ignored" loop.

> [!WARNING]
> `enable` does not start. `start` does not survive a reboot. Use `enable --now`
> when you mean both, and check `is-enabled` and `is-active` separately.

> [!WARNING]
> A `Type=simple` service that forks and exits is immediately "inactive". If the
> program daemonizes, use `Type=forking` or, better, run it in the foreground.
