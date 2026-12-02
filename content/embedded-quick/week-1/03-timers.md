---
day: 3
title: Timers without busy-waiting
minutes: 75
type: build
objective: Schedule three independent periodic tasks from one loop using unsigned elapsed-time arithmetic.
done_when:
  - LEDs on D8 and D9 blink at 200 ms and 1300 ms while `beat` prints every 2000 ms, and none of the three stalls another
  - the host test prints `ok`, including `due(0x20, 0xFFFFFFF0, 0x30)` true and the same call with `0x100` false
  - a task period of 0 is always due, does not divide by zero, and does not stop the other tasks
sources:
  - title: Arduino reference — millis()
    url: https://docs.arduino.cc/language-reference/en/functions/time/millis/
    kind: primary
  - title: Arduino built-in example — BlinkWithoutDelay
    url: https://docs.arduino.cc/built-in-examples/digital/BlinkWithoutDelay/
    kind: practice
  - title: FreeRTOS docs — vTaskDelayUntil
    url: https://www.freertos.org/Documentation/02-Kernel/04-API-references/02-Task-control/02-vTaskDelayUntil
    kind: primary
---

## Why this matters

Every device has at least two clocks: the one the user feels (an LED at 2 Hz)
and the one the hardware runs (a sample every 10 ms). `delay()` makes them the
same clock, so a slow read freezes the blink and a blink delays the sample.
Splitting them is the first real firmware skill.

## The idea

`millis()` is a free-running counter incremented by the Timer0 overflow
interrupt. It wraps at 2³² ms, about 49.7 days. The correct test is subtraction,
not equality:

```c
#include <stdbool.h>
#include <stdint.h>

bool due(uint32_t now, uint32_t last, uint32_t period) {
  return (uint32_t)(now - last) >= period;   /* correct across the wrap */
}
```

Unsigned subtraction is modulo 2³², so `0x20 - 0xFFFFFFF0` is `0x30`, not a huge
negative number. `now == last + period` misses whenever the loop arrives late;
`>=` catches up. Advance the deadline with `last += period`, not `last = now`:
the first keeps the schedule anchored, the second adds your work time to every
period and slowly drifts.

```c
if (due(now, last_blink, 200)) { last_blink += 200; digitalWrite(8, !digitalRead(8)); }
if (due(now, last_beat, 2000)) { last_beat += 2000; Serial.println("beat"); }
```

## Build

1. Create `lib/schedule/schedule.h` and `schedule.c` with `due()` exactly as
   above. The header needs an `extern "C"` guard so `main.cpp` can include it.
2. Write `tests/test_schedule.c` with five asserts: not due, due, across the
   wrap, the false wrap case, and `due(0, 0, 0)` true. Compile it on the host:
   `cc -std=c11 -Wall -Wextra -Werror -Ilib/schedule tests/test_schedule.c
   lib/schedule/schedule.c -o /tmp/sched && /tmp/sched`.
3. Write the sketch: D8 toggles every 200 ms, D9 every 1300 ms, `beat` every
   2000 ms. Three separate `if` blocks, three `static uint32_t` deadlines.
4. Delete every `delay()` call from the sketch. `grep -n delay src/main.cpp`
   should return nothing.
5. Run it for 20 seconds on a board or in Wokwi. Count beats and confirm both
   LEDs kept their own rhythm while the serial output was happening.
6. Change one period to 0, rebuild, and confirm the loop still runs the other
   tasks. Remove it again.

## Stretch

Add a 1 kHz task driven by `micros()` and make it toggle a pin. `micros()` wraps
every 71.6 minutes, so the same unsigned subtraction applies with a different
width. Measure the actual period with a logic analyser or by counting 10 000
toggles against `millis()`.

## Traps

> [!WARNING]
> `if (now - last == period)` fails under load and `int32_t elapsed` is wrong
> across the wrap. Keep every timestamp and difference `uint32_t`, and compare
> with `>=`; a single `int` in the chain breaks the arithmetic across the wrap.

> [!WARNING]
> `last = now` after the work adds the work time to every period. A task meant
> for 100 ms with 15 ms of printing runs at 115 ms. Use `last += period` so the
> deadline stays fixed, and keep the work shorter than the period.
