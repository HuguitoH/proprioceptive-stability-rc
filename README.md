# Proprioceptive stability control for a 1:10-scale vehicle

[![CI](https://img.shields.io/github/actions/workflow/status/HuguitoH/proprioceptive-stability-rc/ci.yml?branch=main&label=CI)](https://github.com/HuguitoH/proprioceptive-stability-rc/actions/workflows/ci.yml)
[![Code licence: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE)
[![Data licence: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-blue)](data/LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Firmware: ESP32-S3](https://img.shields.io/badge/firmware-ESP32--S3%20%C2%B7%20PlatformIO-orange)
[![Conventional Commits](https://img.shields.io/badge/commits-conventional-brightgreen)](https://www.conventionalcommits.org/)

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
| Sensor validation and vehicle characterisation | Done (milestone M2), see the results below |
| Stability controller, trials and Simplex layer | January to March 2027 |

## Results so far

The analysis scripts write their results to [`results/`](results/), and each line
below names the command that rebuilds it from the logs. The other lines point to the
decision that recorded them. Uncertainties are expanded uncertainties at about 95 %
([GUM](https://www.bipm.org/en/doi/10.59161/JCGM100-2008E)).

- **Control loop.** The 100 Hz control period holds within 9,994 to 10,006 µs with the SD logger, the Hall sensor and the battery ADC running ([D24](docs/decisions.md)). A stuck IMU bus no longer stalls control ([D25](docs/decisions.md)).
- **Gyroscope noise at rest.** Angle random walk 0.22 to 0.25 °/√h and bias instability 4 to 5 °/h over two static nights ([D22](docs/decisions.md), [figure](docs/figures/allan/allan_gyro.png)).
- **Gyroscope scale.** −0.01 % ± 0.27 % over 11 full turns between floor marks. The datasheet allows ±3 % (`gyro-scale`, [figure](docs/figures/gyro/gyro_scale.png)).
- **Encoder.** 51.9 ± 1.0 mm per Hall pulse over four 10.10 m runs (`encoder-calibration`). The small number of runs is why the coverage factor is 3.06. Six more runs are planned.
- **Vibration.** With the motor running and the wheels off the ground, gyro noise is 9 to 14 times higher than at rest. A first-order 10 Hz filter leaves 0.30 °/s at a cost of 10.8 ms of delay (`vibration`, [figures](docs/figures/vibration/)). Aliasing is still to be checked at 1 kHz.
- **PWM resolution.** The servo library rounded every pulse to 19.5 µs steps, which grouped speed runs into three levels. The outputs now run at 14 bits ([D28](docs/decisions.md)).
- **Speed curve.** The car starts moving between 1560 and 1565 µs. From 1580 to 1600 µs steady speed grows linearly, at 42 ± 3.5 mm/s per µs. At 1610 µs the car was still accelerating when the room ran out (`speed-curve`, [figure](docs/figures/speed_curve/speed_traces.png)).
- **Steering.** Full lock is 18.9° at 999 µs and 19.7° at 1950 µs. The same pulse gives a wheel angle about 9° apart depending on the side the steering comes from (hysteresis, reduced but not removed by the new servo, [D23](docs/decisions.md)) (`steering-map`, [figure](docs/figures/steering/steering_map.png)).
- **Turning radius.** At full lock the radius measured from speed and yaw rate is 0.877 ± 0.018 m to the left and 0.861 ± 0.011 m to the right. The bicycle model predicts 0.877 to 0.927 m and 0.838 to 0.890 m. The prediction is a range because the locked centre shaft puts the turning centre between the axles (`turning-radius`, [figure](docs/figures/turning_radius/turning_radius.png)).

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
pio run -e esp32s3 -t upload  # build and flash the car
```

> [!WARNING]
> Switch the ESC off before flashing and power it last, once the firmware sends neutral. After flashing with the ESC powered, the motor once ran at full throttle with the wheels in the air. The cause is not confirmed ([D29](docs/decisions.md)).

Only the brownout probe uses WiFi. To build it, copy `include/secrets.example.h`
to `include/secrets.h` and set your own password.

**Python** ([uv](https://docs.astral.sh/uv/)):

```bash
uv sync                       # create the environment from uv.lock
uv run pytest                 # run the tests
uv run check-log <logs>       # check car logs after a run
uv run turning-radius         # one analysis: writes results/turning_radius.json
uv run figures                # every figure from the results (add --poster for the poster set)
uv run tables                 # LaTeX tables for the thesis
uv run python -m planning     # regenerate the plan tables and diagrams
```

```bash
./scripts/compiledb.sh        # once, and after adding a bench tool, for IntelliSense
```

> [!NOTE]
> Raw logs are not in the repository. [`data/`](data/) holds the session index and
> the small measurements, and the scripts read the raw logs from `data/raw/`.

## Working conventions

- One branch per issue, merged through a pull request that closes or references it.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/).
- Every push runs the firmware unit tests, the firmware and bench tool builds and the Python tests.
- Every design decision is recorded with its evidence in [docs/decisions.md](docs/decisions.md).

## Citation and licence

Citation details are in [CITATION.cff](CITATION.cff). Code is released under the
[MIT licence](LICENSE). Data in `data/` is released under [CC BY 4.0](data/LICENSE).
