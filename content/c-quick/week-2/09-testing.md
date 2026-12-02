---
day: 9
title: A small test harness
minutes: 75
type: build
objective: Write a self-contained test harness that reports every failure and exits non-zero.
done_when:
  - "`./test_port` prints `OK` and exits 0 across at least eight cases, including `1`, `65535`, `0`, `65536`, `-1`, `80x`, and the empty string"
  - "changing the lower bound from `v < 1` to `v < 0` makes the harness print a `FAIL` line with the source line and exit 1"
  - "the harness prints every failure, not just the first, and the build is warning-free under `-Wall -Wextra -Werror`"
sources:
  - title: cppreference — assert
    url: https://en.cppreference.com/w/c/error/assert
    kind: primary
  - title: man7 — strtol(3)
    url: https://man7.org/linux/man-pages/man3/strtol.3.html
    kind: primary
  - title: pwn.college — Program Security
    url: https://pwn.college/program-security/
    kind: practice
---

## Why this matters

A tool without tests is a tool you are afraid to change. In C the loop is fast:
one file, a handful of cases, and an exit status the shell can check. Writing the
harness yourself also shows you what a framework does.

## The idea

A test is a call, an expected result, and a failure impossible to ignore. The
simplest harness is a counter and a macro: each check prints file and line,
increments the counter, and the program returns non-zero. Cover boundaries and
malformed input, not only the happy path.

```c
#include "port.h"
#include <stdio.h>

static int failures;

#define CHECK(cond) do { \
    if (!(cond)) { \
        printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #cond); \
        failures++; \
    } \
} while (0)

int main(void) {
    int p = 0;
    CHECK(parse_port("80", &p) == 0 && p == 80);
    CHECK(parse_port("0", &p) == -1);
    CHECK(parse_port("65536", &p) == -1);
    CHECK(parse_port("80x", &p) == -1);
    printf("%s\n", failures ? "FAIL" : "OK");
    return failures != 0;
}
```

`#cond` stringifies the expression, so a failure tells you what was being
checked. `do { ... } while (0)` makes the macro a single statement that is safe
inside an `if` without braces.

## Build

1. Write `port.h` with `int parse_port(const char *s, int *out);` and an include
   guard. In `port.c`, use `strtol` and reject whitespace, trailing characters,
   `errno`, and values outside 1..65535.
2. Write `test_port.c` with the harness above and add cases for `1`, `65535`,
   `-1`, `" 80"`, and `""`.
3. Compile with `cc -Wall -Wextra -Werror test_port.c port.c -o test_port` and run it.
4. Change `v < 1` to `v < 0`, rebuild, and confirm a `FAIL` line and exit 1.
5. Restore the bound. Add a test that passes `NULL` as `out` and decide whether
   the API should reject it or document it as a precondition.

## Stretch

Turn the macro into a table of named cases with a function pointer per case, so
the runner prints `PASS` or `FAIL` per name. Run it under ASan/UBSan and make a
failing case produce a report without aborting the whole run.

## Traps

> [!WARNING]
> `assert` disappears when `NDEBUG` is defined, which release builds often do.
> A suite built on `assert` can pass by doing nothing; count and return.

> [!WARNING]
> A macro argument is evaluated once per use. `CHECK(f() == 0 && f() == 0)` calls
> `f` twice, so a stateful function can pass a test that should fail.
