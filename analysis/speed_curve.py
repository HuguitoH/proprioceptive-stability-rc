"""Steady speed against the throttle pulse, from the fixed-pulse runs (task 3.5).

        uv run speed-curve

The runs are taken from data/sessions.csv (session room_14bit, test "speed run").
Each run holds one throttle pulse until the car nears the end of the room. Its
speed is the mean wheel speed over the last 0.25 s before release. A run whose
speed over that window is more than 3 % above the mean of the same window 0.5 s
earlier (the rule of check-log) was still accelerating at release: it only gives a lower
bound on its steady speed and stays out of the mean and the fit. A run that
slows down or wavers is not a bound, so it stays in.

The exploration (notebooks/eda_speed_curve.ipynb) found three zones, which this
script takes as given:
- dead: below 1565 us the car does not start by itself
- transition: 1565 to 1575 us, the speed depends on the power-up of the ESC and
  repeats poorly
- linear: 1580 to 1600 us, repeatable, fitted with v = a (p - p0)

Uncertainty of the speed at each pulse (GUM), relative:
- repeatability of the runs (Type A)
- the distance per Hall pulse, from results/encoder.json (Type B)
- the traction battery, which fell over the session while the pulses rose, so
  the speed of a brushed motor varies with it (Type B, rectangular over the
  half-range of the battery voltage across the runs)

Every settled run enters, including the first after each flash, which is faster
near the dead zone. No rule to leave it out existed before the measurements.
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from analysis import results
from analysis.car_log import read_car_log
from analysis.check_log import (STEADY_GAP_US, STEADY_TOLERANCE, STEADY_WINDOW_US, find_runs, summarise_run,
                                wheel_speed_mps)
from analysis.uncertainty import Component, combine, coverage_factor

SESSION = "room_14bit"
TEST = "speed run"
TRACE_STEP_US = 50_000                 # speed traces kept in the results for the figures
SPEED_WINDOW_US = STEADY_WINDOW_US     # the rule of check-log, so the repository has one meaning of steady
TRANSITION_ZONE_US = (1565, 1575)
LINEAR_ZONE_US = (1580, 1600)


@dataclass(frozen=True)
class SpeedRun:
    log: str
    pulse_us: int
    order: int                 # 1 for the first run after flashing that pulse
    held_s: float
    speed_mps: float           # mean over the last SPEED_WINDOW_US before release
    accelerating: bool         # still speeding up at release: speed_mps is a lower bound
    battery_v: float           # traction battery, mean while the pulse was held
    trace_s: tuple[float, ...] = ()       # time since the pulse was applied, every TRACE_STEP_US
    trace_mps: tuple[float, ...] = ()     # wheel speed at those times


def window_mean(t: np.ndarray, speed: np.ndarray, end_row: int, end_offset_us: int = 0) -> float:
    end = t[end_row] - end_offset_us
    window = (t > end - SPEED_WINDOW_US) & (t <= end)
    return float(speed[window].mean())


def run_speed(log, run, speed: np.ndarray) -> tuple[float, bool]:
    """Mean speed over the last window before release, and whether it was still rising."""
    t = log["t_us"]
    late = window_mean(t, speed, run.release)
    early = window_mean(t, speed, run.release, STEADY_GAP_US)
    return late, late > early * (1 + STEADY_TOLERANCE)


def read_runs(sessions: Path, raw: Path) -> list[SpeedRun]:
    with sessions.open(newline="") as f:
        rows = [r for r in csv.DictReader(f)
                if r["session"] == SESSION and r["test"] == TEST and r["valid"] in ("yes", "partial")]
    out, seen = [], {}
    for r in rows:
        log = read_car_log(raw / r["log"])
        speed = wheel_speed_mps(log)
        run = find_runs(log)[0]
        summary = summarise_run(log, run, speed)
        battery = log["battery_mv"][run.start:run.release] * (log.header.divider_factor or 1.0) / 1000
        seen[run.pulse_us] = seen.get(run.pulse_us, 0) + 1
        v, rising = run_speed(log, run, speed)
        t = log["t_us"][run.start:run.release + 1]
        keep = np.searchsorted(t, np.arange(t[0], t[-1], TRACE_STEP_US))
        out.append(SpeedRun(Path(r["log"]).name, run.pulse_us, seen[run.pulse_us], summary.held_s,
                            v, rising, float(battery.mean()),
                            tuple(round(float((t[i] - t[0]) / 1e6), 3) for i in keep),
                            tuple(round(float(speed[run.start + i]), 3) for i in keep)))
    return out


def zone(pulse_us: int) -> str:
    if pulse_us < TRANSITION_ZONE_US[0]:
        return "dead"
    if pulse_us <= TRANSITION_ZONE_US[1]:
        return "transition"
    if pulse_us <= LINEAR_ZONE_US[1]:
        return "linear"
    return "above"


@dataclass(frozen=True)
class PulseResult:
    pulse_us: int
    zone: str
    n: int
    mean_mps: float
    U_mps: float | None        # None when a run was not steady: the mean is then a lower bound
    k: float | None
    lower_bound: bool
    excluded: int              # runs still accelerating, left out of the mean


def per_pulse(runs: list[SpeedRun], encoder_rel_u: float, battery_rel_u: float) -> list[PulseResult]:
    out = []
    for p in sorted({r.pulse_us for r in runs}):
        group = [r for r in runs if r.pulse_us == p]
        settled = np.array([r.speed_mps for r in group if not r.accelerating])
        rising = len(group) - settled.size
        if settled.size < 2:
            bound = max(r.speed_mps for r in group)
            out.append(PulseResult(p, zone(p), len(group), bound, None, None, True, rising))
            continue
        a = settled.std(ddof=1) / math.sqrt(settled.size) / settled.mean()
        b = combine([Component("runs", a, settled.size - 1, "A"), Component("encoder", encoder_rel_u),
                     Component("battery", battery_rel_u)])
        out.append(PulseResult(p, zone(p), settled.size, float(settled.mean()), b.U * float(settled.mean()),
                               b.k, False, rising))
    return out


@dataclass(frozen=True)
class LinearFit:
    slope: float               # m/s per us
    slope_U: float
    p0_us: float               # pulse where the line reaches zero speed
    p0_U: float
    dof: int
    k: float


def fit_linear(runs: list[SpeedRun], encoder_rel_u: float, battery_rel_u: float) -> LinearFit:
    """Least squares on every steady run of the linear zone.

    The slope carries the scatter of the runs (Type A) plus the encoder and the
    battery, which scale every speed together (Type B). The zero-speed pulse p0
    depends only on the scatter, since a common scale moves no zero crossing.
    """
    pts = [(r.pulse_us, r.speed_mps) for r in runs if zone(r.pulse_us) == "linear" and not r.accelerating]
    if len(pts) < 3:
        raise ValueError("the linear fit needs at least three steady runs in the linear zone")
    x, y = np.array(pts, dtype=float).T
    (a, b), cov = np.polyfit(x, y, 1, cov="unscaled")
    resid = y - (a * x + b)
    dof = x.size - 2
    s2 = float(resid @ resid / dof)
    cov = cov * s2
    p0 = -b / a
    grad = np.array([b / a ** 2, -1 / a])          # d p0 / d (a, b)
    u_p0 = math.sqrt(float(grad @ cov @ grad))
    u_a_rel = math.sqrt(cov[0, 0]) / abs(a)
    budget = combine([Component("runs", u_a_rel, dof, "A"), Component("encoder", encoder_rel_u),
                      Component("battery", battery_rel_u)])
    return LinearFit(float(a), budget.U * abs(a), float(p0), coverage_factor(dof) * u_p0, dof, budget.k)


def battery_rel_u(runs: list[SpeedRun]) -> float:
    v = np.array([r.battery_v for r in runs])
    half_range = (v.max() - v.min()) / (v.max() + v.min())
    return half_range / math.sqrt(3)


def to_dict(runs, pulses, fit, enc_u, bat_u) -> dict:
    return {
        "speed_window_s": SPEED_WINDOW_US / 1e6,
        "steady_tolerance": STEADY_TOLERANCE,
        "zones_us": {"transition": TRANSITION_ZONE_US, "linear": LINEAR_ZONE_US},
        "relative_u": {"encoder": enc_u, "battery": bat_u},
        "runs": [vars(r) for r in runs],
        "pulses": [vars(p) for p in pulses],
        "fit": vars(fit),
    }


def format_report(runs, pulses, fit) -> str:
    lines = [f"{len(runs)} runs"]
    for p in pulses:
        if p.lower_bound:
            lines.append(f"  {p.pulse_us} us ({p.zone}): v >= {p.mean_mps:.2f} m/s, still accelerating ({p.n} runs)")
        else:
            note = f", {p.excluded} still accelerating left out" if p.excluded else ""
            lines.append(f"  {p.pulse_us} us ({p.zone}): {p.mean_mps:.2f} ± {p.U_mps:.2f} m/s "
                         f"(95 %, k {p.k:.2f}, {p.n} runs{note})")
    lines.append(f"linear zone: v = a (p - p0), a = {1000 * fit.slope:.1f} ± {1000 * fit.slope_U:.1f} mm/s per us, "
                 f"p0 = {fit.p0_us:.1f} ± {fit.p0_U:.1f} us (95 %, {fit.dof} dof)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="speed-curve", description=__doc__.split("\n")[0])
    parser.add_argument("--sessions", type=Path, default=Path("data/sessions.csv"))
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--results", type=Path, default=results.RESULTS_DIR)
    args = parser.parse_args(argv)

    enc_u = results.read("encoder", args.results)["relative_budget"]["u_c"]
    runs = read_runs(args.sessions, args.raw)
    bat_u = battery_rel_u(runs)
    pulses = per_pulse(runs, enc_u, bat_u)
    fit = fit_linear(runs, enc_u, bat_u)
    print(format_report(runs, pulses, fit))
    print(f"results: {results.write('speed_curve', to_dict(runs, pulses, fit, enc_u, bat_u), args.results)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
