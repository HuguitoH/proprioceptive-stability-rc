"""Allan deviation of the gyroscope from a static imu_logger capture (task 3.2).

        uv run allan-deviation data/raw/2026-12-11_imu_allan/night1.csv

The input is the clean CSV written by check-imu-log --extract. Raw counts are kept
in the data and converted here, so a wrong scale is fixed by editing code, not data.

Reading the plot: a slope of -1/2 is white noise, and its value at tau = 1 s is the
angle random walk. The flat bottom is the bias instability (minimum / 0.664). A rise
on the right is the bias drifting, often with temperature.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

GYRO_LSB_PER_DPS = 65.5          # +-500 deg/s range, MPU6050 datasheet
SAMPLE_PERIOD_S = 0.01           # imu_logger samples at the control rate
BIAS_INSTABILITY_FACTOR = 0.664  # flat-region Allan deviation = 0.664 x bias instability (IEEE 952)
CLUSTERS_PER_DECADE = 20
MIN_CLUSTERS = 9                 # fewer independent clusters than this gives a very loose estimate
GYRO_AXES = ("gx", "gy", "gz")

DEFAULT_FIGURE = Path("docs/figures/allan/allan_gyro.png")


@dataclass(frozen=True)
class NoiseParameters:
    angle_random_walk_deg_per_sqrt_h: float   # sigma at tau = 1 s, x 60
    bias_instability_deg_per_h: float         # minimum sigma / 0.664, x 3600
    tau_at_minimum_s: float


# pure logic
def cluster_sizes(samples: int) -> np.ndarray:
    """Cluster sizes in samples, log-spaced, keeping at least MIN_CLUSTERS clusters."""
    largest = samples // MIN_CLUSTERS
    sizes = np.unique(np.logspace(0, np.log10(largest), CLUSTERS_PER_DECADE * int(np.log10(largest) + 1)).astype(int))
    return sizes[sizes >= 1]


def allan_deviation(rate: np.ndarray, sample_period_s: float) -> tuple[np.ndarray, np.ndarray]:
    """Overlapping Allan deviation of a rate signal.

    Works on the integrated angle, so every cluster average is a difference of two
    cumulative sums: sigma^2(tau) = mean((theta[k+2m] - 2 theta[k+m] + theta[k])^2) / (2 tau^2).
    """
    theta = np.concatenate(([0.0], np.cumsum(rate) * sample_period_s))
    sizes = cluster_sizes(len(rate))
    taus = sizes * sample_period_s
    deviations = np.empty(len(sizes))
    for i, m in enumerate(sizes):
        second_difference = theta[2 * m :] - 2 * theta[m:-m] + theta[: -2 * m]
        deviations[i] = np.sqrt(np.mean(second_difference**2) / (2 * taus[i] ** 2))
    return taus, deviations


def noise_parameters(taus: np.ndarray, deviations: np.ndarray) -> NoiseParameters:
    """Angle random walk read at tau = 1 s and bias instability read at the minimum."""
    at_one_second = float(np.exp(np.interp(0.0, np.log(taus), np.log(deviations))))
    minimum = int(np.argmin(deviations))
    return NoiseParameters(
        angle_random_walk_deg_per_sqrt_h=at_one_second * 60.0,
        bias_instability_deg_per_h=deviations[minimum] / BIAS_INSTABILITY_FACTOR * 3600.0,
        tau_at_minimum_s=float(taus[minimum]),
    )


# input and output
def load_rates(path: Path) -> dict[str, np.ndarray]:
    """Gyro rates in deg/s from the clean CSV, keyed by axis name."""
    header = path.open().readline().strip().split(",")
    columns = [header.index(axis) for axis in GYRO_AXES]
    raw = np.loadtxt(path, delimiter=",", skiprows=1, usecols=columns, dtype=np.int32)
    return {axis: raw[:, i] / GYRO_LSB_PER_DPS for i, axis in enumerate(GYRO_AXES)}


def plot(curves: dict[str, tuple[np.ndarray, np.ndarray]], hours: float, figure: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 4.5))
    for axis, (taus, deviations) in curves.items():
        ax.loglog(taus, deviations, label=axis)
    taus = next(iter(curves.values()))[0]
    reference = curves["gz"][1][0] * np.sqrt(taus[0] / taus)
    ax.loglog(taus, reference, "k:", linewidth=1, label="slope -1/2 (white noise)")
    ax.set_xlabel("Averaging time tau (s)")
    ax.set_ylabel("Allan deviation (deg/s)")
    ax.set_title(f"MPU6050 gyroscope, static, {hours:.1f} h at 100 Hz")
    ax.grid(True, which="both", linewidth=0.3)
    ax.legend()
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(figure, dpi=200)
    fig.savefig(figure.with_suffix(".svg"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("capture", type=Path, help="clean CSV from check-imu-log --extract")
    parser.add_argument("--figure", type=Path, default=DEFAULT_FIGURE)
    args = parser.parse_args(argv)

    rates = load_rates(args.capture)
    samples = len(next(iter(rates.values())))
    hours = samples * SAMPLE_PERIOD_S / 3600
    print(f"{args.capture}: {samples} samples, {hours:.2f} h")
    print(f"{'axis':<5}{'ARW (deg/sqrt h)':>18}{'bias instability (deg/h)':>27}{'at tau (s)':>12}")

    curves = {}
    for axis, rate in rates.items():
        taus, deviations = allan_deviation(rate, SAMPLE_PERIOD_S)
        curves[axis] = (taus, deviations)
        p = noise_parameters(taus, deviations)
        print(f"{axis:<5}{p.angle_random_walk_deg_per_sqrt_h:>18.3f}{p.bias_instability_deg_per_h:>27.2f}{p.tau_at_minimum_s:>12.1f}")

    plot(curves, hours, args.figure)
    print(f"Figure written to {args.figure} and {args.figure.with_suffix('.svg')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
