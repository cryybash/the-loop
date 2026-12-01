---
day: 8
title: malloc, free, realloc
minutes: 90
type: build
objective: Grow a dynamic array to a million elements without leaking or corrupting the heap.
cold_open: 2
done_when:
  - the vector pushes 1,000,000 ints and ASan and UBSan report nothing
  - leak, double free, and use-after-free each produce a distinct report naming a line
  - every realloc lands in a temporary before it is assigned back
sources:
  - title: CS:APP Malloc Lab — implement an allocator
    url: https://csapp.cs.cmu.edu/3e/malloclab.pdf
    kind: practice
  - title: Clang AddressSanitizer
    url: https://clang.llvm.org/docs/AddressSanitizer.html
    kind: primary
  - title: Valgrind manual — Memcheck
    url: https://valgrind.org/docs/manual/manual.html
    kind: primary
---

## Why this matters

`list.append` grows, and the memory goes away when the list does. Nothing in C
does either. Every leak, every double free, and every use-after-free you will meet
in exploit work starts as the same ordinary mistake: a buffer that grew, a length
and a capacity that drifted apart, or a pointer that was freed and kept. This is
the session where heap bugs stop being scary and become readable, because you
build one on purpose and the sanitizer shows you exactly which line did it.

## The idea

`malloc(n)` returns a pointer to at least `n` bytes of indeterminate content.
`free(p)` requires the pointer `malloc` gave you, exactly once; it does not null
anything, and it cannot check that you kept your promise. `realloc(p, n)` returns a
pointer to `n` bytes and **may move the block**, so the old pointer is invalid
after a *successful* call — and still valid after a failed one.

That asymmetry is why a dynamic array keeps `len` and `cap` apart, and why growth
doubling gives amortised O(1) appends:

```c
typedef struct { int *data; size_t len, cap; } vec_int;

int vec_push(vec_int *v, int x)
{
    if (v->len == v->cap) {
        size_t cap = v->cap ? v->cap * 2 : 8;
        int *tmp = realloc(v->data, cap * sizeof *tmp);
        if (!tmp) return -1;            /* v->data is still valid */
        v->data = tmp;
        v->cap = cap;
    }
    v->data[v->len++] = x;
    return 0;
}
```

`sizeof *tmp` instead of `sizeof(int)` means the allocation stays correct if the
element type ever changes. The temporary means a failed `realloc` leaves you with
your original block instead of a leak — the single most common bug in C written by
people who learned it from a tutorial that wrote `v->data = realloc(v->data, ...)`.

## Build

Work in `~/lab/c/day08`. The artifact is a sanitizer-clean vector and a directory
of three saved crash reports you can explain line by line.

1. Create `vec.h`, `vec.c`, and `main.c`. `main` pushes the integers 1 to
   1,000,000, sums them, prints the sum and final capacity, and frees the vector.
2. Build with sanitizers:
   `gcc -std=c17 -Wall -Wextra -Werror -g -O1 -fsanitize=address,undefined vec.c main.c -o vec`.
   `-O1` keeps the reports readable; `-O2` inlines frames you wanted to see.
3. Run `./vec`, then `/usr/bin/time -v ./vec` and read `Maximum resident set size`.
   Explain the gap between 4 MB of `int` and what you actually used — doubling
   means up to 2× waste, plus allocator metadata.
4. Write `bugs.c` with three functions behind an argv flag: `leak`, `double`, and
   `uaf`. Build it the same way and run each one separately, saving the full
   output to `reports/leak.txt`, `reports/double.txt`, `reports/uaf.txt`.
5. For the leak, also run `valgrind --leak-check=full --show-leak-kinds=all ./bugs leak`
   and compare its summary with ASan's. They describe the same bug in different
   words; both are correct.
6. Fix the vector properly: check the `realloc` temporary, guard the capacity
   doubling against overflow (`cap > SIZE_MAX / 2`), and add `vec_free` that frees
   and then sets `data` to `NULL`, `len` and `cap` to zero.
7. Re-run `./vec` and Valgrind. You want ASan silent and Valgrind reporting every
   heap block freed. A single "still reachable" block usually means you allocated
   and never tracked it, not that the allocator leaked.
8. In each report file, add one line at the top: the function and line number the
   tool blamed. That index is the artifact — next time a report appears you'll
   know which one you're looking at within seconds.

## Stretch

Add `vec_int *vec_read(FILE *f)` that reads an unknown number of integers, growing
as it goes, and returns `NULL` on allocation failure. Then test `realloc(p, 0)`
and `malloc(0)` on your libc and write down what happens: glibc frees the block and
returns `NULL`, but the standard leaves it implementation-defined. The point is to
look it up instead of assuming, because the assumption is what breaks on another
platform.

## Traps

> [!WARNING]
> `p = realloc(p, n)` leaks the original block when `realloc` fails and returns
> `NULL`. You have lost the only pointer to memory you still own, and ASan will
> report it as a leak at exit with no hint that `realloc` was involved.

> [!WARNING]
> A use-after-free often "works": the freed block still holds your bytes until
> something else claims it. ASan poisons freed memory precisely because this bug
> is invisible without it. A double free corrupts allocator metadata and crashes
> later, somewhere unrelated.

> [!WARNING]
> `sizeof(p)` is the size of a pointer, not the array. Use `sizeof *p` for
> elements, and check `n * sizeof *p` for overflow before you allocate — on a
> 32-bit build that multiplication is where a small integer becomes a heap
> overflow.
