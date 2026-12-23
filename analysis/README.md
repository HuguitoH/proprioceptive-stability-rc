# Analysis

Scripts that turn the logged data into the numbers and figures of the study.
They read from `data/` and never edit the raw files, so every figure can be
regenerated from the dataset. Raw values are kept in the data and converted
here, so a wrong constant is fixed by editing code, not data.

## Shared modules

| Module | What it holds |
|---|---|
| `car_log.py` | Reads one car log. Sensor scales, limits and the PWM resolution come from the log header, with the values of their time for older logs |
| `vehicle.py` | Measured parameters of the car (distance per Hall pulse, wheelbase, track), each with how it was measured |
| `uncertainty.py` | GUM uncertainty budgets: Type A and Type B components, Welch-Satterthwaite degrees of freedom and the Student t coverage factor |

## Commands

| Command | Task | What it does |
|---|---|---|
| `uv run encoder-calibration <logs>` | 3.1 | Distance per Hall pulse from the push runs, with its uncertainty budget and figure |
| `uv run check-log <logs>` | all | Integrity of each car log and a summary of every fixed-pulse run |
| `uv run check-imu-log <capture> [--extract <csv>]` | 3.2 | Checks a serial capture from the IMU logger and extracts the longest clean run |
| `uv run allan-deviation <csv>` | 3.2 | Allan deviation of the gyroscope from a static capture |
| `uv run receiver-signal extract <log>` / `plot` | 2.5 | Receiver pulse dumps from the bench probe |

Figures go to `docs/figures/<topic>/`.

## Planned

- Gyroscope check (3.1), vibration spectrum (3.3), steering map
  (3.4), speed curve and turning radius (3.5), selected through `data/sessions.csv`.
- The metrics of the study (work package 7): RMSE and peak of the yaw-rate
  error, the FMVSS 126 yaw-rate ratio, the maximum speed in the double lane
  change, and the Mann–Whitney U test with Cliff's delta.
