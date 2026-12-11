"""Check an imu_logger capture before using it for the Allan variance.

Reports what decides whether a capture can be trusted: lost samples (gaps in seq),
the sampling period, the error counters printed by the logger, and the mean and spread
of each axis so a moving car or a dead axis shows at once.

    python3 check_imu_log.py data/raw/device-monitor-261211-053110.log
"""

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

GYRO_LSB_PER_DPS = 65.5      # +-500 deg/s range
ACCEL_LSB_PER_G = 4096.0     # +-8 g range
PERIOD_US = 10_000
LATE_US = 10_500             # same threshold as the control task
START_LINES = 10             # boot output and a half line are tolerated here


@dataclass
class Running:
    """Mean and standard deviation without keeping every value (Welford)."""

    n: int = 0
    mean: float = 0.0
    m2: float = 0.0

    def add(self, x: float) -> None:
        self.n += 1
        delta = x - self.mean
        self.mean += delta / self.n
        self.m2 += delta * (x - self.mean)

    @property
    def std(self) -> float:
        return math.sqrt(self.m2 / (self.n - 1)) if self.n > 1 else 0.0


@dataclass
class Report:
    samples: int = 0
    first_seq: int | None = None
    last_seq: int | None = None
    gaps: list[tuple[int, int]] = field(default_factory=list)
    period_min: int | None = None
    period_max: int | None = None
    late: int = 0
    bad_lines: list[int] = field(default_factory=list)
    last_counters: str = "none printed"
    axes: dict[str, Running] = field(
        default_factory=lambda: {k: Running() for k in ("ax", "ay", "az", "temp", "gx", "gy", "gz")}
    )


def check(path: Path) -> Report:
    report = Report()
    previous_seq = None
    previous_time = None

    for number, line in enumerate(path.read_text(errors="replace").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            if "readErrors" in line:
                report.last_counters = line.lstrip("# ")
            continue
        if line.startswith(("seq", "---")):
            continue

        fields = line.split(",")
        if len(fields) != 9:
            report.bad_lines.append(number)
            continue
        try:
            seq, t_us, ax, ay, az, temp, gx, gy, gz = (int(f) for f in fields)
        except ValueError:
            report.bad_lines.append(number)
            continue

        report.samples += 1
        if report.first_seq is None:
            report.first_seq = seq
        report.last_seq = seq

        if previous_seq is not None and seq != previous_seq + 1:
            report.gaps.append((previous_seq, seq))
        if previous_time is not None and previous_seq is not None and seq == previous_seq + 1:
            period = (t_us - previous_time) & 0xFFFFFFFF   # micros() wraps at 2^32
            report.period_min = period if report.period_min is None else min(report.period_min, period)
            report.period_max = period if report.period_max is None else max(report.period_max, period)
            if period > LATE_US:
                report.late += 1
        previous_seq, previous_time = seq, t_us

        for name, value in zip(report.axes, (ax, ay, az, temp, gx, gy, gz)):
            report.axes[name].add(value)

    return report


def print_report(path: Path, r: Report) -> None:
    print(f"File: {path}")
    if r.samples == 0:
        print("No samples found.")
        return

    expected = r.last_seq - r.first_seq + 1
    lost = expected - r.samples
    duration_s = r.samples * PERIOD_US / 1e6
    print(f"Samples: {r.samples} over about {duration_s / 60:.1f} min (seq {r.first_seq} to {r.last_seq})")
    print(f"Lost samples: {lost} in {len(r.gaps)} gaps" + (f", first at seq {r.gaps[0][0]}" if r.gaps else ""))
    print(f"Period: {r.period_min} to {r.period_max} us, {r.late} late (> {LATE_US} us)")
    shown = ", ".join(str(n) for n in r.bad_lines[:10])
    print(f"Unreadable lines: {len(r.bad_lines)}" + (f" (line {shown})" if r.bad_lines else ""))
    print(f"Logger counters at the end: {r.last_counters}")
    print()

    print("Axis   mean (raw)   std (raw)   mean (units)    std (units)")
    for name, acc in r.axes.items():
        if name.startswith("g"):
            scale, unit = GYRO_LSB_PER_DPS, "deg/s"
        elif name.startswith("a"):
            scale, unit = ACCEL_LSB_PER_G, "g"
        else:
            # Datasheet: degrees C = raw / 340 + 36.53
            print(f"{name:<5} {acc.mean:>11.1f} {acc.std:>11.2f}   {acc.mean / 340 + 36.53:>9.2f} C   {acc.std / 340:>9.3f} C")
            continue
        print(f"{name:<5} {acc.mean:>11.1f} {acc.std:>11.2f}   {acc.mean / scale:>9.4f} {unit:<5} {acc.std / scale:>9.4f} {unit}")

    print()
    # A line cut by the monitor opening mid-line is expected at the start, not later.
    stray = [n for n in r.bad_lines if n > START_LINES]
    usable = lost == 0 and r.late == 0 and not stray
    print("Verdict: usable for the Allan variance" if usable else "Verdict: check the lines above before using it")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    path = Path(sys.argv[1])
    print_report(path, check(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
