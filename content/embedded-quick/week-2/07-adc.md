---
day: 7
title: Analog input and filtering
minutes: 75
type: build
objective: Convert ADC counts to millivolts and reject an outlier with a filter you can test on the host.
done_when:
  - the CSV has `raw,ema,median` columns, and a slow full pot sweep moves the filtered value from below 50 to above 1000 with no single step above 300
  - the host test returns 0, 2502, and 5000 millivolts for raw counts 0, 512, and 1023
  - on the sequence 100,100,100,900,100,100 the median at the spike is 100 and the EMA falls back below 260 within two samples
sources:
  - title: Arduino docs — Analog input
    url: https://docs.arduino.cc/learn/microcontrollers/analog-input/
    kind: primary
  - title: Arduino reference — analogRead
    url: https://docs.arduino.cc/language-reference/en/functions/analog-io/analogRead/
    kind: primary
  - title: Arduino built-in example — AnalogReadSerial
    url: https://docs.arduino.cc/built-in-examples/basics/AnalogReadSerial/
    kind: practice
---

## Why this matters

The physical world does not deliver integers. A light sensor, a thermistor, a
potentiometer: all arrive as a voltage the ADC turns into a count, and that count
is noisy. Acting on one sample means reacting to somebody breathing on it.
Filtering gives a stable opinion without lying about how fast it can change.

## The idea

The Uno's ADC compares the input against a reference and returns a 10-bit
result: `count = Vin / Vref * 1023`. `Vref` defaults to VCC, which is the USB
rail, not a precision 5.000 V. One count is about 4.9 mV at 5 V, so the last
digit is always uncertain.

Filters buy stability with delay. A moving average lags; a median rejects a
single wild sample completely; an exponential moving average (EMA) is one
integer operation and never fully forgets a spike. Pick by what the signal does,
not by what looks clever.

```c
int32_t to_mv(uint16_t raw) {          /* cast before the multiply */
  return (int32_t)raw * 5000 / 1023;
}

typedef struct { int32_t ema; } ema_t;

int32_t ema_update(ema_t *f, int32_t sample) {
  f->ema += (sample - f->ema) / 4;     /* alpha = 1/4 */
  return f->ema;
}
```

A median of five needs five samples and a small sort; it is the right choice
when the noise is spiky rather than Gaussian. The EMA is the right choice when
you need one number per sample and can tolerate a tail.

## Build

1. Potentiometer: outer legs to 5 V and GND, wiper to A0. It is a voltage
   divider, not a resistor you measure.
2. Put `to_mv`, `ema_update`, and `median5` in `lib/filter/filter.c`, all with
   `int32_t` arithmetic and no `float`.
3. Host-test them with `cc`: the three millivolt values, the spike sequence, and
   a median of `{100,100,100,900,100}` equal to 100.
4. In the sketch, sample A0 every 20 ms with the `due()` helper from day 3.
   Keep a five-sample window for the median and one EMA state.
5. Print `raw,ema,median` as integers, one line per sample, at 9600 baud.
6. Sweep the pot slowly from end to end on a board or in Wokwi. Watch the
   filtered number move smoothly and the raw number jitter.

## Stretch

Calibrate the reference: measure the 5 V rail with a multimeter, put the real
value into `to_mv`, and compare a reading against the meter. Then oversample 16
readings and average; if the noise is random you gain about two bits of
resolution, and if it is not, you gain nothing.

## Traps

> [!WARNING]
> `raw * 5000` in a 16-bit `int` overflows for every count above 6. The C
> integer promotions do not save you on AVR. Cast to `int32_t` before the
> multiply, or write `5000UL`.

> [!WARNING]
> Treating VCC as exactly 5.000 V makes every reading wrong by the rail's real
> error, often 5%. Either calibrate `Vref` or use the internal reference and
> accept its tolerance; do not print three decimals you cannot support.
