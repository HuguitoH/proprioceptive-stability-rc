"""Turning radius at full lock, measured from the circles and set against the steering map (task 3.5).

        uv run turning-radius

The car drives circles at full lock and a fixed throttle pulse (data/sessions.csv,
test "circle"). In steady turning every point of the body shares the yaw rate w,
so R = v / w is the radius of the point whose speed v is measured.

v comes from the Hall sensor on the driveshaft. The driveshaft joins both axles
with no centre differential, so both turn at the same speed. In a turn the front
axle runs on a larger circle (L / sin d) than the rear one (L / tan d), so the
tyres must slip, and the measured v belongs to a point between the two axles.
The bicycle model without slip therefore predicts an interval, not one radius:
the measured R must fall between the rear and the front radius, both from the
steering angle at that lock (results/steering.json). The map was measured at 14
bits, so a circle driven at 10 bits is predicted only if its real pulse width
(rounded down to the timer step, D28) is within 5 us of the lock: 999 us gives
996 us at 10 bits and is predicted, 1950 us gives 1934 us and is not. Where it falls is read as
an effective wheelbase L_ef = R tan d, between L and L / cos d.

Steady turning: yaw rate above 30 deg/s, its change below 5 deg/s per second and
the change of speed below 0.1 m/s per second, both on 1 s means. A circle with
less than MIN_STEADY_S of steady turning is reported but marked weak.

The difference in L_ef between the right and the left lock (14 bits) is tested
against its own uncertainty, in which the encoder and gyroscope scales cancel.

Uncertainty of R (GUM, relative): the scatter of R over 1 s blocks of steady
turning (Type A), the distance per Hall pulse and the gyroscope scale (Type B,
from results/encoder.json and results/gyro.json).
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
from analysis.car_log import read_car_log, real_pulse_width_us
from analysis.check_log import wheel_speed_mps
from analysis.uncertainty import Component, combine
from analysis.vehicle import WHEELBASE_M

SMOOTH_S = 1.0
MIN_YAW_DPS = 30.0
MAX_YAW_CHANGE = 5.0          # deg/s per second
MAX_SPEED_CHANGE = 0.1        # m/s per second
MIN_STEADY_S = 3.0
FS_HZ = 100.0
MATCH_US = 5.0                # a circle is predicted from the map only if its real pulse is this close to a lock


def steady_radius(t_s: np.ndarray, speed: np.ndarray, yaw_dps: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """R = v / w at every steady sample, and the mask of those samples."""
    k = np.ones(int(SMOOTH_S * FS_HZ)) / (SMOOTH_S * FS_HZ)
    v, w = np.convolve(speed, k, "same"), np.convolve(yaw_dps, k, "same")
    steady = ((np.abs(w) > MIN_YAW_DPS) & (np.abs(np.gradient(w, t_s)) < MAX_YAW_CHANGE)
              & (np.abs(np.gradient(v, t_s)) < MAX_SPEED_CHANGE))
    return v[steady] / np.radians(np.abs(w[steady])), steady


def block_scatter(values: np.ndarray, block: int = int(FS_HZ)) -> tuple[float, int]:
    """Standard uncertainty of the mean from 1 s blocks (consecutive samples are not independent)."""
    n = values.size // block
    if n < 2:
        return float("nan"), 0
    means = values[: n * block].reshape(n, block).mean(axis=1)
    return float(means.std(ddof=1) / math.sqrt(n)), n - 1


PATH_STEP = 5                 # keep every 5th sample (20 Hz) of the reconstructed path


def reconstruct_path(t_s: np.ndarray, speed: np.ndarray, yaw_dps: np.ndarray, steady: np.ndarray) -> dict:
    """Path seen from above, by integrating the speed along the heading from the gyroscope.

    It uses the same v and w as R, so it shows the same check as a picture, not an
    independent measurement. The centre is a least-squares circle fit (Kasa) of
    the steady stretches.
    """
    dt = np.diff(t_s, prepend=t_s[0])
    heading = np.cumsum(np.radians(yaw_dps) * dt)
    x, y = np.cumsum(speed * np.cos(heading) * dt), np.cumsum(speed * np.sin(heading) * dt)
    a = np.c_[2 * x[steady], 2 * y[steady], np.ones(int(steady.sum()))]
    (cx, cy, _), *_ = np.linalg.lstsq(a, x[steady] ** 2 + y[steady] ** 2, rcond=None)
    moving = np.flatnonzero(speed > 0.15)
    span = slice(moving[0], moving[-1] + 1, PATH_STEP) if moving.size else slice(0, 0)
    return {"x_m": [round(float(v - cx), 4) for v in x[span]], "y_m": [round(float(v - cy), 4) for v in y[span]]}


@dataclass(frozen=True)
class Circle:
    log: str
    date: str
    side: str                 # "left" or "right"
    steer_us: int
    pulse_us: int
    pwm_bits: int
    speed_mps: float
    yaw_dps: float
    steady_s: float
    radius_m: float
    radius_U: float | None
    k: float | None
    weak: bool
    path: dict | None = None  # reconstructed path, centred on the fitted centre
    u_scatter: float | None = None   # Type A standard uncertainty of R alone, for comparing circles


def measure(path: Path, row: dict, encoder_rel_u: float, gyro_rel_u: float) -> Circle:
    log = read_car_log(path)
    t = log["t_us"] / 1e6
    yaw = (log["gz"] - log["gz"][:300].mean()) / log.header.gyro_lsb_per_dps
    radius, steady = steady_radius(t, wheel_speed_mps(log), yaw)
    steady_s = steady.sum() / FS_HZ
    side = "left" if np.median(yaw[steady]) > 0 else "right"
    k = np.ones(int(FS_HZ)) / FS_HZ
    v = float(np.convolve(wheel_speed_mps(log), k, "same")[steady].mean())
    w = float(np.abs(np.convolve(yaw, k, "same")[steady]).mean())
    r = float(np.median(radius))
    u_a, dof = block_scatter(radius)
    weak = steady_s < MIN_STEADY_S or dof < 2
    if weak:
        return Circle(path.name, row["date"], side, int(row["steer_us"]), int(row["pulse_us"]), int(row["pwm_bits"]),
                      v, w, steady_s, r, None, None, True)
    b = combine([Component("scatter", u_a / r, dof, "A"), Component("encoder", encoder_rel_u),
                 Component("gyroscope", gyro_rel_u)])
    track = reconstruct_path(t, wheel_speed_mps(log), yaw, steady)
    return Circle(path.name, row["date"], side, int(row["steer_us"]), int(row["pulse_us"]), int(row["pwm_bits"]),
                  v, w, steady_s, r, b.U * r, b.k, False, track, u_a)


@dataclass(frozen=True)
class Prediction:
    delta_deg: float
    rear_m: float
    rear_U: float
    front_m: float
    front_U: float


def predict(lock: dict) -> Prediction:
    """Rear and front radius of the bicycle model at a lock, with the uncertainty of the steering angle."""
    d = math.radians(lock["delta_deg"])
    rear = WHEELBASE_M / math.tan(d)
    u_delta = (lock["radius_U"] / lock["k"]) / (WHEELBASE_M / math.sin(d) ** 2)   # back from the rear radius
    front = WHEELBASE_M / math.sin(d)
    u_front = WHEELBASE_M * math.cos(d) / math.sin(d) ** 2 * u_delta
    return Prediction(lock["delta_deg"], rear, lock["radius_U"], front, lock["k"] * u_front)


def effective_wheelbase(circle: Circle, pred: Prediction) -> tuple[float, float | None]:
    d = math.radians(pred.delta_deg)
    l_ef = circle.radius_m * math.tan(d)
    if circle.radius_U is None:
        return l_ef, None
    u_r = circle.radius_U / circle.k
    u_d = (pred.rear_U / 2) / (WHEELBASE_M / math.sin(d) ** 2)
    u = math.hypot(math.tan(d) * u_r, circle.radius_m / math.cos(d) ** 2 * u_d)
    return l_ef, 2 * u


def side_difference(a: dict, b: dict) -> dict:
    """Difference in effective wheelbase between two circles, and whether it is significant.

    The encoder and gyroscope scales are common to both circles and cancel in the
    difference, so only the scatter of each R and the steering angle of each lock
    (measured separately) enter its uncertainty.
    """
    def u_lef(c):
        p = c["prediction"]
        d = math.radians(p["delta_deg"])
        u_d = (p["rear_U"] / 2) / (WHEELBASE_M / math.sin(d) ** 2)
        return math.hypot(math.tan(d) * c["u_scatter"], c["radius_m"] / math.cos(d) ** 2 * u_d)

    diff = a["l_ef_m"] - b["l_ef_m"]
    U = 2 * math.hypot(u_lef(a), u_lef(b))
    return {"between": [a["log"], b["log"]], "difference_m": diff, "U": U, "significant": abs(diff) > U}


def analyse(sessions: Path, raw: Path, res: Path) -> dict:
    enc_u = results.read("encoder", res)["relative_budget"]["u_c"]
    gyro_u = results.read("gyro", res)["budget"]["u_c"]
    steering = results.read("steering", res)
    locks = {x["pulse_us"]: x for x in steering["locks"]}
    with sessions.open(newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["test"] == "circle" and r["valid"] != "no"]
    out = []
    for row in rows:
        c = measure(raw / row["log"], row, enc_u, gyro_u)
        entry = {**vars(c), "prediction": None, "inside": None, "l_ef_m": None, "l_ef_U": None}
        # the map was measured at 14 bits: a circle is predicted only where its real pulse width
        # (rounded down to the timer step, D28) matches the real width of a lock of the map
        real = real_pulse_width_us(c.steer_us, c.pwm_bits)
        match = [lk for lk in locks if abs(real_pulse_width_us(lk, 14) - real) <= MATCH_US]
        entry["real_steer_us"] = real
        if match:
            p = predict(locks[match[0]])
            l_ef, l_u = effective_wheelbase(c, p)
            entry.update(prediction=vars(p), inside=bool(p.rear_m - p.rear_U <= c.radius_m <= p.front_m + p.front_U),
                         l_ef_m=l_ef, l_ef_U=l_u)
        out.append(entry)
    main_pair = [c for c in out if c["pwm_bits"] == 14 and c["prediction"] and not c["weak"]]
    sides = {c["side"]: c for c in main_pair}
    comparison = side_difference(sides["right"], sides["left"]) if {"left", "right"} <= sides.keys() else None
    return {"wheelbase_m": WHEELBASE_M, "min_steady_s": MIN_STEADY_S, "circles": out, "right_minus_left": comparison,
            "relative_u": {"encoder": enc_u, "gyroscope": gyro_u}}


def format_report(r: dict) -> str:
    lines = []
    d = r.get("right_minus_left")
    for c in r["circles"]:
        head = f"{c['date']} {c['side']:5s} lock ({c['steer_us']} us, {c['pwm_bits']} bit): "
        if c["weak"]:
            lines.append(head + f"R = {c['radius_m']:.3f} m, only {c['steady_s']:.1f} s steady (weak)")
            continue
        line = head + (f"R = {c['radius_m']:.3f} ± {c['radius_U']:.3f} m (95 %), v {c['speed_mps']:.2f} m/s, "
                       f"{c['steady_s']:.0f} s steady")
        p = c["prediction"]
        if p:
            line += (f"\n    predicted between {p['rear_m']:.3f} (rear axle) and {p['front_m']:.3f} m (front axle): "
                     f"{'inside' if c['inside'] else 'OUTSIDE'}, L_ef = {c['l_ef_m']:.3f} ± {c['l_ef_U']:.3f} m")
        lines.append(line)
    if d:
        lines.append(f"right minus left (14 bit): L_ef differs by {1000 * d['difference_m']:.1f} ± {1000 * d['U']:.1f} mm "
                     f"(95 %), {'significant' if d['significant'] else 'not significant'}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="turning-radius", description=__doc__.split("\n")[0])
    parser.add_argument("--sessions", type=Path, default=Path("data/sessions.csv"))
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--results", type=Path, default=results.RESULTS_DIR)
    args = parser.parse_args(argv)

    r = analyse(args.sessions, args.raw, args.results)
    print(format_report(r))
    print(f"results: {results.write('turning_radius', r, args.results)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
