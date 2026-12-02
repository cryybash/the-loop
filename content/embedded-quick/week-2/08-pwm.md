---
day: 8
title: PWM and graded output
minutes: 75
type: build
objective: Drive an LED through a gamma-corrected duty cycle and clamp every duty value the device accepts.
done_when:
  - at pot 0 the LED is off, at 1023 it is fully on, and at least eight distinct brightness steps are visible between them
  - the host test shows gamma8(0)=0, gamma8(255)=255, a non-decreasing curve over all 256 inputs, clamp(256)=255, and clamp(-1)=0
  - moving the LED wire to D4 makes it snap on and off at the halfway point instead of dimming, and you can name the six PWM pins
sources:
  - title: Arduino docs — Analog output
    url: https://docs.arduino.cc/learn/microcontrollers/analog-output/
    kind: primary
  - title: Arduino reference — analogWrite
    url: https://docs.arduino.cc/language-reference/en/functions/analog-io/analogWrite/
    kind: primary
  - title: Arduino tutorial — Secrets of Arduino PWM
    url: https://docs.arduino.cc/tutorials/generic/secrets-of-arduino-pwm/
    kind: practice
---

## Why this matters

Dimming an LED, controlling a heater, setting a motor speed: all of them are
"average this square wave". The naive version works, looks bad, and then breaks
at the ends of the range. The difference between a device that feels analogue
and one that feels like a three-position switch is usually a gamma table and two
clamp calls.

## The idea

PWM switches a pin on and off at a fixed frequency. The fraction of time it is
on is the duty cycle, and the load averages the result. `analogWrite(pin,
value)` takes 0–255 on the Uno's PWM pins 3, 5, 6, 9, 10, and 11; the timer
gives about 490 Hz, or 980 Hz on 5 and 6.

Linear duty is not linear brightness. Your eye responds roughly logarithmically,
so a linear ramp jumps out of black and then plateaus. A gamma curve of about
2.2 spreads the perceived steps out:

```c
uint8_t clamp_duty(int v) {
  if (v < 0) return 0;
  if (v > 255) return 255;
  return (uint8_t)v;
}

uint8_t gamma8(uint8_t x) {          /* gamma 2.0, cheap and monotonic */
  return (uint8_t)(((uint16_t)x * x) / 255);
}
```

On a pin with no timer, `analogWrite` falls back to `digitalWrite` with a
threshold at 128: the LED does not dim, it snaps. That is AVR core behaviour,
not a broken LED. Motors are inductive and need a driver transistor with a
flyback path; a pin cannot absorb the kick.

## Build

1. LED: D9 → 220 Ω → LED → GND. D9 is one of the six PWM pins.
2. Put `clamp_duty` and `gamma8` in `lib/pwm/pwm.c`, both pure and testable.
3. Host-test: endpoints, monotonicity over 0–255, and the two clamp cases.
4. Sketch: read A0, map 0–1023 to 0–255 with `map()`, clamp, apply `gamma8`,
   then `analogWrite(9, duty)`. Print `raw=<n> duty=<n>` every 100 ms.
5. Sweep the pot on a board or in Wokwi and count how many steps you can
   actually distinguish. If it is fewer than eight, the curve is wrong.
6. Move the LED signal wire from D9 to D4 and repeat. Explain the snap before
   you put it back.

## Stretch

Drive a small DC motor through an NPN transistor or logic-level MOSFET, with a
diode across the motor, and run duty 0, 64, 128, 192, 255. Then add a soft-start
ramp: increase duty by one every 20 ms so the current does not step.

## Traps

> [!WARNING]
> `analogWrite(9, 256)` compiles without complaint and turns the LED off: the
> value is truncated to 8 bits and 256 becomes 0. Clamp before you call, and test
> the boundary with 256 rather than 255.

> [!WARNING]
> A motor or relay coil connected straight to a pin exceeds the 40 mA absolute
> maximum and the inductive kick can destroy the output stage. Use a driver with
> a flyback diode; the pin drives the driver, never the load.
