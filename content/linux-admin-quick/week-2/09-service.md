---
day: 9
title: Run a service
minutes: 90
type: build
objective: Put a small HTTP service behind systemd and prove that it survives a crash.
cold_open: 2
done_when:
  - "`curl -fsS localhost:8080` returns JSON with a hostname and a version"
  - the unit is `enabled` and `active`, and `ss -tulpn` shows the listening PID
  - killing the process leaves the unit active again within the restart window
sources:
  - title: systemd manual — systemd.service restart behaviour
    url: https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html#Restart=
    kind: primary
  - title: Python documentation — http.server
    url: https://docs.python.org/3/library/http.server.html
    kind: primary
  - title: Ubuntu Server documentation — services
    url: https://documentation.ubuntu.com/server/how-to/software/start-stop-services/
    kind: practice
---

## Why this matters

A service is a process with an owner, a failure policy, and an address. The
difference between a demo and an operable service is what happens when it exits
unexpectedly, who can read its logs, and which port it actually bound. This
session is the bridge from "I ran a command" to "someone else can restart it at
03:00".

## The idea

systemd supervises the process named by `ExecStart`. `Restart=on-failure` restarts
a non-zero exit; `Restart=always` also restarts a clean exit. `RestartSec` bounds
the loop. `ExecStartPre` is for checks that must pass before the service starts.
`WorkingDirectory`, `EnvironmentFile`, and `User` define the context. The service
manager does not guess your intent; it does exactly what the unit says.

```ini
[Service]
Type=simple
WorkingDirectory=%h/ops
ExecStart=/usr/bin/python3 %h/ops/serve.py
Environment=PORT=8080
Restart=always
RestartSec=3
NoNewPrivileges=yes
PrivateTmp=yes
```

Bind to `127.0.0.1` while developing. A service on `0.0.0.0` is reachable from
every interface, including the one you forgot was attached to a public network.

## Build

1. Write `ops/serve.py`: a stdlib HTTP server on `127.0.0.1:$PORT` that returns
   `{"host": "...", "version": "1"}` for `GET /` and `404` elsewhere. Log one line
   per request to stdout.
2. Create `serve.service` as a systemd user unit with the settings above.
3. `daemon-reload`, `enable --now`, then `curl -fsS localhost:8080`.
4. Record `systemctl --user status serve.service` and `ss -tulpn | grep 8080`.
5. Kill the process with `kill -TERM "$(systemctl --user show -p MainPID --value
   serve.service)"`. Wait five seconds and prove the unit is active with a new PID.
6. Stop it, change `PORT` to a port already in use, start it, and read the bind
   error in `journalctl --user -u serve.service`. Revert and recover.

Do not bind to a public interface in this exercise. If you need a real port, use
the forwarded tunnel from the SSH session.

## Stretch

Add `ExecStartPre=/usr/bin/test -r %h/ops/serve.py` and show the unit fails
cleanly when the file is missing. Then add `MemoryMax=64M` and explain which
failure mode that changes.

## Traps

> [!WARNING]
> `Type=simple` starts the unit as soon as the process is forked. It does not mean
> the port is ready. Add a health check or accept that the first request may fail.

> [!WARNING]
> `Restart=always` with a typo in `ExecStart` creates a restart loop that fills the
> journal. Read the first failure, not the thousandth restart.

> [!WARNING]
> A user unit stops when the last session for that user ends unless lingering is
> enabled. `loginctl enable-linger "$USER"` is the fix; it is a real security
> decision on a shared host.
