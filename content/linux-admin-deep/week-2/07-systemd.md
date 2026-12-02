---
day: 7
title: Unit dependencies and overrides
minutes: 90
type: build
objective: Build a template unit, run two instances, and override one setting without editing the unit.
build: Write worker@.service as a template, start two instances, and add a drop-in override for one instance. Inspect the merged unit with systemctl cat and the dependency tree with systemctl list-dependencies.
done_when:
- both instances are active with different arguments
- systemctl cat shows the drop-in only for the overridden instance
- the dependency tree explains the start order
sources:
- title: systemd manual
  url: https://www.freedesktop.org/software/systemd/man/latest/
  kind: primary
- title: Arch Wiki
  url: https://wiki.archlinux.org/
  kind: practice
- title: Ubuntu Server documentation
  url: https://documentation.ubuntu.com/server/
  kind: primary
---

## Why this matters

Copying a unit file and editing it in place works until you need two instances,
or until a package upgrade overwrites your change. Templates and drop-ins are
how systemd expects you to do both: one unit definition, many instances, and
per-instance overrides that survive upgrades because they live in a separate
directory. Reading the merged result with `systemctl cat` is the skill that stops
"but the file says" arguments.

## The idea

A template unit has an `@` before the suffix: `worker@.service`. Starting
`worker@one.service` sets the `%i` specifier to `one`, which you can use in
`ExecStart`, `EnvironmentFile`, or the description. The instance name is data,
not a filename, so `worker@two` needs no second unit file.

Drop-ins are fragments in `<unit>.d/*.conf`, read in lexical order after the main
file. For a template instance the directory is named for the instance:
`/etc/systemd/system/worker@one.service.d/`. A drop-in on the template itself,
`worker@.service.d/`, applies to every instance. Later assignments win for
single-valued settings; list settings such as `ExecStart=` need an empty
assignment first to clear the inherited value.

```bash
cp worker@.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now worker@one.service worker@two.service
systemctl cat worker@one.service
systemctl show -p After,Requires,Wants worker@one.service
```

`After=` is ordering. `Requires=` and `Wants=` are requirements. A unit can be
ordered after something it does not require, and can require something it is not
ordered against; both are common bugs.

## Build

1. Write `/etc/systemd/system/worker@.service` as a `Type=simple` unit whose
   `ExecStart` passes `%i` to a small script, with `Restart=on-failure`.
2. Start `worker@one` and `worker@two`. Show both are active and that each
   process received a different argument.
3. Create a drop-in for `worker@one` only that sets an environment variable or a
   different `ExecStart`. `daemon-reload`, restart that instance, and prove
   `worker@two` is unaffected.
4. Run `systemctl cat` for both instances. The output must show the drop-in in
   one and not the other.
5. Add `After=network-online.target` and `Wants=network-online.target`, then read
   `systemctl list-dependencies worker@one.service` and explain the start order.
6. Write `ops/units.md` with the unit, the drop-in, both `cat` outputs, and a
   sentence separating ordering from requirement.

## Stretch

Add a second drop-in with a higher-numbered filename that overrides the first,
and show the merge order in `systemctl cat`. Then use `systemd-delta` to list
every overridden file on the host.

## Traps

> [!WARNING]
> `systemctl restart` does not read a changed unit file. Without
> `daemon-reload` you restart the old definition and the change appears to do
> nothing; systemd prints a warning about the unit file changing on disk, and it
> is easy to scroll past.

> [!WARNING]
> `After=` alone does not start anything. If your unit must have a dependency
> running, you need `Requires=` or `Wants=` as well, and stopping a `Requires=`
> dependency stops the dependent too. Ordering without a requirement is a
> promise about sequence, not about presence.
