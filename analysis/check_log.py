"""Quick check of one car log, meant to run in the room after every run.

Usage:
    python check_log.py log_0021.csv

It answers two questions:
1. Is the log trustworthy? (no gaps, no skipped cycles, IMU alive, sane accel)
2. What did each fixed-pulse run do? (pulse, distance, speed at release,
   whether it reached steady speed, coasting distance)

Metres per Hall pulse comes from the 15 Dec hallway rehearsal (0.0533 m, about
3 % spread). The roll-out on 16 Dec replaces it.
"""

import csv
import math
import sys
from dataclasses import dataclass

METRES_PER_PULSE = 0.0533
PULSES_PER_SHAFT_TURN = 2
CONTROL_PERIOD_US = 10_000
GAP_LIMIT_US = 10_500          # same threshold as kControlOverrunThresholdUs
HALL_TIMEOUT_US = 250_000      # same as kHallTimeoutUs: no pulse for this long is a stop
ACCEL_LSB_PER_G = 4096
NEUTRAL_US = 1462
DEADBAND_US = 25
STEADY_WINDOW_S = 0.5          # speed counts as steady if it changed less than
STEADY_TOLERANCE = 0.03        # 3 % over the last half second before release


@dataclass
class Run:
    pulse_us: int
    start: int
    release: int


def read_log(path):
    with open(path, newline="") as f:
        lines = f.read().splitlines()
    header = [line for line in lines if line.startswith("#")]
    rows = [
        {key: int(value) for key, value in row.items()}
        for row in csv.DictReader(line for line in lines if not line.startswith("#"))
    ]
    return header, rows


def speed_at(rows, i):
    """Wheel speed in m/s at row i, 0 if the shaft has not turned for the timeout."""
    row = rows[i]
    if row["hall_rev_us"] == 0:
        return 0.0
    j = i
    while j > 0 and rows[j - 1]["hall_pulses"] == row["hall_pulses"]:
        j -= 1
    if row["t_us"] - rows[j]["t_us"] > HALL_TIMEOUT_US:
        return 0.0  # the logged column keeps the last turn time after a stop
    return PULSES_PER_SHAFT_TURN * METRES_PER_PULSE / (row["hall_rev_us"] / 1e6)


def check_integrity(rows):
    problems = []
    gaps = [b["t_us"] - a["t_us"] for a, b in zip(rows, rows[1:])]
    late = sum(1 for g in gaps if g > GAP_LIMIT_US)
    skipped = sum(1 for a, b in zip(rows, rows[1:]) if b["seq"] != a["seq"] + 1)
    imu_bad = sum(1 for r in rows if r["imu_ok"] != 1)
    if late:
        problems.append(f"{late} late cycles (worst {max(gaps)} us)")
    if skipped:
        problems.append(f"{skipped} jumps in seq")
    if imu_bad:
        problems.append(f"imu_ok is 0 in {imu_bad} of {len(rows)} rows: CHECK THE IMU WIRES")
    still = [r for r in rows[:300] if r["imu_ok"] == 1]
    if still:
        g = sum(math.sqrt(r["ax"] ** 2 + r["ay"] ** 2 + r["az"] ** 2) for r in still) / len(still)
        g /= ACCEL_LSB_PER_G
        if not 0.9 < g < 1.2:
            problems.append(f"accel at rest is {g:.2f} g, expected about 1")
    return problems


def find_runs(rows):
    """Stretches where the throttle sits at one fixed width above neutral."""
    runs, start = [], None
    for i, row in enumerate(rows):
        driving = row["throttle_cmd_us"] > NEUTRAL_US + DEADBAND_US
        if driving and start is None:
            start = i
        if not driving and start is not None:
            runs.append((start, i - 1))
            start = None
    if start is not None:
        runs.append((start, len(rows) - 1))
    result = []
    for start, end in runs:
        widths = [rows[i]["throttle_cmd_us"] for i in range(start, end + 1)]
        top = max(widths)
        held = sum(1 for w in widths if w == top)
        if held * CONTROL_PERIOD_US >= 500_000:  # ignore taps shorter than 0.5 s
            result.append(Run(top, start, end))
    return result


def describe_run(rows, run):
    t0 = rows[run.start]["t_us"]
    p0 = rows[run.start]["hall_pulses"]
    release_t = rows[run.release]["t_us"]
    drive_m = (rows[run.release]["hall_pulses"] - p0) * METRES_PER_PULSE
    v_release = speed_at(rows, run.release)

    # One turn time is noisy, so compare the mean speed of the last 0.25 s with
    # the mean of a 0.25 s window half a second earlier.
    def mean_speed(end_t):
        window = [
            speed_at(rows, i)
            for i in range(run.start, run.release + 1)
            if end_t - 250_000 < rows[i]["t_us"] <= end_t
        ]
        return sum(window) / len(window) if window else 0.0

    v_late = mean_speed(release_t)
    v_early = mean_speed(release_t - STEADY_WINDOW_S * 1e6)
    steady = v_late > 0 and abs(v_late - v_early) / v_late < STEADY_TOLERANCE

    stop = run.release
    for k in range(run.release, len(rows)):
        if speed_at(rows, k) == 0.0:
            stop = k
            break
    coast_m = (rows[stop]["hall_pulses"] - rows[run.release]["hall_pulses"]) * METRES_PER_PULSE

    steer = [rows[i]["steer_cmd_us"] for i in range(run.start, run.release + 1)]
    volts = [rows[i]["battery_mv"] * 4.161 / 1000 for i in range(run.start, run.release + 1)]
    return (
        f"pulse {run.pulse_us} us | held {(release_t - t0) / 1e6:.1f} s | "
        f"drive {drive_m:.2f} m | v at release {v_release:.2f} m/s "
        f"({'STEADY' if steady else 'still accelerating'}) | coast {coast_m:.2f} m | "
        f"steer {min(steer)}-{max(steer)} | battery {min(volts):.2f}-{max(volts):.2f} V"
    )


def main(path):
    header, rows = read_log(path)
    print(path)
    for line in header[:3]:
        print("  " + line)
    if not rows:
        print("  EMPTY LOG")
        return 1
    print(f"  {len(rows)} rows, {(rows[-1]['t_us'] - rows[0]['t_us']) / 1e6:.1f} s")
    problems = check_integrity(rows)
    print("  integrity: " + ("OK" if not problems else "; ".join(problems)))
    runs = find_runs(rows)
    if not runs:
        print("  no fixed-pulse runs found")
    for n, run in enumerate(runs, 1):
        print(f"  run {n}: " + describe_run(rows, run))
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python check_log.py <log.csv>")
    sys.exit(main(sys.argv[1]))
