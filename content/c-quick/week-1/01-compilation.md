---
day: 1
title: From source to executable
minutes: 75
type: build
objective: Split one program into two translation units and explain every stage that turns them into an executable.
done_when:
  - "`./hello` prints `hello, world`, and deleting `main.o` then relinking fails with an undefined reference to `main`"
  - "`nm main.o` shows `U greet` and `T main`; `nm hello` shows `T greet`"
  - "touching `greet.c` rebuilds `greet.o` and relinks, while `main.o` keeps its old timestamp"
sources:
  - title: Beej's Guide to C — compilation and linking
    url: https://beej.us/guide/bgc/
    kind: primary
  - title: GCC manual — overall options
    url: https://gcc.gnu.org/onlinedocs/gcc/Overall-Options.html
    kind: primary
  - title: pwn.college — Program Security
    url: https://pwn.college/program-security/
    kind: practice
---

## Why this matters

A build error belongs to a specific stage: "undefined reference" is a linker
complaint, "implicit declaration" is a preprocessing problem, and a missing `.o`
is a Makefile problem. Treat `cc` as opaque and you cannot tell which you have.

## The idea

`cc` is a driver for four programs. The preprocessor expands `#include` and
macros into a `.i` file; the compiler turns that into assembly (`.s`); the
assembler turns assembly into an object file (`.o`) with a symbol table; the
linker resolves symbols across objects and libraries. The three files:

```c
/* greet.h */
#ifndef GREET_H
#define GREET_H
void greet(const char *name);
#endif
/* greet.c */
#include <stdio.h>
#include "greet.h"
void greet(const char *name) {
    printf("hello, %s\n", name);
}
/* main.c */
#include "greet.h"
int main(void) {
    greet("world");
    return 0;
}
```

A declaration says a symbol exists; a definition gives it a body. `main.o` marks
`greet` undefined (`U`), and the linker finds the body in `greet.o`.

## Build

1. Create `greet.h`, `greet.c`, and `main.c` as above.
2. Run each stage separately and keep the intermediate files:

   ```sh
   cc -Wall -Wextra -Werror -E main.c -o main.i
   cc -Wall -Wextra -Werror -S main.c -o main.s
   cc -Wall -Wextra -Werror -c main.c -o main.o
   cc -Wall -Wextra -Werror -c greet.c -o greet.o
   cc main.o greet.o -o hello
   ```

3. Run `./hello`, inspect both symbol tables, and skim `main.i`.
4. Delete `main.o`, try `cc greet.o -o hello`, read the link error, recreate it.
5. Touch `greet.c`, rebuild, relink, and compare timestamps with
   `ls -l --time-style=full-iso main.o greet.o hello`.

## Stretch

Add `int add(int a, int b)` in a third file. Build a static archive with
`ar rcs libutil.a add.o`, link with `-L. -lutil`, and explain link order.

## Traps

> [!WARNING]
> `#include "greet.h"` searches the current directory first; `<greet.h>` searches
> the system path. Angle brackets for your own header fail on a clean machine.

> [!WARNING]
> `cc main.c greet.c -o hello` is not separate compilation. It recompiles both
> files every time and hides the object-file boundary you are learning.
