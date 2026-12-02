---
day: 6
title: Stack, heap, and malloc
minutes: 75
type: build
objective: Grow a dynamic array to a million integers without leaking, double-freeing, or reading freed memory.
done_when:
  - "`./vec` prints `1000000 999999` and exits 0 under `-fsanitize=address,undefined`"
  - "one bug at a time, a leak, a double free, and a use-after-free each produce a distinct sanitizer report naming the source line"
  - "the growth check returns -1 when `cap > SIZE_MAX / sizeof *p`, and a failed `realloc` keeps the original pointer valid"
sources:
  - title: cppreference — realloc
    url: https://en.cppreference.com/w/c/memory/realloc
    kind: primary
  - title: Clang — AddressSanitizer
    url: https://clang.llvm.org/docs/AddressSanitizer.html
    kind: primary
  - title: pwn.college — Program Security
    url: https://pwn.college/program-security/
    kind: practice
---

## Why this matters

Fixed arrays are fine until the input is bigger than you guessed. A log file or
list of matches needs to grow at runtime, and that means the heap — where leaks,
use-after-free, and double frees live.

## The idea

Local variables and fixed arrays live on the stack and disappear when the
function returns. `malloc` reserves bytes on the heap and keeps them until you
call `free`. The usual dynamic array keeps a pointer, a length, and a capacity;
when the length reaches the capacity, it allocates a larger block, copies, and
frees the old one. `realloc` does that for you, but it may move the block, so the
result must be checked before it replaces your only pointer.

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct vec { int *data; size_t len, cap; };

static int push(struct vec *v, int x) {
    if (v->len == v->cap) {
        size_t cap = v->cap ? v->cap * 2 : 4;
        if (cap > SIZE_MAX / sizeof *v->data) return -1;
        int *p = realloc(v->data, cap * sizeof *p);
        if (!p) return -1;
        v->data = p;
        v->cap = cap;
    }
    v->data[v->len++] = x;
    return 0;
}
```

`sizeof *p` is the size of one element, so the multiplication stays correct if
the element type changes. Checking the multiply before it happens avoids the
wraparound that would otherwise allocate a tiny buffer for a huge capacity.

## Build

1. Write `vec.c` with the struct and `push`, plus a `main` that pushes 0 to
   999999 and prints `v.len` and `v.data[999999]`.
2. Free the buffer and return 0. Compile with
   `cc -Wall -Wextra -Werror -g -fsanitize=address,undefined vec.c -o vec`.
3. Run it, then rerun with `ASAN_OPTIONS=detect_leaks=1 ./vec`.
4. Write `bugs.c` with a mode argument: `leak` allocates and never frees,
   `double` frees twice, `uaf` writes after `free`. Run each mode separately and
   read the report's line number and allocation stack.
5. Fix the vector until both sanitizers are silent, then explain why `free(NULL)`
   is allowed but freeing a stack address is not.

## Stretch

Add `pop`, `free_vec`, and a `reserve(struct vec *, size_t)` that grows to an
exact capacity. Then shrink a million-element vector to length zero and confirm
ASan still reports zero leaks after `free_vec`.

## Traps

> [!WARNING]
> `p = realloc(p, n)` leaks the old block when `realloc` returns `NULL`: the
> original pointer is still valid but now unreachable. Assign to a temporary.

> [!WARNING]
> Reading or writing after `free` is undefined behaviour, and the memory often
> still holds the old bytes, so the program appears to work. ASan poisons it.
