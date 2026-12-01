---
day: 1
title: Bits, bytes, and representation
minutes: 75
type: build
objective: Convert between bits, hex, and integers, and explain what a byte pattern means.
cold_open: 1
done_when:
  - "`repr_lab.py` converts four integers to 8-bit binary and hex and back"
  - a negative integer is shown in two's complement and decoded correctly
  - a UTF-8 string and its bytes are printed side by side
sources:
  - title: CS50x — representation
    url: https://cs50.harvard.edu/x/
    kind: primary
  - title: Python docs — binary sequence types
    url: https://docs.python.org/3/library/stdtypes.html#binary-sequence-types-bytes-bytearray-memoryview
    kind: primary
  - title: Julia Evans — how integers work
    url: https://jvns.ca/
    kind: practice
---

## Why this matters

Every value a program handles is a pattern of bits with an agreed interpretation.
A port is two bytes, a colour is three, a UTF-8 character is one to four. When the
interpretation and the pattern disagree, you get mojibake, a negative number where
you expected a large one, or a checksum that never matches. Learning to see the
bytes removes a whole class of confusion.

## The idea

A byte is eight bits. Hexadecimal is a compact way to write four bits per digit, so
one byte is two hex digits. Unsigned integers count upward; signed integers usually
use two's complement, where the top bit has a negative weight. Text is an encoding
of code points into bytes; UTF-8 is the common one, and not every byte is a valid
start byte.

```python
value = 0b1011_0010
print(value, hex(value), f"{value:08b}")
print((-1).to_bytes(1, "big", signed=True).hex())   # ff
print("é".encode("utf-8"))                          # b'\xc3\xa9'
```

`int(..., 2)` and `int(..., 16)` parse a string in a base. `to_bytes` and
`from_bytes` convert with an explicit length, byte order, and signedness. Be
explicit about all three; the defaults are a source of bugs.

## Build

Write `repr_lab.py`.

1. Convert the integers 0, 42, 127, and 255 to 8-bit binary and two-digit hex.
2. Encode -1 and -42 as 8-bit two's-complement bytes and decode them back.
3. Print a short string and its UTF-8 bytes, then decode the bytes back.
4. Show what happens when you decode `b"\xff"` as UTF-8; catch the error and report
   the byte offset.
5. Add assertions for every round trip. Print `OK` at the end.

Keep it under 45 lines. Do not use a library for the base conversion.

## Stretch

Write a function that prints the bit fields of an IPv4 header byte: version (4
bits) and header length (4 bits). Then explain why reading the low nibble is a
shift-and-mask operation.

## Traps

> [!WARNING]
> `bytes([255]).decode()` fails because 0xFF is not valid UTF-8. Bytes are not
> text; decode with the encoding that produced them.

> [!WARNING]
> Python integers have arbitrary precision. A fixed-width conversion for a value
> that does not fit raises `OverflowError`; decide the width before converting.

> [!WARNING]
> Hex looks like decimal when the digits happen to match. `10` and `0x10` are
> different values; label the base in output and tests.
