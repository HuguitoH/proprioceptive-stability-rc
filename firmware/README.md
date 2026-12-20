# Firmware

PlatformIO project for the ESP32-S3 on the car. It reads the receiver, the IMU
and the Hall sensor, decides what the servo and the ESC receive, and logs every
control cycle to the microSD card.

## Build, test and flash

```bash
pio test -e native            # unit tests of lib/core on the laptop
pio run -e esp32s3            # build the car firmware
pio run -e esp32s3 -t upload  # flash the car (ESC switched off, see below)
pio device monitor            # serial output
```

Every build prints the firmware version (`<commit>` or `<commit>-dirty`), and
the same string is written in the header of every log.

## Layout

| Path | Contents |
|---|---|
| `include/config.h` | Every pin, limit and calibration value of this car, each with the reason or measurement behind it. The only place where they are defined |
| `src/` | The car: `main.cpp` (tasks and setup), `Actuation` (servo and ESC), `ImuReader` (IMU task), `Logger` (SD logger task) |
| `lib/core/` | Pure logic with no Arduino or hardware calls, unit-tested on the laptop |
| `lib/hall/`, `lib/mpu6050/`, `lib/rc_input/` | Drivers for the Hall sensor, the IMU and the receiver channels |
| `test/` | One native test suite per `lib/core` module |
| `tools/` | Bench tools, each its own PlatformIO project, built in CI |
| `scripts/git_version.py` | Puts the git commit in the build |

## Tasks

| Task | Core | Priority | Period | Job |
|---|---|---|---|---|
| control | 1 | 5 | 10 ms | Reads the receiver, the Hall sensor and the latest IMU sample, decides the command, drives the servo and the ESC, queues one log sample. Watched by the task watchdog |
| imu | 1 | 4 | 10 ms | Reads the MPU6050 and calibrates the gyroscope bias at startup. Kept out of the control task so a stuck I2C bus cannot stall control (D25) |
| logger | 0 | 2 | waits on the queue, at most 100 ms | Writes the queued samples to the SD card, reads the battery every 100 ms, flushes every second |
| loop | 1 | 1 | — | Serial status, off during test runs (D24) |

The control task never waits on another task. It copies the latest IMU sample
under a mux and pushes the log sample without blocking. A full queue drops the
sample and counts it.

## Safety

- Link loss: either receiver channel older than 40 ms puts steering at centre and throttle at neutral (D7, D21).
- Throttle interlock: after startup or a link loss, throttle stays at neutral until the trigger is seen at neutral (D26).
- Neutral deadband of 25 us and throttle caps for test runs (D26).
- Task watchdog of about 1 s on the control task (D8, D26).
- PWM outputs at 14 bits, checked at startup (D28).
- Power order: flash with the ESC switched off, and power the ESC last (D29).

## Log format

One CSV file per power-up, `/log_NNNN.csv`. The header records the firmware
version, the PWM resolution, the reset reason, the throttle limits, the
battery divider factor and the IMU settings. The columns are defined in
`lib/core/src/log_sample.h`. Raw values are logged (IMU counts, battery
millivolts at the tap) and converted in the analysis.

## Conventions

- Hardware-facing modules and drivers use PascalCase file names (`Actuation.cpp`). Pure logic in `lib/core` uses snake_case (`drive_command.h`).
- Anything that can be decided without hardware goes in `lib/core` with a test before it reaches the car.
- Value types take every field in their constructor, so a forgotten field is a compile error.
- Comments explain why. Measured values say when and how they were measured.
