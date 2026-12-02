---
day: 2
title: Types, sizes, and ranges
minutes: 75
type: build
objective: Predict every sizeof and integer range on your machine, then parse an int that rejects overflow.
done_when:
  - "`./intcheck` prints the size and range of `char`, `int`, `long`, and `size_t`, matching your platform headers"
  - "`./intcheck 2147483647` prints `2147483647`, while `2147483648` and `-2147483649` exit 1"
  - "`./intcheck 12x`, `./intcheck \"\"`, and a 30-digit number all exit 1 instead of wrapping"
sources:
  - title: cppreference — C arithmetic types
    url: https://en.cppreference.com/w/c/language/arithmetic_types
    kind: primary
  - title: Beej's Guide to C — types
    url: https://beej.us/guide/bgc/
    kind: primary
  - title: pwn.college — Program Security
    url: https://pwn.college/program-security/
    kind: practice
---

## Why this matters

Most C bugs blamed on pointers are type bugs: a value that did not fit, a format
specifier that read the wrong number of bytes, or a `long` squeezed into an `int`.
Know the widths and the conversion rules, and `sizeof` becomes a property of your
platform rather than a number you memorised.

## The idea

C integer types have minimum ranges, not fixed widths. `char` is one byte, but
whether it is signed is implementation-defined. `int` is at least 16 bits; on
every desktop you will touch it is 32. `long` is 32 bits on 64-bit Windows and 64
bits on Linux and macOS. `size_t` is the unsigned type of `sizeof`: print it with
`%zu`, never cast it to `int` casually.

```c
#include <limits.h>
#include <stdio.h>

int main(void) {
    printf("char   %zu %d..%d\n", sizeof(char), CHAR_MIN, CHAR_MAX);
    printf("int    %zu %d..%d\n", sizeof(int), INT_MIN, INT_MAX);
    printf("long   %zu %ld..%ld\n", sizeof(long), LONG_MIN, LONG_MAX);
    printf("size_t %zu\n", sizeof(size_t));
    return 0;
}
```

Converting text to a number needs three checks: the parse consumed the whole
string, it did not set `errno`, and the value fits the destination. `strtol`
returns a `long`, so compare against `INT_MIN` and `INT_MAX` before casting; add
`<errno.h>` and `<stdlib.h>`.

## Build

1. Write `intcheck.c` with the table above plus a `parse_int` function:

   ```c
   static int parse_int(const char *s, int *out) {
       char *end = NULL;
       errno = 0;
       long v = strtol(s, &end, 10);
       if (errno || end == s || *end != '\0' || v < INT_MIN || v > INT_MAX)
           return -1;
       *out = (int)v;
       return 0;
   }
   ```

2. In `main`, print the table; no arguments returns 0, extra arguments return 2.
3. Parse the argument, print it on success, or print `not an int` and exit 1.
4. Run the table once, then test the boundaries and malformed inputs above.
5. Add `_Static_assert(sizeof(int) == 4, "32-bit int");` and say what breaks elsewhere.

## Stretch

Print `UINT_MAX`, `LLONG_MIN`, and `LLONG_MAX`, then accept a `k` or `M` suffix
with overflow checking at each step; `3000000k` must be rejected, not wrapped.

## Traps

> [!WARNING]
> `printf("%d", some_long)` is undefined behaviour, not a formatting glitch: the
> variadic call passes a `long` where `%d` reads an `int`.

> [!WARNING]
> `atoi` has no error channel. It returns 0 for `"abc"` and undefined behaviour
> for out-of-range input, so `atoi(s) == 0` cannot distinguish it from zero.
