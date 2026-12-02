---
day: 8
title: gdb and sanitizers
minutes: 75
type: build
objective: Locate an off-by-one read with a debugger and a sanitizer, then prove the fix with both.
done_when:
  - "AddressSanitizer reports `stack-buffer-overflow` and names the `total += a[i]` line after the loop bound"
  - "in gdb, `print i` and `print n` both show 4 at the last iteration, and `bt` shows `sum` called from `main`"
  - "after changing `<=` to `<`, the program prints `10` and both ASan and UBSan exit clean"
sources:
  - title: GDB documentation
    url: https://sourceware.org/gdb/current/onlinedocs/gdb/
    kind: primary
  - title: Clang — AddressSanitizer
    url: https://clang.llvm.org/docs/AddressSanitizer.html
    kind: primary
  - title: pwn.college — Program Security
    url: https://pwn.college/program-security/
    kind: practice
---

## Why this matters

A crash tells you the program died; it does not tell you which source line lied
about a length. Debuggers and sanitizers answer different halves of that
question. The sanitizer knows the bounds of every allocation and stops at the
first bad access with a stack trace. The debugger lets you inspect the loop
variable, the count, and the call stack at the moment before the access. You need
both, and you need to trust neither as a substitute for reading the code.

## The idea

Compile with `-g` so the binary keeps source line information, and with
`-fno-omit-frame-pointer` when you plan to read stacks. ASan instruments every
load and store and keeps redzones around stack and heap objects. GDB stops the
process and lets you evaluate expressions in the selected frame: `print`,
`next`, `step`, `bt`, `frame`, and `x` for raw memory.

```c
#include <stdio.h>

static int sum(const int *a, int n) {
    int total = 0;
    for (int i = 0; i <= n; i++)   /* seeded bug: should be i < n */
        total += a[i];
    return total;
}

int main(void) {
    int a[4] = {1, 2, 3, 4};
    printf("%d\n", sum(a, 4));
    return 0;
}
```

The loop reads `a[4]`, one past a four-element array. Without instrumentation
that byte may be zero and the program prints the right answer by accident. ASan
poisons the redzone and turns the accident into a report.

## Build

1. Write `buggy.c` exactly as shown and compile:
   `cc -Wall -Wextra -Werror -g -O0 -fsanitize=address,undefined buggy.c -o buggy`.
2. Run `./buggy` and read the report from the top: the access line, the object,
   and the frame. Write down the line number ASan names.
3. Rebuild without sanitizers: `cc -Wall -Wextra -Werror -g -O0 buggy.c -o buggy`.
   Start `gdb -q ./buggy`, then `break sum`, `run`, `print n`, and `next` until
   the loop is about to read the fifth element. Use `print i`, `print total`, and
   `x/6dw a`.
4. Run `bt` and `frame 1`; confirm `main` passed the literal `4`.
5. Fix the bound to `i < n`, rebuild both ways, and require clean output and
   clean sanitizer runs.

## Stretch

Replace the array with a heap allocation and use a gdb watchpoint:
`watch total`, `continue`, and inspect which write changes it. Then run the same
binary under `valgrind --leak-check=full` and explain why Valgrind reports
nothing for a stack overflow that ASan catches.

## Traps

> [!WARNING]
> Debugging an optimised build loses information: `-O2` can keep `i` in a
> register, reorder the loop, or report `<optimized out>`. Use `-O0` or `-Og`.

> [!WARNING]
> The top ASan frame is where the bad access happened, not where the wrong length
> was computed. Read the call stacks below it before changing that line.
