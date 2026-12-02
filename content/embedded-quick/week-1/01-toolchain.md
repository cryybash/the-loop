---
day: 1
title: From source to a blinking pin
minutes: 75
type: build
objective: Compile, flash, and observe firmware whose only job is to toggle one pin.
done_when:
  - "`pio run` exits 0 and reports flash and RAM sizes; the LED on D13 toggles every 500 ms on a board or in the simulator"
  - the monitor at 9600 baud prints `boot` once per reset, then `tick 1`, `tick 2`, ... at about two ticks per second
  - deleting a semicolon makes `pio run` exit non-zero with a file and line in the message, and no firmware is uploaded
sources:
  - title: PlatformIO docs — IDE for VS Code
    url: https://docs.platformio.org/en/latest/integration/ide/vscode.html
    kind: primary
  - title: Arduino docs — Blink example
    url: https://docs.arduino.cc/built-in-examples/basics/Blink/
    kind: practice
  - title: Wokwi docs — free hardware simulator
    url: https://docs.wokwi.com/
    kind: practice
---

## Why this matters

A microcontroller has no shell, no filesystem, and no way to tell you it is
alive except through the pins you wired. Before you can debug a sensor, you need
one honest signal: the chain from editor to compiler to flash to pin closes.
When a board looks dead, the bug is usually a break in that chain.

## The idea

Four stages, four places to fail. The compiler turns each source file into an
object file; the linker places code and data at addresses the chip expects; the
resulting `.hex` is written to flash by a bootloader or programmer; the reset
vector jumps to `main`, which the core wraps as `setup()` once and `loop()`
forever.

`setup` and `loop` are a convention, not hardware: `loop()` returning does not
exit, the core calls it again. `delay(500)` spins the CPU, which is fine now and
wrong from day 2.

```cpp
#include <Arduino.h>
void setup() {
  pinMode(LED_BUILTIN, OUTPUT);        // D13 on Uno
  Serial.begin(9600);
  Serial.println("boot");
}

void loop() {
  static uint32_t ticks = 0;
  digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN));
  Serial.print("tick "); Serial.println(++ticks);
  delay(500);
}
```

## Build

1. Install PlatformIO Core with `pipx install platformio`, or the VS Code
   extension. Check `pio --version` before going further.
2. In an empty folder create `platformio.ini` with `[env:uno]`,
   `platform = atmelavr`, `board = uno`, `framework = arduino`, and
   `monitor_speed = 9600`.
3. Write `src/main.cpp` from the block above. Run `pio run`. Read the flash and
   RAM numbers it prints; they are the budget you will spend all course.
4. With a board: `pio device list` to find the port, `pio run -t upload`, then
   `pio device monitor -b 9600`. Close the monitor before the next upload.
5. No board: make a free Arduino Uno project in the Wokwi browser simulator,
   paste the same sketch, and open its serial monitor. Same code, different
   upload path; the simulator is the substitute for the rest of the course.
6. Break it on purpose: remove one semicolon, read the error `pio run` prints,
   put it back. Say which line was named and why the old firmware kept running.

## Stretch

Print `__DATE__ " " __TIME__` in the boot banner, change an unrelated line, and
upload again. The banner now proves which binary is running — the cheapest
answer to "did my flash take?".

## Traps

> [!WARNING]
> Opening the serial monitor asserts DTR and resets a real Uno, so `boot` prints
> again on every connect. That is the auto-reset circuit, not a crash loop.

> [!WARNING]
> `avrdude: stk500_recv(): programmer is not responding` usually means the wrong
> port, a missing bootloader, or a monitor holding the port. Check
> `pio device list` and close the monitor instead of rewriting the sketch.
