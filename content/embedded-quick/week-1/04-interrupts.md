---
day: 4
title: Interrupts and the ISR contract
minutes: 75
type: build
objective: Count edges in an interrupt handler and hand them to the main loop without losing or double-counting events.
done_when:
  - ten deliberate presses print `total=10`; one press held for a full second prints exactly one
  - the host test rejects timestamps 1002 and 1003 after 1000, accepts 1005, and handles the wrap case 0xFFFFFFFE → 0x04
  - the handler body contains no `Serial`, `delay`, `malloc`, or bus call, and the counter is copied with interrupts disabled
sources:
  - title: Arduino reference — attachInterrupt()
    url: https://docs.arduino.cc/language-reference/en/functions/external-interrupts/attachInterrupt/
    kind: primary
  - title: Rust embedded book — concurrency
    url: https://docs.rust-embedded.org/book/concurrency/index.html
    kind: primary
  - title: Wokwi docs — simulator
    url: https://docs.wokwi.com/
    kind: practice
---

## Why this matters

Polling works until the event is shorter than your loop. Interrupts let the
hardware call you, but they run with interrupts disabled, so the rules are
stricter and the failures are intermittent.

## The idea

The chip has a vector table: one address per interrupt source. When the source
fires, the CPU saves the program counter, jumps to the vector, runs your handler,
and returns. On an Uno, `attachInterrupt(...)` binds INT0 to D2; only D2 and D3
have one.

The handler must be short and must not block. `Serial.print` waits for a buffer
to drain, `delay` waits for a timer, and both need interrupts that cannot run
while you are in the handler. Shared state needs `volatile`, and any value wider
than one byte needs a critical section on both sides.

```c
volatile uint32_t edges = 0;
static volatile uint32_t last_ms = 0;
static void on_edge(void) {
  uint32_t now = millis();
  if (edge_ok(now, last_ms)) {      /* 5 ms guard against contact bounce */
    last_ms = now;
    edges++;
  }
}
/* in loop(): */
noInterrupts();
uint32_t total = edges;
interrupts();
```

`millis()` is frozen inside the handler: its own Timer0 interrupt is masked
while you are there. Read it as "when this edge arrived", not as a clock.

## Build

1. Button: one leg to D2, the other to GND, `pinMode(2, INPUT_PULLUP)` in
   `setup`.
2. Put `edge_ok(now, last)` in `lib/edge/edge.c`: true when the unsigned
   difference is at least 5 ms, the same subtraction rule as day 3.
3. `attachInterrupt(digitalPinToInterrupt(2), on_edge, FALLING)` in `setup`.
4. In `loop`, every 250 ms take a snapshot with interrupts disabled and print
   `total=`. Do not print from the handler.
5. Host-test `edge_ok`: 1000 → 1002 false, 1003 false, 1005 true; and
   0xFFFFFFFE → 0x04 true, → 0x02 false.
6. Press ten times slowly, then hold once for a second. Run the same sketch in
   Wokwi if you have no board.

## Stretch

Add a second handler on D3 (INT1) and count both edges. Take one snapshot that
copies both counters with interrupts disabled, so the printed pair can never
describe two different moments. Explain which handler wins if both fire at once:
the one with the lower vector address, because the other stays pending.

## Traps

> [!WARNING]
> `Serial.print` in an ISR eventually hangs: the 64-byte transmit buffer fills,
> `print` spins waiting for the UART interrupt, which cannot run in the handler.

> [!WARNING]
> A counter changed in an ISR and read in `loop` must be `volatile`. Without it,
> the optimiser caches the value in a register and the loop prints `total=0`
> while the handler is demonstrably running.
