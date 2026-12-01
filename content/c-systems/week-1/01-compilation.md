---
day: 1
title: Compilation model
minutes: 75
type: build
objective: Name every stage between a source file and a running process.
cold_open: 1
done_when:
  - you can name each stage's input and output from memory
  - touching util.c rebuilds only util.o and the link step, and you triggered an undefined-reference error on purpose
  - you can explain T versus U in nm for your own symbols
sources:
  - title: Beej's Guide to C — compilation and linking
    url: https://beej.us/guide/bgc/
    kind: primary
  - title: ELF specification
    url: https://refspecs.linuxfoundation.org/elf/elf.pdf
    kind: primary
  - title: pwn.college — Program Security
    url: https://pwn.college/program-security/
    kind: practice
---

## Why this matters

In Python one command does everything, so there is only one way to fail: a
traceback at line N. In C four things happen, and each fails with its own
vocabulary. "Undefined reference" is not a syntax error and no amount of staring
at the marked line will fix it — the linker is talking about a name, not a file.
Learning to tell compiler errors from linker errors is most of what "I can read C
build output" actually means, and it is the prerequisite for every session after
this one.

## The idea

Four stages, four artifacts. The preprocessor pastes text (`#include` is literal
inclusion, nothing smarter). The compiler turns one translation unit into
assembly. The assembler turns assembly into an object file with symbols and
relocations. The linker resolves those names against other objects and libraries
and emits an ELF.

A header holds declarations — promises that a name exists somewhere. A `.c` file
holds definitions — the thing itself. The linker only sees names, which is why a
missing definition is a *link* failure and a missing prototype is a *compiler*
warning:

```c
/* util.h */
#ifndef UTIL_H
#define UTIL_H
#include <stddef.h>
size_t str_len(const char *s);
#endif

/* util.c */
#include "util.h"
size_t str_len(const char *s)
{
    const char *p = s;
    while (*p) p++;
    return (size_t)(p - s);
}
```

The include guard matters because `util.h` will eventually be included from two
files in one program, and without it you get two copies of the declaration in one
translation unit. Declarations tolerate that; a function *definition* in a header
does not, and the error appears at link time in the other translation unit — a
classic detour that costs an hour.

## Build

Work in `~/lab/c/day01`. The artifact is a two-object binary plus `stages.md`
naming every stage's input and output.

1. Create `util.h` and `util.c` as above, then `main.c` that includes `util.h` and
   prints `str_len("hello")` with `%zu`.
2. Preprocess only: `gcc -std=c17 -E util.c -o util.i`, then `wc -l util.i`.
   It is over a thousand lines, almost all of it `stddef.h`. That is the honest
   size of your translation unit.
3. Assemble and compile separately:
   `gcc -std=c17 -Wall -Wextra -Werror -g -O0 -S util.c -o util.s` and read the
   first 20 lines, then `gcc ... -c util.c -o util.o`.
4. `file util.o` and `nm util.o`. You should see `T str_len` — defined, in the
   text section. Then compile `main.c` alone to `main.o` and run `nm main.o`:
   `U str_len` — undefined, and `T main`.
5. Link: `gcc main.o util.o -o hello`, run it, then
   `readelf -h hello | head -20` and `file hello`. Note the entry point and the
   ELF type; you'll read both again on day 18.
6. Change the string in `main.c` to `"hello, world"`, rebuild only `main.o` and
   relink, and confirm the output changed. Then change `util.c` instead and watch
   which files get rebuilt. You are doing by hand what a Makefile does on day 13.
7. Break it on purpose: rename the definition in `util.c` to `str_len2`, recompile
   `util.o`, and link. Record the exact `undefined reference` line and write one
   sentence in `stages.md` saying which stage failed and why the compiler was
   silent.
8. Fill in `stages.md`: four rows, each with input, output, and the command you
   ran. That table is the artifact you'll check yourself against next week.

## Stretch

Build a static library from the same source — `ar rcs libutil.a util.o` — then
link with `-L. -lutil`, and in a second build `-fPIC -shared` into `libutil.so`
and run it with `LD_LIBRARY_PATH=. ./hello`. Compare `ldd` on both. You have just
previewed day 13, including the part where the dynamic loader looks for the `.so`
at runtime and the static binary does not care.

## Traps

> [!WARNING]
> Calling `str_len` without including its prototype compiles with only a warning,
> and the compiler assumes the return type is `int`. On x86-64 a `size_t` return
> then gets truncated to 32 bits — it works for "hello", fails for your 5 GB file,
> and the bug is nowhere near the call site.

> [!WARNING]
> `#include` is textual. Define a function in a header and include it from two
> `.c` files and you get `multiple definition of ...` from the linker, pointing
> at the second object file, never at the header that caused it.

> [!WARNING]
> `-Werror` makes your build depend on the compiler's warning set. A newer GCC or
> a different `-O` level can warn about code that was clean yesterday, so pin the
> toolchain in anything you intend to keep.
