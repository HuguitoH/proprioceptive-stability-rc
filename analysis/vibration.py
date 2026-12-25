"""Vibration seen by the IMU, and what a low-pass filter would cost (task 3.3).

        uv run vibration

Stand logs (session vibration_stand): the car on a stand with the wheels in the
air, 30 s at neutral (motor off) and then a fixed throttle pulse. Room logs
(session room_14bit, linear zone): the last seconds of the steady speed runs, on
the floor.

What the exploration (notebooks/eda_vibration.ipynb) found and this script
measures:
- With the motor on, the noise of the yaw rate rises about ten times and is
  spread over the whole band rather than in peaks at the wheel or shaft
  frequencies. The most likely source is the motor, far above the 50 Hz Nyquist
  limit, folded into the band by aliasing. It cannot be proven at 100 Hz.
- On the floor most of the yaw-rate energy is below 10 Hz: real motion of the
  car. On the stand most of it is above 10 Hz: vibration.

Noise is the standard deviation of a segment after removing its mean. Its
uncertainty is Type A, from the scatter of the standard deviations of 1 s
blocks.

The filter trade-off applies first-order and second-order Butterworth low-pass
filters at several cut-offs to the stand signal (vibration only) and reports
the noise left against the delay at 2 Hz, inside the band of the controller. A
filter after sampling cannot remove noise that aliasing already folded below
its cut-off; only the sensor's own low-pass filter (DLPF), before sampling, can.
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import signal

from analysis import results
from analysis.car_log import CarLog, read_car_log
from analysis.check_log import find_runs
from analysis.uncertainty import coverage_factor

FS_HZ = 100.0
NEUTRAL_US = 1500             # above this the throttle command is the fixed pulse
SETTLE_S = 3.0                # left out after the step, while the wheels spin up
EDGE_S = 0.2                  # left out before the release
ROOM_SECONDS = 3.0            # last seconds of each room run
SPLIT_HZ = 10.0               # boundary between motion of the car and vibration
CUTOFFS_HZ = (3.0, 5.0, 8.0, 10.0, 15.0, 20.0)
DELAY_AT_HZ = 2.0             # inside the band of the yaw-rate controller
BLOCK_S = 1.0
NPERSEG = 256


def gyro_z_dps(log: CarLog) -> np.ndarray:
    return log["gz"] / log.header.gyro_lsb_per_dps


def segment_noise(x: np.ndarray) -> tuple[float, float, int]:
    """Standard deviation of x and its Type A standard uncertainty from 1 s blocks."""
    block = int(BLOCK_S * FS_HZ)
    n = x.size // block
    if n < 2:
        raise ValueError("a segment needs at least two blocks of 1 s")
    stds = np.array([x[i * block:(i + 1) * block].std() for i in range(n)])
    return float(x.std()), float(stds.std(ddof=1) / math.sqrt(n)), n - 1


def psd(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return signal.welch(x - x.mean(), fs=FS_HZ, nperseg=min(NPERSEG, x.size))


def share_above(x: np.ndarray, split_hz: float = SPLIT_HZ) -> float:
    f, p = psd(x)
    return float(p[f > split_hz].sum() / p.sum())


@dataclass(frozen=True)
class StandLog:
    log: str
    pulse_us: int
    shaft_hz: float
    rest: np.ndarray          # yaw rate, motor off
    on: np.ndarray            # yaw rate, motor on at the fixed pulse


def read_stand(path: Path) -> StandLog:
    log = read_car_log(path)
    gz, cmd = gyro_z_dps(log), log["throttle_cmd_us"]
    on = cmd > NEUTRAL_US
    first, last = int(np.argmax(on)), len(on) - int(np.argmax(on[::-1]))
    settle, edge = int(SETTLE_S * FS_HZ), int(EDGE_S * FS_HZ)
    rev = log["hall_rev_us"][first + settle:last - edge]
    return StandLog(path.name, int(cmd[on].max()), float(1e6 / np.median(rev[rev > 0])),
                    gz[settle:first - edge], gz[first + settle:last - edge])


def read_room(path: Path) -> tuple[int, np.ndarray]:
    log = read_car_log(path)
    run = find_runs(log)[0]
    t = log["t_us"]
    window = (t > t[run.release] - ROOM_SECONDS * 1e6) & (np.arange(len(t)) <= run.release)
    return run.pulse_us, gyro_z_dps(log)[window]


def filter_coefficients(kind: str, cutoff_hz: float) -> tuple[np.ndarray, np.ndarray]:
    if kind == "first order":
        alpha = 1 - math.exp(-2 * math.pi * cutoff_hz / FS_HZ)       # exponential moving average
        return np.array([alpha]), np.array([1.0, alpha - 1])
    if kind == "butterworth 2":
        return signal.butter(2, cutoff_hz, fs=FS_HZ)
    raise ValueError(f"unknown filter: {kind}")


def delay_ms(b: np.ndarray, a: np.ndarray, at_hz: float = DELAY_AT_HZ) -> float:
    _, gd = signal.group_delay((b, a), w=[at_hz], fs=FS_HZ)
    return float(gd[0] / FS_HZ * 1000)


@dataclass(frozen=True)
class FilterPoint:
    kind: str
    cutoff_hz: float
    delay_ms: float
    noise_dps: float          # mean over the stand logs of the yaw-rate noise left


def tradeoff(stand: list[StandLog]) -> list[FilterPoint]:
    out = []
    for kind in ("first order", "butterworth 2"):
        for fc in CUTOFFS_HZ:
            b, a = filter_coefficients(kind, fc)
            left = [signal.lfilter(b, a, s.on - s.on.mean())[int(FS_HZ):].std() for s in stand]
            out.append(FilterPoint(kind, fc, delay_ms(b, a), float(np.mean(left))))
    return out


def read_rows(sessions: Path, session: str, test: str) -> list[dict]:
    with sessions.open(newline="") as f:
        return [r for r in csv.DictReader(f) if r["session"] == session and r["test"] == test and r["valid"] != "no"]


def analyse(sessions: Path, raw: Path) -> dict:
    stand = [read_stand(raw / r["log"]) for r in read_rows(sessions, "vibration_stand", "vibration")]
    room_rows = [r for r in read_rows(sessions, "room_14bit", "speed run") if 1580 <= int(r["pulse_us"] or 0) <= 1600]
    room = [read_room(raw / r["log"]) for r in room_rows]

    stand_out = []
    for s in stand:
        rest, u_rest, dof_rest = segment_noise(s.rest)
        on, u_on, dof_on = segment_noise(s.on)
        stand_out.append({
            "log": s.log, "pulse_us": s.pulse_us, "shaft_hz": s.shaft_hz, "wheel_hz": s.shaft_hz / 3,
            "rest_dps": rest, "rest_U": coverage_factor(dof_rest) * u_rest,
            "on_dps": on, "on_U": coverage_factor(dof_on) * u_on,
            "ratio": on / rest, "share_above_split_on": share_above(s.on),
            "psd_rest": [list(map(float, v)) for v in psd(s.rest)],
            "psd_on": [list(map(float, v)) for v in psd(s.on)],
        })
    room_out = [{"log": Path(r["log"]).name, "pulse_us": p, "dps": float(x.std()), "share_above_split": share_above(x),
                 "psd": [list(map(float, v)) for v in psd(x)]} for r, (p, x) in zip(room_rows, room)]
    return {
        "fs_hz": FS_HZ, "split_hz": SPLIT_HZ, "delay_at_hz": DELAY_AT_HZ,
        "stand": stand_out, "room": room_out,
        "filters": [vars(p) for p in tradeoff(stand)],
    }


def format_report(r: dict) -> str:
    lines = ["stand, yaw rate noise (95 %):"]
    for s in r["stand"]:
        lines.append(f"  {s['pulse_us']} us: off {s['rest_dps']:.3f} ± {s['rest_U']:.3f}, on {s['on_dps']:.2f} ± "
                     f"{s['on_U']:.2f} deg/s (x{s['ratio']:.0f}), {100 * s['share_above_split_on']:.0f} % above "
                     f"{r['split_hz']:.0f} Hz, wheel {s['wheel_hz']:.1f} Hz, shaft {s['shaft_hz']:.1f} Hz")
    shares = [x["share_above_split"] for x in r["room"]]
    lines.append(f"room, {len(r['room'])} runs at 1580 to 1600 us: {100 * min(shares):.0f} to {100 * max(shares):.0f} % "
                 f"of the yaw-rate energy above {r['split_hz']:.0f} Hz")
    lines.append(f"low-pass filters on the stand signal (noise left, delay at {r['delay_at_hz']:.0f} Hz):")
    for f in r["filters"]:
        lines.append(f"  {f['kind']:14s} {f['cutoff_hz']:4.0f} Hz: {f['noise_dps']:.2f} deg/s, {f['delay_ms']:.1f} ms")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vibration", description=__doc__.split("\n")[0])
    parser.add_argument("--sessions", type=Path, default=Path("data/sessions.csv"))
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--results", type=Path, default=results.RESULTS_DIR)
    args = parser.parse_args(argv)

    r = analyse(args.sessions, args.raw)
    print(format_report(r))
    print(f"results: {results.write('vibration', r, args.results)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
