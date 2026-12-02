---
day: 9
title: A sensor-to-output device
minutes: 75
type: build
objective: Join sensing, filtering, and a hysteresis decision into one fixed-rate loop with a machine-readable log.
done_when:
  - a `t_ms,raw,level,state` line every 100 ms, with `t_ms` non-decreasing across 100 consecutive lines
  - sweeping up through 700 turns the LED on once; coming down turns it off only below 650, and sitting at 690 does not chatter
  - the host test returns false, true, true, false for decide(690,off), decide(690,on), decide(701,off), decide(649,on)
sources:
  - title: PlatformIO docs — Unit testing
    url: https://docs.platformio.org/en/latest/advanced/unit-testing/index.html
    kind: primary
  - title: Arduino docs — Analog input
    url: https://docs.arduino.cc/learn/microcontrollers/analog-input/
    kind: primary
  - title: Arduino built-in example — BlinkWithoutDelay
    url: https://docs.arduino.cc/built-in-examples/digital/BlinkWithoutDelay/
    kind: practice
---

## Why this matters

Every piece works alone by day 8. Together they fail in the seams: the filter
adds delay, the decision chatters at the threshold, the log changes the timing
it is measuring. This is the session where the device becomes a system, and the
log becomes the only honest witness of what it did.

## The idea

A control loop has a fixed period, a measurement, a decision, and an action.
Fix the period with `due()` rather than `delay()`, so the work time does not
accumulate. Filter before deciding. Then put a dead band around the threshold:
turn on above 700, off below 650, and keep the previous state in between. The
50-count band is what stops a signal hovering at 700 from switching the output
every sample.

Keep the decision pure, so the interesting part is testable without a board:

```c
#include <stdbool.h>
#include <stdint.h>

bool decide(int32_t level, bool was_on) {
  if (was_on) return level >= 650;   /* stay on until clearly dark */
  return level > 700;                /* turn on only when clearly bright */
}
```

The log line is part of the contract: `t_ms,raw,level,state`. No floats, no
units you have not calibrated, no prose. If you cannot plot it, you cannot
debug it.

## Build

1. Potentiometer on A0 as the light sensor, LED on D9. Same wiring as day 7.
2. Add `decide()` to `lib/decide/decide.c` and host-test the four boundary
   cases above, plus 650 exactly in both states.
3. Sketch: every 100 ms take a sample, run the EMA from day 7, call `decide`,
   drive the LED, and print one CSV line. Use `due()`, never `delay()`.
4. Print `state=0` or `state=1` as an integer; the plotter and `awk` both thank
   you.
5. Sweep the pot slowly up and down across the threshold on a board or in
   Wokwi. The state must change once per crossing, not once per line.
6. Sit at 690 for ten seconds. The state must not move.

## Stretch

Make it three states: off below 400, dim from 400 to 700, bright above 700,
with a separate dead band at each edge. Write the transition table first, then
the test, then the code. If two edges can fire in one sample, decide which wins
and say why in a comment.

## Traps

> [!WARNING]
> Two plain `if` statements with the same threshold chatter: one noisy sample
> flips the output, the next flips it back, and the log shows on/off every line.
> The dead band is not polish; it is the difference between a controller and an
> oscillator.

> [!WARNING]
> `delay(100)` makes the period 100 ms plus the work, so the log timestamps
> drift and the filter sees an uneven signal. Use `due()` and `last += period`;
> then the timestamp is the schedule, not a hope.
