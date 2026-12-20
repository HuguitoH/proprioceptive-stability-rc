# Build log

How the car went from a stock Jamara Dakar 1:10 buggy to the test platform of
the study. Each section matches a task of the plan and links the decisions
behind it in [decisions.md](decisions.md).

| Task | Section | Status |
|---|---|---|
| 2.1 | [Parts](#21-parts) | Done |
| 2.2 | [Upper deck mock-up](#22-upper-deck-mock-up) | Done |
| 2.3 | [Power distribution and perfboard](#23-power-distribution-and-perfboard) | Done |
| 2.4 | [Deck fabrication and wiring](#24-deck-fabrication-and-wiring) | Done |
| 2.5 | [Firmware core](#25-firmware-core) | Done |
| 2.6 | [Host tests and continuous integration](#26-host-tests-and-continuous-integration) | Done |
| 2.7 | [Safety basics](#27-safety-basics) | In progress |

---

## 2.1 Parts

Every part, with its role, spend and per-car cost, is in [bom.csv](bom.csv).
The stock steering servo was replaced by a DS3218-class servo (D23).

**Decisions.** D2, D23.

## 2.2 Upper deck mock-up

The electronics sit on an upper deck in 3 mm foam board, on the four body
posts at 8.5 cm above the chassis plate. The outline was drawn from the real
mounting holes and checked against the wheels and the suspension.

**Checks.** Clearance against the wheels and the suspension at full travel.

**Decisions.** D1, D4, D10, D11.

| | |
|---|---|
| ![Outline of the car base traced on paper](build/2.2-deck-mockup/paper-template-car-base.jpg) | ![Components laid out on the uncut foam board](build/2.2-deck-mockup/layout-from-components.jpg) |
| Outline of the car base, traced to size the deck | Components laid out on the foam board before cutting |
| ![Deck cut and fitted on the body posts](build/2.2-deck-mockup/deck-fitted.jpg) | ![Final component layout on the cut deck](build/2.2-deck-mockup/final-distribution.jpg) |
| Deck cut and fitted on the body posts | Final layout on the cut deck |

## 2.3 Power distribution and perfboard

The electronics run from their own NiMH pack through a 3 A fuse, a switch and
an LM2596S buck set to 5.0 V. The traction pack feeds the ESC, and a divider
taps its voltage for the ADC. The perfboard carries the rails, the headers for
the servo, the ESC and the receiver, and the Hall resistors.

**Checks.** Brownout test with zero resets in 790 s under WiFi load (D3).
Continuity of every joint before the first power-up. Divider calibrated
against a multimeter.

**Decisions.** D3, D12, D15, D17, D18, D19, D20.

**Drawings.** [Perfboard from above](plans/perfboard-from-above.svg) and
[from below](plans/perfboard-from-below.svg).

![Power path on the deck: battery, fuse, switch and buck regulator](build/2.3-power-perfboard/power-path.jpg)

## 2.4 Deck fabrication and wiring

The ESP32-S3 runs along the car with its antenna to the rear. The microSD
module sits flat on its own frame. Every wire keeps one colour from end to end,
following the function it carries (D20).

**Checks.** Full power-up test with all modules plugged in.

**Decisions.** D13, D14, D16, D20.

| | |
|---|---|
| ![Wired deck seen from above](build/2.4-deck-wiring/deck-wired-top.jpg) | ![ESP32-S3 on the perfboard](build/2.4-deck-wiring/esp32-on-perfboard.jpg) |
| Wired deck from above | ESP32-S3 on the perfboard, buck reading 5.0 V |

![Under the deck: motor, ESC, IMU and steering servo](build/2.4-deck-wiring/under-deck-side.jpg)

## 2.5 Firmware core

A 100 Hz control task reads the receiver, the IMU sample and the Hall speed,
and drives the servo and the ESC. The IMU is read in its own task (D25). An SD
logger on core 0 writes every cycle with a header that records the firmware
commit and the test settings. The PWM outputs run at 14 bits (D28).

**Checks.** Control period within 9994 to 10006 us with the logger, the Hall
sensor and the battery ADC running (D24). Control task unaffected by an IMU
fault (D25).

**Decisions.** D7, D8, D21, D22, D24, D25, D28.

## 2.6 Host tests and continuous integration

Hardware-free logic lives in `firmware/lib/core` and is unit-tested on the
laptop. Every push builds the firmware and the bench tools and runs the
firmware and Python tests.

**Checks.** The `python` and `firmware` checks are required on `main`.

## 2.7 Safety basics

Neutral deadband, task watchdog, throttle interlock and throttle caps (D26).
Link loss is judged on both receiver channels (D21). The ESC is powered last
and never during flashing (D29).

**Checks.** Bench logs in `data/raw/2026-12-15_safety_bench/` (D26).

**Decisions.** D6, D7, D8, D21, D26, D29.

**Open.** The dead man's switch on the throttle trigger (D6).
