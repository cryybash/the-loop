---
day: 3
title: "Sequences: str, list, tuple, slicing"
minutes: 75
type: build
objective: Manipulate text with indices and slices instead of loops.
cold_open: 1
done_when:
  - '"A man, a plan, a canal: Panama" is recognised as a palindrome'
  - s[::-1] appears at least once in triage.py
  - there is no range(len(...)) anywhere in the file
  - the Caesar shift round-trips for every letter and leaves punctuation alone
sources:
  - title: Python docs — An informal introduction to Python
    url: https://docs.python.org/3/tutorial/introduction.html
    kind: primary
  - title: Python docs — Sequence types
    url: https://docs.python.org/3/library/stdtypes.html#sequence-types-list-tuple-range
    kind: primary
  - title: Python Morsels — slicing exercises
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

Text is the raw material of every log parser, scanner, and report you will write.
The loop-heavy version of text handling is slow to write and easy to get wrong at
the edges: the last word, the empty string, the trailing newline, the punctuation
that is not part of the word. Slicing and the string methods are the vocabulary
that makes those edges explicit instead of accidental.

## The idea

A slice is `s[start:stop:step]`, and every part is optional. `stop` is exclusive.
Negative indices count from the end. A negative step walks backwards, which is why
`s[::-1]` reverses.

```python
s = "auth.log"
print(s[0], s[-1])        # a g
print(s[:4], s[5:])       # auth log
print(s[::2])             # at.o
print(s[::-1])            # gol.htua
print(s[100:200])         # '' — slices never raise IndexError
```

Strings are immutable: `s[0] = "A"` raises. Methods return new strings. Lists are
mutable and have the in-place methods — `append`, `sort`, `extend` — that strings
do not. Tuples are immutable sequences, which makes them hashable when their
contents are, and that is why they can be dictionary keys.

`split()` without an argument collapses runs of whitespace and drops empty
fields. `split(" ")` does neither. Choose deliberately.

## Build

Create `triage.py` with four functions. Input is a block of text; none of these
functions read files yet.

1. `word_freq(text)` returns a `dict[str, int]` of lower-cased words with
   punctuation stripped from the edges. Use `str.maketrans` or a small
   comprehension; do not write a character loop.
2. `top_words(text, n=5)` returns the `n` most common pairs, sorted by count
   descending and then alphabetically. Use `sorted(..., key=...)`.
3. `longest_word(text)` returns the longest word. Ties go to the first one seen.
4. `is_palindrome(text)` ignores case, spaces, and punctuation. It must return
   `True` for `"A man, a plan, a canal: Panama"` and for `"No 'x' in Nixon"`.
   Implement it by normalising and comparing with `s[::-1]`; then add a second
   version using two indices and compare readability.
5. `caesar(text, shift)` shifts letters by `shift`, wraps around the alphabet,
   preserves case, and leaves everything else untouched. `caesar(caesar(t, 3), -3)`
   must return `t`.

Add a `main()` that reads a file path from `argv`, prints the top five words, the
longest word, and whether the whole content is a palindrome. Missing file: one
clean line and exit 1.

## Stretch

Make `word_freq` ignore a stop-word set without a second pass over the text.
Then make `caesar` handle a shift larger than 26 and a negative shift with the
same code path.

## Traps

> [!WARNING]
> `s.split(" ")` on `"a  b"` gives `["a", "", "b"]`. `s.split()` gives
> `["a", "b"]`. Most log parsing wants the second one until quoted fields appear,
> at which point you need `csv` or `shlex`, not `split`.

> [!WARNING]
> A slice copies. Slicing a 500 MB string to look at 40 bytes still allocates.
> For large inputs, use indices or a stream; you will do that in week 3.

> [!WARNING]
> `s[::-1]` reverses code points, not user-perceived characters. It will mangle
> emoji and combining accents. For this course, ASCII is the contract; say so in
> the docstring instead of pretending otherwise.
