---
day: 3
title: The init contract
minutes: 75
type: build
objective: Write an init that runs as PID 1, mounts the pseudo filesystems, reaps a child, and powers off.
done_when:
  - "the boot log prints `init: pid 1`, an uptime line, and `init: reaped child`, then QEMU exits on its own without `Ctrl-A X`"
  - with the `mount("proc", ...)` call removed, the program reports `/proc/uptime` unavailable and the kernel panics when init exits
  - restoring the mount brings the clean power-off back, and `echo $?` after QEMU exits prints 0
sources:
  - title: Linux kernel documentation — init and the "no init found" message
    url: https://www.kernel.org/doc/html/latest/admin-guide/init.html
    kind: primary
  - title: Linux man-pages — reboot(2)
    url: https://man7.org/linux/man-pages/man2/reboot.2.html
    kind: primary
  - title: Linux man-pages — mount(2)
    url: https://man7.org/linux/man-pages/man2/mount.2.html
    kind: primary
---

## Why this matters

The kernel does not start your application, a shell, or a login prompt. It starts
exactly one program and hands it the machine; everything else is its descendant,
and if it exits the kernel panics. An embedded product that "boots but does
nothing" is usually a broken init, and the first question is "what did PID 1 do?"

## The idea

PID 1 has three duties a normal program does not:

1. **Own the tree.** Orphans are re-parented to it; zombies wait for `wait()`.
2. **Prepare the namespace.** Only `rootfs` and `devtmpfs` are mounted for you.
3. **End deliberately.** Shutdown is `reboot(RB_POWER_OFF)`, not `exit()`.

The kernel gives init one concession: signals whose default action would kill it
are ignored unless it installs a handler. A `SIGTERM` to PID 1 does nothing, which
is why every real init implements its own shutdown path.

```c
int main(void) {
    printf("init: pid %d\n", getpid());
    mount("proc", "/proc", "proc", 0, NULL);
    mount("sysfs", "/sys", "sysfs", 0, NULL);
    FILE *f = fopen("/proc/uptime", "r");
    char line[64] = {0};
    if (f) { fgets(line, sizeof line, f); fclose(f); }
    printf("init: uptime %s", line[0] ? line : "unavailable\n");
    if (fork() == 0) _exit(0);
    wait(NULL);
    printf("init: reaped child\n");
    fflush(stdout);
    sync();
    reboot(RB_POWER_OFF);
    return 1;
}
```

## Build

1. Write `lab/init.c` with the body above plus `sys/mount.h`, `sys/reboot.h`,
   `sys/wait.h`, and `unistd.h`.
2. Build into the session 2 tree: `aarch64-linux-gnu-gcc -static -O2 -Wall -o rootfs/init lab/init.c`.
3. Repack (`cd rootfs && find . -print0 | cpio --null -o -H newc | gzip -9 > ../rootfs.cpio.gz`)
   and boot the session 2 command: the guest shuts itself down and QEMU returns.
4. Check `echo $?`. Zero means the guest powered off cleanly, not that QEMU crashed.
5. Remove the `mount("proc", ...)` line, rebuild, boot: the uptime line says
   `unavailable`. Then also remove the `reboot()` call and watch the kernel panic
   when PID 1 returns. Put both back and confirm the clean shutdown returns.
6. Read the log: `Run /init as init process`, your lines, no panic. That absence
   is the artifact.

## Stretch

Install a `SIGTERM` handler that prints a line and calls `reboot(RB_POWER_OFF)`,
then have a child sleep and signal PID 1 (this init has no shell). Compare with the
handler removed and explain why a service manager needs the same hook.

## Traps

> [!WARNING]
> `printf` is buffered and `reboot()` does not flush stdio. Without `fflush` (or a
> write to fd 1) the last lines vanish and a working init looks like it died early.

> [!WARNING]
> Do not test shutdown by exiting. An `exit()` from PID 1 panics the kernel, which
> looks like your poweroff failed. Every return path in init must end in `reboot()`
> or `exec()` of something that will.
