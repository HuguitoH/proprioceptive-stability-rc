# Proprioceptive stability control for a 1:10-scale vehicle

Can a car keep its balance using only what it feels, before it learns to see?

<p align="center">
  <img src="docs/build/car-overview.jpg" alt="The test car with the electronics deck on top" width="560">
</p>

This repository holds the code, data and plan of my final-year Individual Study (BSc Computer Science, Canterbury Christ Church University, 2026–27):
_Low-Cost Proprioceptive Stability Control for a 1:10-Scale Vehicle without LiDAR: Towards Shared Autonomy_.

> **Research question.** To what extent can a reactive stability controller based solely on low-cost proprioception (IMU and encoder) reduce yaw-rate deviation in a 1:10-scale vehicle, and how can it be integrated into a shared-autonomy scheme?

The vehicle is a Jamara 1:10 buggy with an ESP32-S3, an MPU6050 IMU and a Hall-effect sensor on the driveshaft. The controller compares the measured yaw rate with the one expected from a kinematic bicycle model, and a Simplex-style safety layer decides when it may override the driver.

## Progress

| Stage | Status |
|---|---|
| Test platform built and wired | Done, see the [build log](docs/build-log.md) |
| Firmware core: 100 Hz control, SD logging, safety basics | Done, dead man's switch pending |
| Sensor validation and vehicle characterisation | Data collected, analysis in progress |
| Stability controller and trials | February 2027 |

## Results so far

Preliminary values from the bench and room sessions of December 2026. Each one
links the decision or data behind it. Final values come from the analysis
scripts and replace these.

- **Control loop.** The 100 Hz control period holds within 9,994 to 10,006 us with the SD logger, the Hall sensor and the battery ADC running ([D24](docs/decisions.md)). A stuck IMU bus no longer stalls control ([D25](docs/decisions.md)).
- **Gyroscope noise.** Angle random walk 0.22 to 0.25 deg/√h and bias instability 4 to 5 deg/h over two static nights ([D22](docs/decisions.md), [figure](docs/figures/allan/allan_gyro.png)).
- **Gyroscope scale.** Three full turns each way read within 0.5 % of 1080 deg.
- **Encoder.** 0.0519 ± 0.0010 m per Hall pulse (95 %) over four 10.10 m runs.
- **PWM resolution.** The servo library rounded every pulse to 19.5 us steps, which grouped speed runs into three levels. The outputs now run at 14 bits ([D28](docs/decisions.md)).
- **Speed curve.** The car starts moving from rest between 1560 and 1565 us, and speed grows almost linearly with the pulse above 1575 us. From 1580 us repeated runs agree within about 3 %.
- **Steering.** Full lock is symmetric at about ±20 deg (bicycle-model mean) with the right limit at 1950 us ([D27](docs/decisions.md)). The linkage has about 9 deg of hysteresis around centre ([D23](docs/decisions.md)).
- **Turning radius.** 0.85 to 0.88 m at full lock from yaw rate and speed, against 0.83 m predicted from the steering angle and the 0.30 m wheelbase.

## Repository layout

| Folder | Contents |
|---|---|
| [`firmware/`](firmware/) | PlatformIO project for the car. `lib/core` is hardware-free and unit-tested on the laptop |
| [`analysis/`](analysis/) | Log reader, checks and the scripts that turn the logs into results and figures |
| [`data/`](data/) | Session index, small measurements and the layout of the raw logs |
| [`docs/`](docs/) | Build log, design decisions, bill of materials, photos and figures |
| [`planning/`](planning/) | Project plan as data (`project.yaml`) and the planner that schedules it |
| [`tests/`](tests/) | Tests of the Python code |
| [`log/`](log/) | Hours worked per task, for planned-versus-actual tracking |
| [`scripts/`](scripts/) | Developer helpers |

## Getting started

**Firmware** ([PlatformIO](https://platformio.org/)):

```bash
cd firmware
pio test -e native            # unit tests on the laptop
pio run -e esp32s3 -t upload  # build and flash the car (ESC switched off, D29)
```

Only the brownout probe uses WiFi. To build it, copy `include/secrets.example.h`
to `include/secrets.h` and set your own password.

**Python** ([uv](https://docs.astral.sh/uv/)):

```bash
uv sync                       # create the environment from uv.lock
uv run pytest                 # run the tests
uv run check-log <logs>       # check car logs after a run
uv run python -m planning     # regenerate the plan tables and diagrams
```

```bash
./scripts/compiledb.sh        # once, and after adding a bench tool, for IntelliSense
```

## Working conventions

- One branch per issue, merged through a pull request that closes or references it.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/).
- Every push runs the firmware unit tests, the firmware and bench tool builds and the Python tests.
- Every design decision is recorded with its evidence in [docs/decisions.md](docs/decisions.md).

## Citation and licence

Citation details are in [CITATION.cff](CITATION.cff). Code is released under the
[MIT licence](LICENSE). Data in `data/` is released under [CC BY 4.0](data/LICENSE).
