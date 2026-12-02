---
day: 2
title: GPIO and the datasheet
minutes: 75
type: build
objective: Wire a switch and an LED inside the pin's electrical limits and read both through the pin registers.
done_when:
  - one press and release prints exactly one `press N` line; holding the button for two seconds still prints exactly one
  - the LED is on for odd counts and off for even counts, and `pind` shows bit 2 low only while the button is held
  - with the button lead removed, bit 2 of `pind` reads 1 and no press line appears for ten seconds
sources:
  - title: Arduino docs — Digital pins
    url: https://docs.arduino.cc/learn/microcontrollers/digital-pins/
    kind: primary
  - title: Arduino reference — digitalRead
    url: https://docs.arduino.cc/language-reference/en/functions/digital-io/digitalread/
    kind: primary
  - title: Arduino built-in example — DigitalReadSerial
    url: https://docs.arduino.cc/built-in-examples/basics/DigitalReadSerial/
    kind: practice
---

## Why this matters

The datasheet is not background reading; it is the contract that decides whether
your circuit works or releases the magic smoke. A pin can source a few
milliamps, an input left floating reads noise, and a switch wired to the wrong
rail is a short circuit. Reading three numbers from the electrical
characteristics table prevents most dead boards.

## The idea

A GPIO pin is three registers. `DDRx` sets direction, `PORTx` sets the output
level or enables the internal pull-up, and `PINx` reads the actual voltage.
`pinMode(2, INPUT_PULLUP)` clears one bit in `DDRD` and sets one in `PORTD`; it
does not add an external resistor, it closes a 20–50 kΩ path to VCC in the chip.

The limits are hard. The ATmega328P allows 40 mA absolute maximum per pin, 20 mA
recommended, and 200 mA total across all pins. A 5 mm LED at 5 V through 220 Ω
draws about 14 mA, which is fine; the same LED without a resistor is a short.

```c
pinMode(2, INPUT_PULLUP);              // ~30k to 5V, pressed = LOW
pinMode(9, OUTPUT);

bool pressed = (PIND & (1 << PD2)) == 0;   // D2 is PD2
if (pressed) PORTB |= (1 << PB1);          // D9 high, same as digitalWrite
else         PORTB &= ~(1 << PB1);
```

Wire the switch to **GND**, not to 5 V. A switch to VCC plus the internal
pull-up leaves the pin high in both positions, so it can never read a press.
Adding an external pull-down as well makes the two resistors fight and parks the
pin near 2.5 V, where the logic level is undefined.

## Build

1. LED: D9 → 220 Ω → LED anode; LED cathode → GND. Compute the current before
   you connect it and write the number in a comment.
2. Button: one leg to D2, the other to GND. No external resistor.
3. In `setup`, call `pinMode(2, INPUT_PULLUP)` and `pinMode(9, OUTPUT)`.
4. Debounce in `loop`: remember the last raw reading and the time it changed;
   accept a new stable level only after 20 ms. On a HIGH→LOW transition,
   increment the count and print `press N`.
5. Set the LED from the count parity, and print `pind=0x%02X` once per second so
   you can watch bit 2 move.
6. Run on a board or in Wokwi, hold the button for two seconds, then release.
   One line, not forty. Remove the button lead and confirm the pull-up holds the
   input at 1.
7. Replace `digitalRead(2)` with the `PIND` expression from above and confirm
   identical behaviour. That expression is the datasheet, written down.

## Stretch

Drive the LED with `DDRB |= (1 << PB1); PORTB ^= (1 << PB1);` and delete every
`digitalWrite` call. Then read the compiled size; direct register access is
smaller because it skips the pin-number lookup.

## Traps

> [!WARNING]
> A floating input is an antenna. With no pull-up and no external resistor, a
> button pin reads random values and your counter runs on its own. `INPUT_PULLUP`
> or a 10 kΩ resistor is not optional.

> [!WARNING]
> A pin set to `OUTPUT` and driven high, wired to a switch that connects it to
> GND, is a short through the pad every time the button is pressed. It can
> exceed the 40 mA absolute maximum and damage the pin. Set the pin to `INPUT`
> before wiring, and never use `OUTPUT` to test a connection.
