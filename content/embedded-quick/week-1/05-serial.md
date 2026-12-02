---
day: 5
title: UART and a debug console
minutes: 75
type: build
objective: Parse newline-terminated commands from a fixed buffer and answer each with one status line.
done_when:
  - "`help` lists the four commands, `led on` lights D9 and prints `ok`, and `stat` prints a line containing `uptime=`"
  - "`blink` prints `err unknown blink` and an empty line prints nothing at all"
  - a 40-character line prints `err line too long` exactly once, and `stat` still works immediately after it
sources:
  - title: Arduino reference — Serial
    url: https://docs.arduino.cc/language-reference/en/functions/communication/serial/
    kind: primary
  - title: Arduino docs — UART communication
    url: https://docs.arduino.cc/learn/communication/uart/
    kind: primary
  - title: Arduino built-in example — SerialCallResponse
    url: https://docs.arduino.cc/built-in-examples/communication/SerialCallResponse/
    kind: practice
---

## Why this matters

A serial console is the cheapest debugger you will ever own, and the first place
a device meets a human: an operator types, the device answers, both sides agree
on framing. Get it wrong and every bug looks like "the board is broken".

## The idea

UART is asynchronous: two wires, no clock, and both ends pre-agreed on baud and
framing. `Serial.begin(9600)` means 9600 bits per second, 8 data bits, no parity,
1 stop bit — 8N1. The Uno's USB port reaches the ATmega328P through a second chip
on pins 0 and 1, which is why those pins are busy whenever USB is plugged in.

Bytes arrive one at a time, not on your schedule. `Serial.available()` says how
many are waiting; `Serial.read()` takes one. The receive buffer is 64 bytes, so a
longer burst is lost if you are not draining it. Dispatch only on `\n`:

```c
static char line[32];
static size_t len = 0;

while (Serial.available() > 0) {
  char c = Serial.read();
  if (c == '\n') {
    line[len] = '\0';
    dispatch(line);          /* parse and print the reply */
    len = 0;
  } else if (c != '\r' && len < sizeof line - 1) {
    line[len++] = c;
  }
}
```

Keep the parser separate from `Serial` so it compiles on your laptop:
`int console_handle(const char *line, uint32_t uptime_ms, char *out, size_t cap)`
returns 1 when it wrote a reply, 0 when the line was empty.

## Build

1. Create `lib/console/console.c` with the four commands: `help`, `led on`,
   `led off`, `stat`. Replies are single lines, no trailing spaces.
2. `stat` prints `stat uptime=<ms>` from the argument, so the parser stays pure.
   Unknown input prints `err unknown <line>`, preserving the user's text.
3. In the sketch, accumulate into the 32-byte buffer. On overflow, set a flag,
   discard until `\n`, print `err line too long` once, and reset the buffer.
4. Apply `led on` and `led off` to D9 with `digitalWrite`; the parser only
   returns text.
5. Host-test five cases with `cc`: `help`, `led on`, `stat` with 1234,
   `LED ON` (unknown, case-sensitive), and the empty string (no output).
6. Run it on a board or in Wokwi. Send the commands, then paste a 40-character
   line with no newline, then send `stat`.

## Stretch

Add a `led pwm <0-255>` command that sets D9 with `analogWrite` and rejects
values outside the range, including trailing garbage like `12x`.

## Traps

> [!WARNING]
> `Serial.readString()` waits up to the 1-second timeout for more characters and
> allocates a `String`, so one incomplete line freezes the loop and fragments the
> 2 KB heap. Read with `available()` and `read()` into a fixed buffer.

> [!WARNING]
> A terminal sends CRLF. If you strip only `\n`, the `\r` stays in the buffer and
> `strcmp(line, "stat")` fails with a string that prints identically. Strip both,
> and print the rejected bytes with delimiters while debugging.
