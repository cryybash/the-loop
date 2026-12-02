---
day: 4
title: Arrays, strings, and bounds
minutes: 75
type: build
objective: Count lines, words, and characters in one pass and copy text without ever writing past a buffer.
done_when:
  - "`./mywc < sample.txt` prints the same three counts as `wc < sample.txt` for a file with blank lines and tabs"
  - "a line of 300 `x` characters is counted correctly under `-fsanitize=address` with no report"
  - "`clip(dst, 0, src)` returns -1, and `clip` with capacity 4 turns `abcdef` into `abc`"
sources:
  - title: cppreference — array declaration
    url: https://en.cppreference.com/w/c/language/array
    kind: primary
  - title: SEI CERT C — ARR30-C, out-of-bounds array subscripts
    url: https://wiki.sei.cmu.edu/confluence/display/c/ARR30-C.+Do+not+form+or+use+out-of-bounds+pointers+or+array+subscripts
    kind: primary
  - title: pwn.college — Program Security
    url: https://pwn.college/program-security/
    kind: practice
---

## Why this matters

Text is the input of almost every tool: logs, CSVs, config files, headers. In C a
string is a convention — bytes in an array followed by a zero byte — and every
text function is one bad index from reading someone else's memory.

## The idea

An array is a contiguous block; its name decays to a pointer in most expressions,
so the callee cannot know its length. `sizeof` works only in the scope where the
array type is still visible. Here is a single-pass `wc`:

```c
#include <ctype.h>
#include <stdio.h>

int main(void) {
    unsigned long lines = 0, words = 0, chars = 0;
    int c, in_word = 0;
    while ((c = getchar()) != EOF) {
        chars++;
        if (c == '\n') lines++;
        if (isspace((unsigned char)c)) {
            in_word = 0;
        } else if (!in_word) {
            in_word = 1;
            words++;
        }
    }
    printf("%lu %lu %lu\n", lines, words, chars);
    return 0;
}
```

A string ends at the first `'\0'`, so a copy reserves a byte for it and loops
while `i + 1 < cap`. `isspace` takes an `unsigned char` or `EOF`; a negative
`char` is undefined behaviour.

## Build

1. Write `mywc.c` and compile with `cc -Wall -Wextra -Werror mywc.c -o mywc`.
2. Make `sample.txt` with four lines, a blank line, and a tab; compare
   `./mywc < sample.txt` with `wc < sample.txt`.
3. Generate a 300-character line with
   `head -c 300 /dev/zero | tr '\0' x > long.txt; echo >> long.txt`, rebuild with
   `-fsanitize=address,undefined`, and rerun.
4. Add `int clip(char *dst, size_t cap, const char *src)`. It returns -1 when
   `cap` is 0; otherwise it copies at most `cap - 1` bytes and always terminates.
5. Test capacity 0, 1, 4, and 100 against `abcdef`; the result length must stay
   below `cap`.

## Stretch

Split a CSV line in place by replacing commas with `'\0'` and storing a pointer
per field. Track quotes with a boolean and prove no field can exceed the line.

## Traps

> [!WARNING]
> `char buf[10]; fgets(buf, sizeof buf, f)` is correct, but inside a function
> `sizeof buf` is a pointer. Pass the capacity or write past the caller.

> [!WARNING]
> `strcpy` copies until the source terminator with no knowledge of the
> destination. `strncpy` is not a fix: it can leave the result unterminated.
