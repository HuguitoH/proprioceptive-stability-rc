# Data

Everything the car and the bench tools recorded, and the index that says what
each recording is.

## Layout

| Path | In git | Contents |
|---|---|---|
| `sessions.csv` | yes | One row per raw file: date, session, task, test, commanded pulse, PWM resolution, setup, validity and notes |
| `bench/` | yes | Small bench measurements typed or exported by hand |
| `steering/` | yes | Steering angles measured from the sweep photos, with the clicked pixels so anyone can re-measure |
| `raw/` | no | One folder per session, named `YYYY-MM-DD_session`. Logs from the car's microSD card, serial captures and photos |
| `processed/` | no | Files the analysis writes. Always regenerated from `raw/` |

Log numbers restart when the card is reset, so a file is identified by its
path inside `raw/`, never by its name alone.

## Reading the index

- `pwm_bits` is the resolution of the PWM output when the log was written.
  At 10 bits every pulse was rounded down to a 19.5 us step (D28), so the
  analysis computes the real width from the commanded one.
- `valid` is `yes`, `no`, `partial` (for example still accelerating at release),
  `assisted` (helped by hand) or `raw` (an original capture with a cleaned copy).
- Notes marked "inferred from log" were reconstructed from the log itself
  because no session notes were taken.

## Raw data

Raw files are not stored in git: they are large, cannot be diffed and some are
photos. They are kept on the laptop and in a second copy outside it.
At the end of the project (task 8.1) the cleaned dataset, this index and a data
dictionary are published in a public archive with a DOI, and linked from here.

**Known gaps.** Five raw logs of 15 Dec are indexed but missing from this copy:
`2026-12-15_steering_friction/log_0018.csv` and `2026-12-15_safety_bench/log_0026.csv` to `log_0029.csv`.
The SD card holds the originals and they will be restored after 10 Jan.

Data in this folder is released under [CC BY 4.0](LICENSE).
