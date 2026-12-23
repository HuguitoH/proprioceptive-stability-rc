"""Scale error of the yaw gyroscope from turns made by hand (task 3.1).

        uv run gyro-scale data/raw/2026-12-17_gyro/log_0039.csv

It writes results/gyro.json, which the figures and the thesis read.

The car sits still for the first seconds, which gives the bias, and is then
turned by hand on the floor: three full turns one way and back, then quarter and
half turns, each ending with the nose on a mark. Integrating the yaw rate gives

        measured angle = (1 + e) * true angle + residual bias * time

The residual bias is small here (the car ends within a couple of degrees of
where it started after more than a minute of turning), so every turn between
two marks is a reading of the scale. The scale 1 + e is the least-squares fit
of the measured angles against the nominal ones (multiples of 90 deg) through
the origin, and the scatter of the residuals measures how well the nose was put
on the marks. Its uncertainty is Type A, with one degree of freedom less than
the number of turns. Long turns weigh more, since an error at the marks is the
same for any turn.

A turn starts and ends where the car rests on a mark (a pause whose angle is
close to a multiple of 90 deg) or where it reverses.
"""
from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from analysis import results
from analysis.car_log import CarLog, read_car_log
from analysis.uncertainty import Budget, Component, combine

REST_ROWS = 300            # first 3 s still: the bias the firmware also measures at start-up
STILL_DPS = 3.0            # below this the car counts as resting on a mark
STILL_ROWS = 15            # for at least 0.15 s
MARK_TOLERANCE_DEG = 10.0  # a rest within this of a multiple of 90 deg is on a mark
STEP_DEG = 90.0


def yaw_angle_deg(log: CarLog, rest_rows: int = REST_ROWS) -> tuple[np.ndarray, np.ndarray]:
    """Time in s from the start and the integrated yaw angle in deg, bias removed."""
    t_us, gz = log["t_us"], log["gz"]
    rate = (gz - gz[:rest_rows].mean()) / log.header.gyro_lsb_per_dps
    dt = np.diff(t_us, prepend=t_us[0]) / 1e6
    return (t_us - t_us[0]) / 1e6, np.cumsum(rate * dt)


def _rests(t: np.ndarray, angle: np.ndarray) -> list[tuple[float, float]]:
    rate = np.gradient(angle, t)
    still = np.convolve(np.abs(rate) < STILL_DPS, np.ones(STILL_ROWS) / STILL_ROWS, "same") > 0.95
    edges = np.flatnonzero(np.diff(np.r_[0, still.astype(int), 0]))
    return [(float(t[a]), float(angle[a:b].mean())) for a, b in zip(edges[::2], edges[1::2])
            if b - a >= STILL_ROWS]


def _reversals(t: np.ndarray, angle: np.ndarray, anchors: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Extremes of the angle between two anchors, where the turn changes direction."""
    out = []
    for (t0, _), (t1, _) in zip(anchors, anchors[1:]):
        span = (t >= t0) & (t <= t1)
        seg, ts = angle[span], t[span]
        for i in (int(np.argmin(seg)), int(np.argmax(seg))):
            if 0 < i < seg.size - 1 and abs(seg[i] - STEP_DEG * round(seg[i] / STEP_DEG)) < MARK_TOLERANCE_DEG:
                out.append((float(ts[i]), float(seg[i])))
    return out


@dataclass(frozen=True)
class Turn:
    start_s: float
    nominal_deg: float
    measured_deg: float


def find_turns(t: np.ndarray, angle: np.ndarray) -> list[Turn]:
    on_marks = [(ts, a) for ts, a in _rests(t, angle)
                if abs(a - STEP_DEG * round(a / STEP_DEG)) < MARK_TOLERANCE_DEG]
    anchors = sorted(on_marks + _reversals(t, angle, on_marks))
    turns = []
    for (t0, a0), (_, a1) in zip(anchors, anchors[1:]):
        nominal = STEP_DEG * round((a1 - a0) / STEP_DEG)
        if nominal:
            turns.append(Turn(t0, nominal, a1 - a0))
    return turns


@dataclass(frozen=True)
class ScaleFit:
    turns: tuple[Turn, ...]
    scale: float            # 1 + e
    sigma_deg: float        # scatter of one turn, from the residuals
    budget: Budget          # of e

    @property
    def error(self) -> float:
        return self.scale - 1


def fit_scale(turns: list[Turn]) -> ScaleFit:
    if len(turns) < 2:
        raise ValueError("the scale fit needs at least two turns")
    n = np.array([x.nominal_deg for x in turns])
    m = np.array([x.measured_deg for x in turns])
    scale = float(m @ n / (n @ n))
    residuals = m - scale * n
    sigma = float(math.sqrt(residuals @ residuals / (n.size - 1)))
    u = sigma / math.sqrt(float(n @ n))
    budget = combine([Component("turns between marks", u, n.size - 1, "A")])
    return ScaleFit(tuple(turns), scale, sigma, budget)


def format_report(fit: ScaleFit) -> str:
    lines = [f"{len(fit.turns)} turns between marks"]
    for x in fit.turns:
        lines.append(f"  at {x.start_s:5.1f} s: nominal {x.nominal_deg:+7.0f} deg, measured {x.measured_deg:+8.1f},"
                     f" residual {x.measured_deg - fit.scale * x.nominal_deg:+5.1f}")
    b = fit.budget
    lines += [f"scatter of one turn {fit.sigma_deg:.2f} deg (putting the nose on the marks)",
              f"scale error {100 * fit.error:+.3f} % ± {100 * b.U:.3f} % (95 %, k {b.k:.2f}, dof {b.dof_eff:.0f})"]
    return "\n".join(lines)


DATASHEET_SCALE_TOLERANCE = 0.03   # MPU-6000/6050 product specification rev 3.4, gyroscope sensitivity scale factor tolerance at 25 °C


def to_dict(fit: ScaleFit, end_angle_deg: float, duration_s: float) -> dict:
    return {
        "turns": [{"start_s": x.start_s, "nominal_deg": x.nominal_deg, "measured_deg": x.measured_deg,
                   "residual_deg": x.measured_deg - fit.scale * x.nominal_deg} for x in fit.turns],
        "scale": fit.scale,
        "scale_error": fit.error,
        "sigma_deg": fit.sigma_deg,
        "budget": results.budget_dict(fit.budget),
        "datasheet_tolerance": DATASHEET_SCALE_TOLERANCE,
        "end_angle_deg": end_angle_deg,
        "duration_s": duration_s,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gyro-scale", description=__doc__.split("\n")[0])
    parser.add_argument("log", type=Path)
    parser.add_argument("--results", type=Path, default=results.RESULTS_DIR)
    args = parser.parse_args(argv)

    t, angle = yaw_angle_deg(read_car_log(args.log))
    fit = fit_scale(find_turns(t, angle))
    print(format_report(fit))
    print(f"angle at the end {angle[-1]:+.1f} deg after {t[-1]:.0f} s")
    print(f"results: {results.write('gyro', to_dict(fit, float(angle[-1]), float(t[-1])), args.results)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
