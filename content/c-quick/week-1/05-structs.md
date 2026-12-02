---
day: 5
title: Structs and data layout
minutes: 75
type: build
objective: Predict a struct's size and field offsets from alignment rules, then verify them with offsetof.
done_when:
  - "`./layout` prints `size=16` and offsets `0 4 8` for the declared field order on x86-64 Linux or macOS"
  - "moving `double when` before `int code` changes the size to 24, and your printed offsets explain the padding"
  - "`struct record b = a;` copies every field, and changing `b.code` leaves `a.code` unchanged"
sources:
  - title: cppreference — struct declaration
    url: https://en.cppreference.com/w/c/language/struct
    kind: primary
  - title: C17 final draft (N2310) — structure and union specifiers
    url: https://www.open-std.org/jtc1/sc22/wg14/www/docs/n2310.pdf
    kind: primary
  - title: pwn.college — Program Security
    url: https://pwn.college/program-security/
    kind: practice
---

## Why this matters

Every record you parse — a log entry, a packet header, a database row — is a
struct with a layout. Assume tightly packed fields and you read the wrong bytes,
and the bug only appears on a platform with different alignment.

## The idea

A struct is a sequence of fields in declaration order, with padding inserted so
each field starts at an address that is a multiple of its alignment. The struct's
own size is rounded up to the largest alignment it contains, so an array of them
stays aligned. That is why `sizeof` is often larger than the sum of the fields.

```c
#include <stddef.h>
#include <stdio.h>

struct record {
    char level;
    int code;
    double when;
};

int main(void) {
    printf("size=%zu\n", sizeof(struct record));
    printf("level=%zu code=%zu when=%zu\n",
           offsetof(struct record, level),
           offsetof(struct record, code),
           offsetof(struct record, when));
    return 0;
}
```

`char` is one byte, `int` needs four-byte alignment, `double` needs eight. The
compiler leaves three bytes after `level`, puts `code` at 4 and `when` at 8, then
the total is already a multiple of 8. Reordering to `char, double, int` puts
`when` at 8 instead, then `code` at 16, and the size grows to 24.

## Build

1. Write `layout.c` and compile with `cc -Wall -Wextra -Werror layout.c -o layout`.
2. Before running it, write down the predicted size and offsets on paper. Run it
   and compare.
3. Reorder the fields to `char level; double when; int code;` and repeat. Explain
   each padding gap from the alignment rule, not from the output alone.
4. Add a designated initialiser `struct record a = {.code = 7};`, print all three
   fields, copy it to `b`, change `b.code`, and print `a.code` again.
5. Add a function `void bump(struct record *r)` that increments `r->code`, and
   call it with `&a`.

## Stretch

Design a 24-byte header for a fake binary format with a magic number, a version,
a flags bitfield, and a length. Write it with `fwrite`, inspect it with `xxd`,
and read it back field by field instead of casting a buffer to the struct. State
which parts of the layout are guaranteed by C and which are your own convention.

## Traps

> [!WARNING]
> `sizeof(struct record)` is not the sum of its field sizes. Assuming 13 bytes
> here ignores padding, and an array of structs would then step by the wrong
> stride and read misaligned data.

> [!WARNING]
> `memcmp(&a, &b, sizeof a)` is not a struct comparison: padding bytes have
> unspecified values, so identical fields can compare unequal. Compare fields.
