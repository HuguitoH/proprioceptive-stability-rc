"""Distance per Hall pulse from runs where the car was pushed by hand (task 3.1).

        uv run encoder-calibration data/raw/2026-12-16_room/encoder/log_000*.csv

The car is pushed in a straight line from one tape mark to another, the same
point of the car (its nose) on both marks. The model is

        m = L / N

with L the distance between the marks and N the pulses counted. Its uncertainty
budget, in relative terms (u(m)/m)^2 = (u(L)/L)^2 + (u(N)/N)^2, holds:

- Repeatability of N (Type A). It already contains where the magnets happened to
  be at the start and the end of each run, so that is not added again.
- The tape (Type B), from the tolerance of a class II tape.
- Placing the nose on each mark (Type B), judged by eye, at both ends.
- A path that is not straight (Type B, one-sided). Steering corrections make the
  wheels travel further than L, never less, so N is biased upwards. The middle
  of the bias is corrected and the rest kept as uncertainty.

The Hall sensor counts pulses whichever way the shaft turns. A run where the car
stopped and was put straight again may have rolled back, which adds pulses that
are not distance. Such runs are found from gaps in the pulse train and reported,
and the result is also given without them as a check.
"""
from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from analysis.car_log import read_car_log
from analysis.uncertainty import Budget, Component, combine, one_sided, rectangular, type_a
from analysis.vehicle import HALL_PULSES_PER_WHEEL_TURN

DISTANCE_M = 10.10              # between the two tape marks, nose to nose
PAUSE_S = 0.8                   # no pulse for this long while pushing at 0.3 m/s means it stopped
NOSE_ON_MARK_M = 0.005          # judged half-width of placing the nose on a mark by eye
MAX_HEADING_DEG = 5.0           # judged largest mean heading error while pushing


def tape_tolerance_m(length_m: float) -> float:
    """Class II tape (EN ISO 8442 / OIML R 35): ±(0.3 mm + 0.2 mm per metre)."""
    return (0.3 + 0.2 * length_m) / 1000


@dataclass(frozen=True)
class PushRun:
    name: str
    pulses: int
    moving_s: float
    pauses_s: tuple[float, ...]   # time from the first pulse at which each pause started

    @property
    def stopped(self) -> bool:
        return bool(self.pauses_s)


def find_pauses(t_us: np.ndarray, pulses: np.ndarray, pause_s: float = PAUSE_S) -> tuple[float, ...]:
    """Start of every gap longer than pause_s between two pulses, from the first pulse."""
    changes = np.flatnonzero(np.diff(pulses)) + 1
    if changes.size < 2:
        return ()
    times = t_us[changes] / 1e6
    gaps = np.diff(times)
    return tuple(round(float(times[i] - times[0]), 2) for i in np.flatnonzero(gaps > pause_s))


def read_push_run(path: Path | str) -> PushRun:
    log = read_car_log(path)
    t_us, pulses = log["t_us"], log["hall_pulses"]
    changes = np.flatnonzero(np.diff(pulses)) + 1
    moving_s = float((t_us[changes[-1]] - t_us[changes[0]]) / 1e6) if changes.size > 1 else 0.0
    return PushRun(Path(path).name, int(pulses[-1]), moving_s, find_pauses(t_us, pulses))


@dataclass(frozen=True)
class Calibration:
    runs: tuple[PushRun, ...]
    distance_m: float
    metres_per_pulse: float
    relative: Budget              # budget of u(m)/m
    path_correction: float        # relative correction applied for the curved path

    @property
    def U(self) -> float:
        return self.relative.U * self.metres_per_pulse

    @property
    def wheel_diameter_m(self) -> float:
        return HALL_PULSES_PER_WHEEL_TURN * self.metres_per_pulse / math.pi


def calibrate(runs: list[PushRun], distance_m: float = DISTANCE_M,
              nose_on_mark_m: float = NOSE_ON_MARK_M,
              max_heading_deg: float = MAX_HEADING_DEG) -> Calibration:
    counts = [r.pulses for r in runs]
    mean_n = float(np.mean(counts))
    a = type_a(counts, "pulse count repeatability")
    excess = 1 / math.cos(math.radians(max_heading_deg)) - 1   # path L / cos(heading) against L
    correction, path = one_sided(excess, "path not straight")
    components = [
        Component(a.name, a.u / mean_n, a.dof, "A"),
        Component("tape tolerance", rectangular(tape_tolerance_m(distance_m), "").u / distance_m),
        # two marks, each judged independently
        Component("nose on the marks", math.sqrt(2) * rectangular(nose_on_mark_m, "").u / distance_m),
        path,
    ]
    metres = distance_m * (1 + correction) / mean_n
    return Calibration(tuple(runs), distance_m, metres, combine(components), correction)


def format_report(cal: Calibration) -> str:
    lines = [f"distance {cal.distance_m:.2f} m, {len(cal.runs)} runs"]
    for r in cal.runs:
        flag = f"  stopped at {', '.join(f'{p:.1f}' for p in r.pauses_s)} s" if r.stopped else ""
        lines.append(f"  {r.name}: {r.pulses} pulses in {r.moving_s:.1f} s"
                     f" ({cal.distance_m / r.moving_s:.2f} m/s){flag}")
    lines.append("budget (relative standard uncertainty)")
    for c in cal.relative.components:
        dof = "inf" if math.isinf(c.dof) else f"{c.dof:g}"
        lines.append(f"  {c.kind}  {c.name:28s} {100 * c.u:6.3f} %   dof {dof}")
    b = cal.relative
    lines += [f"  combined {100 * b.u_c:.3f} %, effective dof {b.dof_eff:.1f}, k {b.k:.2f},"
              f" expanded {100 * b.U:.2f} %",
              f"path correction +{100 * cal.path_correction:.2f} %",
              f"result: {cal.metres_per_pulse:.5f} ± {cal.U:.5f} m per pulse (95 %)",
              f"implied wheel diameter: {100 * cal.wheel_diameter_m:.2f} cm"]
    return "\n".join(lines)


def plot(cal: Calibration, check: Calibration | None, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6, 3.6), layout="constrained")
    per_run = [cal.distance_m * (1 + cal.path_correction) / r.pulses * 1000 for r in cal.runs]
    x = np.arange(1, len(cal.runs) + 1)
    m, U = cal.metres_per_pulse * 1000, cal.U * 1000
    ax.axhspan(m - U, m + U, color="#4C72B0", alpha=0.15, lw=0, label=f"all runs, ±U (k = {cal.relative.k:.2f})")
    ax.axhline(m, color="#4C72B0", lw=1.5)
    for xi, yi, r in zip(x, per_run, cal.runs):
        ax.plot(xi, yi, "o", ms=7, color="#4C72B0", mfc="white" if r.stopped else "#4C72B0")
    if check is not None:
        ax.axhline(check.metres_per_pulse * 1000, color="#DD8452", lw=1.2, ls="--",
                   label="without the run that stopped")
    ax.set_xticks(x, [r.name.removesuffix(".csv") for r in cal.runs])
    ax.set_ylabel("distance per Hall pulse (mm)")
    ax.set_title(f"Encoder: {m:.2f} ± {U:.2f} mm per pulse (95 %)")
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    ax.text(0.01, 0.02, "hollow: stopped and put straight during the run", transform=ax.transAxes, fontsize=7)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="encoder-calibration", description=__doc__.split("\n")[0])
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--distance", type=float, default=DISTANCE_M, help="metres between the marks")
    parser.add_argument("--figure", type=Path, default=Path("docs/figures/encoder/encoder_calibration.png"))
    args = parser.parse_args(argv)

    runs = [read_push_run(p) for p in args.logs]
    cal = calibrate(runs, args.distance)
    print(format_report(cal))
    clean = [r for r in runs if not r.stopped]
    check = None
    if len(clean) < len(runs) and len(clean) >= 2:
        check = calibrate(clean, args.distance)
        print(f"check without the runs that stopped ({len(clean)} runs): "
              f"{check.metres_per_pulse:.5f} ± {check.U:.5f} m per pulse (k {check.relative.k:.2f})")
    plot(cal, check, args.figure)
    print(f"figure: {args.figure}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
