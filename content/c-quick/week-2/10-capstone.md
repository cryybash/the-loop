---
day: 10
title: "Ship the tool: a log summariser"
minutes: 120
type: project
objective: Ship a log summariser that counts levels in a real file, rejects bad input, and runs clean under sanitizers.
done_when:
  - "`./logsum sample.log` reports the same per-level totals as `awk '{print $1}' sample.log | sort | uniq -c`"
  - "a file with 17 distinct levels exits 1 with `too many levels`, while a blank-line-only file prints nothing and exits 0"
  - "a 100,000-line file processes under ASan/UBSan with no leak or bounds report"
sources:
  - title: man7 — getline(3)
    url: https://man7.org/linux/man-pages/man3/getline.3.html
    kind: primary
  - title: cppreference — sscanf
    url: https://en.cppreference.com/w/c/io/fscanf
    kind: primary
  - title: pwn.college — Program Security
    url: https://pwn.college/program-security/
    kind: practice
---

## Why this matters

Most small tools read a file, extract a field, aggregate, and fail correctly. This
one combines every earlier session and runs on a file you did not hand-craft.

## The idea

Read with `getline`, take the first field with `sscanf("%15s")`, and keep an
array of `level, count` records. Linear search is fine; reject a 17th level.

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct count { char level[16]; unsigned long n; };

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s FILE\n", argv[0]); return 2; }
    FILE *f = fopen(argv[1], "r");
    if (!f) { perror(argv[1]); return 1; }
    struct count c[16] = {0};
    size_t used = 0, cap = 0;
    char *line = NULL;
    while (getline(&line, &cap, f) != -1) {
        char level[16];
        if (sscanf(line, "%15s", level) != 1) continue;
        size_t i = 0;
        while (i < used && strcmp(c[i].level, level)) i++;
        if (i == used) {
            if (used == 16) { fputs("too many levels\n", stderr); free(line); fclose(f); return 1; }
            snprintf(c[used++].level, 16, "%s", level);
        }
        c[i].n++;
    }
    free(line);
    fclose(f);
    for (size_t i = 0; i < used; i++) printf("%-16s %lu\n", c[i].level, c[i].n);
    return 0;
}
```

The width in `%15s` is the point: unbounded `%s` into `char level[16]` repeats the day-4 overflow.

## Build

1. Create `sample.log` with repeated levels, a blank line, leading spaces, a 4096-character line.
2. Implement the counter in `logsum.c`, or split it into `count.c`/`count.h`.
3. Compile with `cc -Wall -Wextra -Werror -g logsum.c -o logsum`; compare totals
   with `awk` and `uniq -c`.
4. Test no argument, a missing file, a directory, and 17 distinct levels.
5. Build under ASan/UBSan and process 100,000 generated lines.
6. Add a day-9 test for empty lines, one token, and 15/16-character tokens.

## Stretch

Sort by count descending with `qsort` and a comparator that compares rather than
subtracts, and add `--json` plus `-` for stdin.

## Traps

> [!WARNING]
> `sscanf(line, "%s", level)` has no width and writes past the field. The width
> must be one less than the array size: `%15s` for `char level[16]`.

> [!WARNING]
> `getline` returns `ssize_t`, and `-1` is the only failure value. Storing it in
> an `int` truncates on 64-bit and can turn a long line into a negative count.
