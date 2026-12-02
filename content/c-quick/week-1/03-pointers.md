---
day: 3
title: Pointers and indirection
minutes: 75
type: build
objective: Write a function that returns two values through pointers and explain each address and dereference in it.
done_when:
  - "`./minmax` prints `lo=-7 hi=12`; with a one-element array it prints that value twice"
  - "a separate `crash.c` that dereferences `NULL` terminates with SIGSEGV (shell status 139)"
  - "assigning through a `const int *` fails to compile with a read-only error"
sources:
  - title: Beej's Guide to C — pointers
    url: https://beej.us/guide/bgc/
    kind: primary
  - title: cppreference — pointer declaration
    url: https://en.cppreference.com/w/c/language/pointer
    kind: primary
  - title: pwn.college — Program Security
    url: https://pwn.college/program-security/
    kind: practice
---

## Why this matters

C has one return value, but real functions need to report a result and a status,
or a minimum and a maximum. The answer is an out-parameter: the caller owns the
storage, the function writes through an address. Every library you will read —
`scanf`, `getline`, `stat`, `pthread_create` — uses this shape. Pointers are also
where the first honest segfault comes from, and that is useful: it is the machine
telling you an address was invalid.

## The idea

A pointer holds an address: `&x` gives the address of `x`; `*p` reads or writes
the object there. `int *p` means "pointer to int". `NULL` is address zero, and
dereferencing it is undefined behaviour.

```c
#include <stddef.h>
#include <stdio.h>

static void minmax(const int *a, size_t n, int *lo, int *hi) {
    *lo = *hi = a[0];
    for (size_t i = 1; i < n; i++) {
        if (a[i] < *lo) *lo = a[i];
        if (a[i] > *hi) *hi = a[i];
    }
}

int main(void) {
    int data[] = {3, -7, 12, 0};
    int lo = 0, hi = 0;
    minmax(data, sizeof data / sizeof data[0], &lo, &hi);
    printf("lo=%d hi=%d\n", lo, hi);
    return 0;
}
```

`a` is `const int *`: the function may read through it but not write. `lo` and
`hi` are `int *`: the function writes through them, so the caller sees the
changes. `sizeof data / sizeof data[0]` is the element count while `data` is
still an array in `main`. The function requires `n >= 1`; document that next to
the signature instead of hoping callers remember.

## Build

1. Write `minmax.c` exactly as above. Predict the output before running it.
2. Print `data`, `&data[0]`, `(void *)&data[1]`, `sizeof data`, and `sizeof(int *)`; explain both sizes.
3. Add a `main` branch that passes an array of length 1 and confirm the loop body
   never runs.
4. In a separate `crash.c`, declare `volatile int *p = NULL;` and print `*p`.
   Compile and run it, then record the shell status with `echo $?`.

## Stretch

Change the signature to return a status and write the result into a `struct` out-
parameter: `int minmax(const int *a, size_t n, struct bounds *out)`. Return -1
for `a == NULL` or `n == 0`, and prove the caller cannot forget the check by
compiling with `-Wunused-result` on a marked function.

## Traps

> [!WARNING]
> An uninitialised pointer holds whatever was on the stack. `int *p; *p = 5;`
> writes to a random address, and the crash can land far from that line.

> [!WARNING]
> `*p++` increments the pointer and dereferences the old value; `(*p)++`
> increments the value. The first silently walks your buffer and overruns it.
