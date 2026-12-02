---
day: 10
title: "Capstone: an instrumented device"
minutes: 120
type: project
objective: Ship a sensor-to-output device with a README and host tests that fail when its contract breaks.
done_when:
  - "`pio test -e native` runs at least eight cases across conversion, filtering, hysteresis, and console; changing the off threshold from 300 to 350 makes the test at 320 fail"
  - "`pio run -e uno` builds; the device prints `boot v1`, then a `t_ms,mg,state` line every 100 ms on a board or simulator"
  - a stranger following the README can wire it, run `sim 450` to see `state=1`, `sim 250` to see `state=0`, and unplug SDA to get `err sensor` with the LED off
sources:
  - title: PlatformIO docs — Unit testing
    url: https://docs.platformio.org/en/latest/advanced/unit-testing/index.html
    kind: primary
  - title: PlatformIO docs — Arduino Uno board
    url: https://docs.platformio.org/en/latest/boards/atmelavr/uno.html
    kind: primary
  - title: Wokwi docs — simulator
    url: https://docs.wokwi.com/
    kind: practice
---

## Why this matters

A device is not a sketch that works on your desk. It is a contract: these wires,
this rate, this behaviour when a part is missing. The instrumentation — banner,
record, error line — lets a stranger tell a code fault from a wiring fault.

## The idea

Split by what can be tested where. Pure logic (conversion, filter, hysteresis,
command parsing) compiles on your laptop under a test runner. Hardware access
(I2C, `analogWrite`, `Serial`) stays in a thin layer you exercise by hand. A red
host test means code; nonsense on the device with green tests means wiring.

An instrumented device has three outputs: a boot banner with a version, a
periodic record, and an error line. The record is `t_ms,mg,state`; the error is
`err sensor`. Failure is part of the contract: when the sensor is absent, the
output goes to its safe state and stays there.

```ini
[env:uno]
platform = atmelavr
board = uno
framework = arduino
monitor_speed = 9600
[env:native]
platform = native
test_framework = unity
build_flags = -std=c11 -Wall -Wextra -Werror
```

## Build

1. Assemble the four `lib/` modules from days 5–9; no `Arduino.h` in any of them.
2. Add the two environments above and move the sketch to `src/main.cpp`; the
   Arduino environment compiles the same `lib/` sources as C.
3. Firmware: print `boot v1` once, then read MPU6050 register 0x3B, take `|ax|`
   in milli-g, filter it, run `decide(level, was_on)` at 400 mg on and 300 mg
   off, drive D9, and print the record every 100 ms.
4. If a read fails or `WHO_AM_I` is not 0x68, print `err sensor` once per
   second, set D9 to 0, and keep the loop alive.
5. Console: `help`, `stat`, `sim <mg>` to inject a level into the same decision
   path, and `led off` for a manual safe state. Exercise it on a board or in
   Wokwi.
6. Write at least eight Unity tests in `test/test_logic/test_main.c` covering
   conversion, a filter spike, both hysteresis edges, a sample inside the dead
   band (320 with the output on stays on), and an unknown command.
7. Write `README.md`: wiring table, serial protocol, five acceptance steps, and
   known limits. It must be enough for someone who has never seen the project.
8. Break the off threshold to 350, confirm only the hysteresis tests fail, then
   restore it and run the build and test from a clean copy without edits.

## Stretch

Keep the last 50 records in a ring buffer and add a `dump` command; test it with
60 records and check the oldest ten are gone and the order is intact.

## Traps

> [!WARNING]
> A test that includes `Arduino.h` cannot run natively; it needs a mock for every
> pin. If the logic touches a pin, it is not testable. Push the pin out to the
> caller and test the value.

> [!WARNING]
> A safe state that only stops updating the output is not safe: the PWM stays at
> its last duty. On a sensor error, write the safe value explicitly, and say so
> in the README.
