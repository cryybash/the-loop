---
day: 6
title: I2C and SPI sensors
minutes: 75
type: build
objective: Read a sensor register over I2C and prove an SPI link with a loopback, failing safely when either is missing.
done_when:
  - the bus scan prints exactly `0x68`, then `whoami=0x68` and an acceleration line in milli-g
  - with SDA disconnected the scan prints `no devices`, the sketch keeps printing, and the LED still blinks
  - with D11 jumpered to D12 the SPI line reads `spi A5 -> A5 ok`; without the jumper it reads `spi loopback failed` and does not hang
sources:
  - title: Arduino docs — Wire (I2C)
    url: https://docs.arduino.cc/learn/communication/wire/
    kind: primary
  - title: Arduino docs — SPI
    url: https://docs.arduino.cc/learn/communication/spi/
    kind: primary
  - title: Arduino tutorial — SPI transaction
    url: https://docs.arduino.cc/tutorials/communication/SPITransaction/
    kind: practice
---

## Why this matters

Almost every sensor you will meet speaks I2C or SPI. Both are buses, not
function calls: a transaction can fail, a device can be absent, and a shared
clock can be held low by one broken part. Code that assumes the sensor is there
works on your desk and hangs in the field. Code that checks the transaction
tells you which wire to wiggle.

## The idea

I2C uses two open-drain wires, SDA and SCL, with pull-up resistors. A transfer
starts with a 7-bit address plus a read/write bit, each byte is acknowledged,
and a stop ends it. Everyone shares the bus, so a stuck device takes the bus
down. 100 kHz is the safe default; 400 kHz is fast mode. Clock stretching means
a slow device may hold SCL low until it is ready.

SPI uses four wires: clock, MOSI, MISO, and one chip-select per device. There
are no addresses and no acknowledgements; it is a shift register, full duplex,
and whatever you clock out comes back on MISO at the same time. Mode 0
(`SPI_MODE0`) is the common case: idle low, sample on the rising edge.

```c
/* I2C: read WHO_AM_I (0x75) from an MPU6050 at 0x68 */
Wire.beginTransmission(0x68);
Wire.write(0x75);
if (Wire.endTransmission(false) == 0 && Wire.requestFrom(0x68, 1) == 1) {
  uint8_t who = Wire.read();        /* 0x68 on a healthy part */
}
```

The MPU6050 keeps acceleration in six big-endian bytes starting at 0x3B, at
16384 LSB per g in the default ±2 g range. Combine two bytes into an `int16_t`
before scaling; read them as separate bytes and you get nonsense.

## Build

1. Wire the MPU6050: SDA → A4, SCL → A5, VCC → 3.3 V, GND → GND. Modules with
   a regulator also accept 5 V; the bare chip does not.
2. Scan addresses 1–127 with `beginTransmission` and `endTransmission() == 0`.
   Print `0x68`, or `no devices` if the list is empty. Do not block on absence.
3. Read register 0x75 and print `whoami=`. Then read six bytes from 0x3B and
   print `ax=<milli-g>` using integer math: `ax * 1000 / 16384`.
4. SPI loopback: leave the LED on D9 blinking, put CS on D10, and jumper D11
   (MOSI) to D12 (MISO). At 1 MHz, mode 0, transfer `0xA5`; print
   `spi A5 -> A5 ok` or `spi loopback failed`.
5. Pull the SDA lead and rerun. The scan must report `no devices` and the blink
   must continue; a missing sensor is a message, not a hang.
6. No board: Wokwi has both the MPU6050 and an Arduino Uno; the jumper is a wire
   between two pins. Same code, same evidence.

## Stretch

Add an SSD1306 display at 0x3C and make the scan print both addresses. Then set
`Wire.setClock(400000)` and time 100 accelerometer reads with `micros()`; the
faster bus should cut the time roughly in half, and the scan must still work.

## Traps

> [!WARNING]
> I2C needs pull-ups. A bare sensor with no resistors leaves SDA and SCL unable
> to return high and the bus dead; two breakout boards that each add 4.7 kΩ put
> 2.35 kΩ on the bus, which is usually fine but not free. Count the pull-ups.

> [!WARNING]
> SPI chip select must be driven high before `SPI.begin()` and between
> transactions. A floating CS lets the device drive MISO whenever it likes, so
> your loopback or sensor read returns another device's bits and looks like a
> wiring fault.
