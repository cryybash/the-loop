---
day: 7
title: Files and streams
minutes: 75
type: build
objective: Build a line-numbering filter that reports missing files and read errors instead of silently succeeding.
done_when:
  - "`./lines sample.txt` matches `cat -n sample.txt` byte for byte, including blank lines"
  - "`./lines missing.txt` exits 1 and prints `missing.txt: No such file or directory` on stderr"
  - "`./lines` with no argument, or with two arguments, exits 2 and opens nothing"
sources:
  - title: man7 — fopen(3)
    url: https://man7.org/linux/man-pages/man3/fopen.3.html
    kind: primary
  - title: man7 — getline(3)
    url: https://man7.org/linux/man-pages/man3/getline.3.html
    kind: primary
  - title: pwn.college — Program Security
    url: https://pwn.college/program-security/
    kind: practice
---

## Why this matters

A tool that reads a file must answer three questions: did it open, did the read
succeed, and did the close report an error? Skipping any turns a permissions
problem or a full disk into empty output that looks valid. The same `FILE *`
pattern covers stdin, files, and pipes.

## The idea

`fopen` returns a `FILE *` or `NULL` with `errno` set. `fgets` reads at most
`size - 1` bytes or to a newline; `NULL` means end of file or error, which you
separate with `feof` and `ferror`. `fclose` flushes buffers and can fail, so check
it on write streams.

```c
#include <stdio.h>

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "usage: %s FILE\n", argv[0]);
        return 2;
    }
    FILE *f = fopen(argv[1], "r");
    if (!f) {
        perror(argv[1]);
        return 1;
    }
    char buf[1024];
    unsigned long n = 0;
    while (fgets(buf, sizeof buf, f)) {
        printf("%6lu\t%s", ++n, buf);
    }
    if (ferror(f)) {
        perror("read");
        fclose(f);
        return 1;
    }
    return fclose(f) == 0 ? 0 : 1;
}
```

A line longer than 1023 bytes arrives in pieces, so this version counts chunks,
not logical lines. That is a real limitation, not a detail to hide.

## Build

1. Write `lines.c` and compile with `cc -Wall -Wextra -Werror lines.c -o lines`.
2. Create `sample.txt` with blank lines and a 2000-character line; compare
   `./lines sample.txt` with `cat -n sample.txt`.
3. Run the missing-file and wrong-argument cases; check `echo $?` each time.
4. Replace the fixed buffer with `getline`, loop while it returns `!= -1`, then free.
5. Rerun the long-line comparison and read the `getline` manual page for the
   return value and ownership rule.

## Stretch

Read `stdin` when the argument is `-`, and add `--` for a file named `-x`. Then
copy a file with `fread`/`fwrite` and check `fclose` after `ulimit -f`.

## Traps

> [!WARNING]
> `while (!feof(f)) { fgets(...); puts(buf); }` prints the last line twice:
> `feof` becomes true only after a read has failed. Test the read's value.

> [!WARNING]
> A successful `fopen` on a directory does not mean it is readable as text. The
> first `fgets` fails and sets `ferror`; without that check you exit 0.
