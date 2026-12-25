"""Steering map: wheel angle against the servo pulse, with its hysteresis (task 3.4).

        uv run steering-map

Data: `data/steering/angles_14bit.csv`, measured from photos of a pointer fixed to
each front wheel (17 Dec, wheels in the air, 14-bit PWM). The servo was swept
from 999 to 1950 us ("fromleft", the rising branch) and back from 1950 to 999 us
("fromright", the falling branch). Positive angles steer left.

What it computes, for each wheel:
- the centre curve, the mean of the two branches at each pulse
- the hysteresis, rising minus falling: how far the wheel is from where it would
  be if it had come from the other side
- a straight line through the centre curve between 1100 and 1800 us, away from
  the locks: the gain in degrees per microsecond and the pulse of zero angle

The two locks are reached by both branches pushing the same way (999 starts the
rising branch and ends the falling one, after a push to the left in both cases;
1950 likewise to the right), so the hysteresis there is near zero by the way the
sweep was made, not because the play disappears.

For the car, the bicycle model uses the mean of the two wheels. At each lock it
predicts the turning radius R = L / tan(delta), with L the wheelbase. Its
uncertainty combines the repeatability of one angle from a photo (Type A, from
repeated photos at the centre on 12 Dec) and the wheelbase (Type B, ±5 mm from
the ruler), propagated through R.

The pulse that steers straight on average follows from the bicycle map. It is
checked against the steering the driver actually used to keep the car straight
in the room runs of 18 Dec (median command while the throttle pulse was held).

The 10-bit sweep of 12 Dec (`angles_10bit.csv`) holds repeated photos at the
centre with the stock servo and a rusty bellcrank, after oiling it, and with
the new servo (D23). Their spread gives the hysteresis before and after.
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
from analysis.uncertainty import Component, combine, coverage_factor
from analysis.vehicle import WHEELBASE_M

SWEEP_14 = Path("data/steering/angles_14bit.csv")
SWEEP_10 = Path("data/steering/angles_10bit.csv")
LINEAR_US = (1100, 1800)
CENTRE_US = 1509
WHEELBASE_HALF_RANGE_M = 0.005
RISING, FALLING = "fromleft", "fromright"
HISTORY = {"c": "stock servo, rusty bellcrank", "o": "stock servo, bellcrank oiled", "n": "new servo"}


@dataclass(frozen=True)
class Reading:
    wheel: str
    trial: str
    pulse_us: int
    branch: str
    angle_deg: float


def _degenerate(row: dict) -> bool:
    """A row whose reference or pointer line has no length: the photo was not clicked."""
    ref = (row["ref_x1"], row["ref_y1"]) == (row["ref_x2"], row["ref_y2"])
    ptr = (row["ptr_x1"], row["ptr_y1"]) == (row["ptr_x2"], row["ptr_y2"])
    return ref or ptr


def read_sweep(path: Path) -> list[Reading]:
    """Readings of a sweep table, without unclicked rows, the last row kept when a photo was measured twice."""
    with path.open(newline="") as f:
        rows = [r for r in csv.DictReader(f) if not _degenerate(r)]
    latest = {r["photo"]: r for r in rows}
    return [Reading(r["wheel"], r["trial"], int(r["pulse_us"]), r["label"], float(r["angle_deg"]))
            for r in latest.values()]


@dataclass(frozen=True)
class WheelMap:
    wheel: str
    pulses: tuple[int, ...]
    rising: tuple[float, ...]
    falling: tuple[float, ...]
    gain_deg_per_us: float
    zero_us: float

    @property
    def centre(self) -> np.ndarray:
        return (np.array(self.rising) + np.array(self.falling)) / 2

    @property
    def hysteresis(self) -> np.ndarray:
        return np.array(self.rising) - np.array(self.falling)

    def at(self, pulse_us: int) -> tuple[float, float]:
        """Centre angle and hysteresis at one pulse of the sweep."""
        i = self.pulses.index(pulse_us)
        return float(self.centre[i]), float(self.hysteresis[i])


def wheel_map(readings: list[Reading], wheel: str) -> WheelMap:
    by = {(r.pulse_us, r.branch): r.angle_deg for r in readings if r.wheel == wheel}
    pulses = sorted({p for p, b in by if (p, RISING) in by and (p, FALLING) in by})
    rising = [by[(p, RISING)] for p in pulses]
    falling = [by[(p, FALLING)] for p in pulses]
    centre = (np.array(rising) + np.array(falling)) / 2
    keep = [(p, c) for p, c in zip(pulses, centre) if LINEAR_US[0] <= p <= LINEAR_US[1]]
    if len(keep) < 3:
        raise ValueError(f"{wheel} wheel: the linear fit needs at least three pulses between {LINEAR_US} us")
    x, y = np.array(keep).T
    slope, intercept = np.polyfit(x, y, 1)
    return WheelMap(wheel, tuple(pulses), tuple(rising), tuple(falling), float(slope), float(-intercept / slope))


def photo_repeatability(readings: list[Reading]) -> tuple[float, int]:
    """Pooled standard deviation of repeated photos at the same pulse, wheel, branch and hardware state."""
    groups: dict[tuple, list[float]] = {}
    for r in readings:
        if r.trial[0] in HISTORY:
            groups.setdefault((r.wheel, r.trial[0], r.branch, r.pulse_us), []).append(r.angle_deg)
    groups = {k: v for k, v in groups.items() if len(v) > 1}
    if not groups:
        raise ValueError("no repeated photos to estimate the repeatability")
    ss = sum(((np.array(v) - np.mean(v)) ** 2).sum() for v in groups.values())
    dof = sum(len(v) - 1 for v in groups.values())
    return float(math.sqrt(ss / dof)), dof


def history(readings: list[Reading]) -> list[dict]:
    """Centre hysteresis for each hardware state of 12 Dec: mean of the rising photos minus mean of the falling ones."""
    out = []
    for wheel in ("right", "left"):
        for state, name in HISTORY.items():
            up = [r.angle_deg for r in readings if r.wheel == wheel and r.trial[0] == state and r.branch == "up"]
            down = [r.angle_deg for r in readings if r.wheel == wheel and r.trial[0] == state and r.branch == "down"]
            if up and down:
                out.append({"wheel": wheel, "state": name, "hysteresis_deg": float(np.mean(up) - np.mean(down)),
                            "photos": len(up) + len(down)})
    return out


def straight_ahead_us(maps: dict[str, "WheelMap"]) -> float:
    """Pulse where the mean of the two wheels' centre curves crosses zero, between the linear limits."""
    p = np.arange(LINEAR_US[0], LINEAR_US[1] + 1, 1.0)
    mean = np.mean([np.interp(p, m.pulses, m.centre) for m in maps.values()], axis=0)
    crossing = np.flatnonzero(np.diff(np.sign(mean)))
    if crossing.size == 0:
        raise ValueError("the mean steering angle does not cross zero between the linear limits")
    i = int(crossing[0])
    return float(p[i] - mean[i] * (p[i + 1] - p[i]) / (mean[i + 1] - mean[i]))


def driving_trim_us(sessions: Path, raw: Path) -> tuple[float, int] | None:
    """Median steering command over the room speed runs of 18 Dec, or None when the raw logs are not here."""
    from analysis.car_log import read_car_log
    from analysis.check_log import find_runs

    with sessions.open(newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["session"] == "room_14bit" and r["test"] == "speed run"
                and r["valid"] != "no"]
    medians = []
    for r in rows:
        if not (raw / r["log"]).exists():
            return None
        log = read_car_log(raw / r["log"])
        run = find_runs(log)[0]
        medians.append(float(np.median(log["steer_cmd_us"][run.start:run.release])))
    return (float(np.median(medians)), len(medians)) if medians else None


@dataclass(frozen=True)
class LockRadius:
    side: str
    pulse_us: int
    delta_deg: float          # mean of the two wheels, both branches
    radius_m: float
    radius_U: float
    k: float


def lock_radius(maps: dict[str, WheelMap], pulse_us: int, side: str, u_photo: float, dof_photo: int) -> LockRadius:
    angles = [maps[w].at(pulse_us)[0] for w in maps]
    delta = abs(float(np.mean(angles)))
    # the mean of two wheels, each the mean of two photos: four photos
    u_delta = math.radians(u_photo / math.sqrt(4))
    t = math.tan(math.radians(delta))
    radius = WHEELBASE_M / t
    sens_delta = WHEELBASE_M / math.sin(math.radians(delta)) ** 2      # |dR/d delta|
    budget = combine([Component("wheel angle", sens_delta * u_delta, dof_photo, "A"),
                      Component("wheelbase", (WHEELBASE_HALF_RANGE_M / math.sqrt(3)) / t)])
    return LockRadius(side, pulse_us, delta, radius, budget.U, budget.k)


def analyse(sweep14: Path, sweep10: Path, sessions: Path | None = None, raw: Path | None = None) -> dict:
    readings = read_sweep(sweep14)
    maps = {w: wheel_map(readings, w) for w in ("right", "left")}
    old = read_sweep(sweep10)
    u_photo, dof_photo = photo_repeatability(old)
    locks = [lock_radius(maps, min(maps["right"].pulses), "left", u_photo, dof_photo),
             lock_radius(maps, max(maps["right"].pulses), "right", u_photo, dof_photo)]
    trim = driving_trim_us(sessions, raw) if sessions and raw else None
    return {
        "linear_us": LINEAR_US,
        "straight_ahead_us": straight_ahead_us(maps),
        "driving_trim_us": None if trim is None else {"median_us": trim[0], "runs": trim[1]},
        "photo_repeatability_deg": u_photo, "photo_repeatability_dof": dof_photo,
        "photo_repeatability_U": coverage_factor(dof_photo) * u_photo,
        "wheels": {w: {"pulses": list(m.pulses), "rising": list(m.rising), "falling": list(m.falling),
                       "centre": [float(v) for v in m.centre], "hysteresis": [float(v) for v in m.hysteresis],
                       "gain_deg_per_us": m.gain_deg_per_us, "zero_us": m.zero_us,
                       "centre_hysteresis_deg": m.at(CENTRE_US)[1],
                       "max_hysteresis_deg": float(m.hysteresis.max())} for w, m in maps.items()},
        "locks": [vars(x) for x in locks],
        "wheelbase_m": WHEELBASE_M,
        "history": history(old),
    }


def format_report(r: dict) -> str:
    lines = [f"angle of one photo repeats within {r['photo_repeatability_deg']:.2f} deg "
             f"(standard deviation, {r['photo_repeatability_dof']} dof)"]
    for w, m in r["wheels"].items():
        lines.append(f"{w} wheel: {1000 * m['gain_deg_per_us']:.1f} deg per 1000 us between {r['linear_us'][0]} and "
                     f"{r['linear_us'][1]} us, zero angle at {m['zero_us']:.0f} us, hysteresis {m['centre_hysteresis_deg']:.1f}"
                     f" deg at {CENTRE_US} us (largest {m['max_hysteresis_deg']:.1f})")
    lines.append(f"straight ahead predicted at {r['straight_ahead_us']:.0f} us (mean of both wheels)")
    if r["driving_trim_us"]:
        d = r["driving_trim_us"]
        lines.append(f"  the driver held {d['median_us']:.0f} us to go straight in {d['runs']} room runs")
    for x in r["locks"]:
        lines.append(f"{x['side']} lock ({x['pulse_us']} us): bicycle angle {x['delta_deg']:.1f} deg, "
                     f"R = {x['radius_m']:.3f} ± {x['radius_U']:.3f} m (95 %, k {x['k']:.2f})")
    lines.append("centre hysteresis on 12 Dec:")
    for h in r["history"]:
        lines.append(f"  {h['wheel']:5s} {h['state']:30s} {h['hysteresis_deg']:5.1f} deg ({h['photos']} photos)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="steering-map", description=__doc__.split("\n")[0])
    parser.add_argument("--sweep", type=Path, default=SWEEP_14)
    parser.add_argument("--history", type=Path, default=SWEEP_10)
    parser.add_argument("--sessions", type=Path, default=Path("data/sessions.csv"))
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--results", type=Path, default=results.RESULTS_DIR)
    args = parser.parse_args(argv)

    r = analyse(args.sweep, args.history, args.sessions, args.raw)
    print(format_report(r))
    print(f"results: {results.write('steering', r, args.results)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
