"""Quick check of car logs, meant to run right after every test run.

        uv run check-log data/raw/2026-12-18_room_14bit/log_0050.csv [more logs ...]

It answers two questions for each log:
1. Can the log be trusted? No late cycles, no jumps in seq, the IMU alive and the
   accelerometer reading about 1 g at rest.
2. What did each fixed-pulse run do? Pulse, time held, distance, speed at
   release and whether it had settled, coasting distance, steering and battery.

Scales and limits come from the log header (analysis.car_log), and the measured
car parameters from analysis.vehicle.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from analysis.car_log import CarLog, read_car_log
from analysis.vehicle import HALL_PULSES_PER_SHAFT_TURN, METRES_PER_HALL_PULSE

LATE_CYCLE_US = 10_500        # same threshold as kControlOverrunThresholdUs
HALL_TIMEOUT_US = 250_000     # same as kHallTimeoutUs: no pulse for this long means stopped
REST_ROWS = 300               # first 3 s, while the car is still for the gyro calibration
REST_G_RANGE = (0.9, 1.2)
MIN_RUN_S = 0.5               # shorter fixed-pulse stretches are taps, not runs
STEADY_WINDOW_US = 250_000    # speed counts as settled if the mean over the last 0.25 s
STEADY_GAP_US = 500_000       # differs by less than 3 % from the mean 0.5 s earlier
STEADY_TOLERANCE = 0.03
FALLBACK_NEUTRAL_US = 1462    # logs written before the header recorded it
FALLBACK_DEADBAND_US = 25


@dataclass(frozen=True)
class Run:
    pulse_us: int
    start: int      # first row with the throttle above the deadband
    release: int    # last row of that stretch


@dataclass(frozen=True)
class RunSummary:
    pulse_us: int
    held_s: float
    drive_m: float
    release_speed_mps: float
    steady: bool
    coast_m: float
    steer_range_us: tuple[int, int]
    battery_range_v: tuple[float, float] | None


# pure logic
def wheel_speed_mps(log: CarLog) -> np.ndarray:
    """Speed per row from the time of the last full driveshaft turn, 0 when stopped.

    The logged turn time keeps its last value after the car stops, so a row counts
    as stopped when no new pulse has arrived for HALL_TIMEOUT_US.
    """
    t = log["t_us"]
    pulses = log["hall_pulses"]
    rev_us = log["hall_rev_us"]
    new_pulse = np.concatenate(([True], np.diff(pulses) != 0))
    last_pulse_t = np.maximum.accumulate(np.where(new_pulse, t, 0))
    moving = (rev_us > 0) & (t - last_pulse_t <= HALL_TIMEOUT_US)
    speed = np.zeros(len(t))
    speed[moving] = HALL_PULSES_PER_SHAFT_TURN * METRES_PER_HALL_PULSE / (rev_us[moving] / 1e6)
    return speed


def integrity_problems(log: CarLog) -> list[str]:
    """Reasons not to trust the log. Empty when it looks sound."""
    problems = []
    gaps = np.diff(log["t_us"])
    late = int(np.sum(gaps > LATE_CYCLE_US))
    if late:
        problems.append(f"{late} late cycles (worst {int(gaps.max())} us)")
    jumps = int(np.sum(np.diff(log["seq"]) != 1))
    if jumps:
        problems.append(f"{jumps} jumps in seq")

    if not log.has("imu_ok"):
        problems.append("no IMU columns (log written before the IMU was logged)")
        return problems
    imu_bad = int(np.sum(log["imu_ok"] != 1))
    if imu_bad:
        problems.append(f"imu_ok is 0 in {imu_bad} of {len(log)} rows: CHECK THE IMU WIRES")
    rest = log["imu_ok"][:REST_ROWS] == 1
    if rest.any():
        accel = np.stack([log[a][:REST_ROWS][rest] for a in ("ax", "ay", "az")])
        g = float(np.mean(np.linalg.norm(accel, axis=0))) / log.header.accel_lsb_per_g
        if not REST_G_RANGE[0] < g < REST_G_RANGE[1]:
            problems.append(f"accel at rest is {g:.2f} g, expected about 1")
    return problems


def find_runs(log: CarLog) -> list[Run]:
    """Stretches with the throttle above the deadband, held at one width for at least MIN_RUN_S."""
    neutral = log.header.neutral_us or FALLBACK_NEUTRAL_US
    deadband = log.header.deadband_us if log.header.deadband_us is not None else FALLBACK_DEADBAND_US
    throttle = log["throttle_cmd_us"]
    driving = throttle > neutral + deadband
    edges = np.diff(np.concatenate(([0], driving.astype(int), [0])))
    starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1) - 1

    runs = []
    period_s = log.header.control_period_ms / 1000
    for start, end in zip(starts, ends):
        widths = throttle[start : end + 1]
        top = int(widths.max())
        if np.sum(widths == top) * period_s >= MIN_RUN_S:
            runs.append(Run(top, int(start), int(end)))
    return runs


def summarise_run(log: CarLog, run: Run, speed: np.ndarray) -> RunSummary:
    t = log["t_us"]
    pulses = log["hall_pulses"]
    release_t = t[run.release]

    def mean_speed(end_t: float) -> float:
        window = (t > end_t - STEADY_WINDOW_US) & (t <= end_t)
        window[: run.start] = False
        window[run.release + 1 :] = False
        return float(speed[window].mean()) if window.any() else 0.0

    late, early = mean_speed(release_t), mean_speed(release_t - STEADY_GAP_US)
    steady = late > 0 and abs(late - early) / late < STEADY_TOLERANCE

    stopped_after = np.flatnonzero(speed[run.release :] == 0.0)
    stop = run.release + int(stopped_after[0]) if stopped_after.size else len(speed) - 1

    steer = log["steer_cmd_us"][run.start : run.release + 1]
    battery = None
    if log.has("battery_mv") and log.header.divider_factor:
        volts = log["battery_mv"][run.start : run.release + 1] * log.header.divider_factor / 1000
        battery = (float(volts.min()), float(volts.max()))

    return RunSummary(
        pulse_us=run.pulse_us,
        held_s=float(release_t - t[run.start]) / 1e6,
        drive_m=float(pulses[run.release] - pulses[run.start]) * METRES_PER_HALL_PULSE,
        release_speed_mps=float(speed[run.release]),
        steady=steady,
        coast_m=float(pulses[stop] - pulses[run.release]) * METRES_PER_HALL_PULSE,
        steer_range_us=(int(steer.min()), int(steer.max())),
        battery_range_v=battery,
    )


# output
def format_summary(s: RunSummary) -> str:
    battery = f"{s.battery_range_v[0]:.2f}-{s.battery_range_v[1]:.2f} V" if s.battery_range_v else "not logged"
    return (
        f"pulse {s.pulse_us} us | held {s.held_s:.1f} s | drive {s.drive_m:.2f} m | "
        f"v at release {s.release_speed_mps:.2f} m/s ({'STEADY' if s.steady else 'still accelerating'}) | "
        f"coast {s.coast_m:.2f} m | steer {s.steer_range_us[0]}-{s.steer_range_us[1]} | battery {battery}"
    )


def report(path: Path) -> bool:
    """Print the check of one log. Returns True if the log can be trusted."""
    print(path)
    try:
        log = read_car_log(path)
    except ValueError as error:
        print(f"  UNREADABLE: {error}")
        return False
    h = log.header
    print(f"  firmware {h.firmware or 'not recorded'}, built {h.built or 'unknown'}, "
          f"pwm {h.pwm_bits} bit, reset reason {h.reset_reason if h.reset_reason is not None else 'not recorded'}")
    if len(log) == 0:
        print("  EMPTY LOG")
        return False
    print(f"  {len(log)} rows, {log.duration_s:.1f} s")
    problems = integrity_problems(log)
    print("  integrity: " + ("OK" if not problems else "; ".join(problems)))

    runs = find_runs(log)
    if not runs:
        print("  no fixed-pulse runs found")
    speed = wheel_speed_mps(log)
    for n, run in enumerate(runs, start=1):
        print(f"  run {n}: " + format_summary(summarise_run(log, run, speed)))
    return not problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("logs", type=Path, nargs="+")
    args = parser.parse_args(argv)
    trusted = [report(path) for path in args.logs]
    return 0 if all(trusted) else 1


if __name__ == "__main__":
    sys.exit(main())
