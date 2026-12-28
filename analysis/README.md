# Analysis

Scripts that turn the logged data into the numbers and figures of the study.
They read from `data/` and never edit the raw files, so every figure can be
regenerated from the dataset. Raw values are kept in the data and converted
here, so a wrong constant is fixed by editing code, not data.

## From data to figure

Every analysis goes through three steps, each in its own place:

```
explore                 calculate                     present
notebooks/eda_*.ipynb → analysis/<topic>.py         → analysis/figures/<topic>.py
(look at the data,      (numbers and their GUM          and analysis/tables.py
 decide what to          uncertainty, with tests,      (read the results, draw
 measure)                no plotting)                   figures and write tables)
                               ↓
                        results/<topic>.json   ← the numbers the thesis and the poster use
```

No final number comes from a notebook. Changing a figure never recomputes a
number, and a number is never copied by hand.

A figure shows the evidence and its caption states the conclusion, so figures
carry no title. A result of a few numbers is a table, not a figure. Poster
figures (`--poster`) use the style of the poster mockup and read the same results.

## Shared modules

| Module | What it holds |
|---|---|
| `car_log.py` | Reads one car log. Sensor scales, limits and the PWM resolution come from the log header, with the values of their time for older logs |
| `vehicle.py` | Measured parameters of the car (distance per Hall pulse, wheelbase, track), each with how it was measured |
| `uncertainty.py` | GUM uncertainty budgets: Type A and Type B components, Welch-Satterthwaite degrees of freedom and the Student t coverage factor |
| `results.py` | Writes and reads `results/<topic>.json` |
| `plotting.py` | The figure style of engineering papers: STIX serif (as in IEEE papers), black and grey, markers instead of colours, no titles, ISO 80000 axis labels. Thesis and poster sizes, PDF and PNG output |
| `tables.py` | LaTeX tables (booktabs) written from the results, such as the GUM uncertainty budgets |

## Commands

| Command | Task | What it does |
|---|---|---|
| `uv run encoder-calibration <logs>` | 3.1 | Distance per Hall pulse from the push runs, with its uncertainty budget |
| `uv run gyro-scale <log>` | 3.1 | Scale error of the yaw gyroscope from turns made by hand between marks |
| `uv run speed-curve` | 3.5 | Steady speed against the throttle pulse from the room runs, with zones, lower bounds and a linear fit |
| `uv run vibration` | 3.3 | Yaw-rate noise on the stand and the floor, and the noise left by low-pass filters against their delay |
| `uv run steering-map` | 3.4 | Wheel angle against the servo pulse for both wheels, hysteresis, straight ahead and the turning radius predicted at each lock |
| `uv run turning-radius` | 3.5 | Turning radius at full lock from the circles, against the rear-to-front interval the steering map predicts |
| `uv run figures [topic ...] [--poster]` | all | Draws every figure whose results exist, as PDF and PNG, for the thesis or the A1 poster |
| `uv run tables` | all | Writes the LaTeX tables in `docs/tables/` |
| `uv run check-log <logs>` | all | Integrity of each car log and a summary of every fixed-pulse run |
| `uv run check-imu-log <capture> [--extract <csv>]` | 3.2 | Checks a serial capture from the IMU logger and extracts the longest clean run |
| `uv run allan-deviation <csv>` | 3.2 | Allan deviation of the gyroscope from a static capture |
| `uv run receiver-signal extract <log>` / `plot` | 2.5 | Receiver pulse dumps from the bench probe |

Figures go to `docs/figures/<topic>/` (PDF for LaTeX, PNG for GitHub) and tables to `docs/tables/`.

## Planned

- The metrics of the study (work package 7): RMSE and peak of the yaw-rate
  error, the FMVSS 126 yaw-rate ratio, the maximum speed in the double lane
  change, and the Mann–Whitney U test with Cliff's delta.
