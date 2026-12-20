"""Check an imu_logger capture before using it for the Allan variance.

A capture can hold more than one run: pressing RST or a reset of the board restarts
seq at 1. The checker splits the file into segments at every restart and reports each
one: lost samples (gaps in seq), the sampling period, unreadable lines inside it, and
the mean and spread of each axis for the longest segment.

    uv run check-imu-log data/raw/2026-12-11_imu_allan/serial_capture/device-monitor-261211-062758.log
    uv run check-imu-log data/raw/2026-12-11_imu_allan/serial_capture/device-monitor-261211-062758.log --extract data/raw/2026-12-11_imu_allan/night1.csv

With --extract, the longest segment is written as a plain CSV for the analysis.
"""

import argparse
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

GYRO_LSB_PER_DPS = 65.5      # +-500 deg/s range
ACCEL_LSB_PER_G = 4096.0     # +-8 g range
PERIOD_US = 10_000
LATE_US = 10_500             # same threshold as the control task
AXES = ("ax", "ay", "az", "temp", "gx", "gy", "gz")
HEADER = "seq,t_us," + ",".join(AXES)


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
class Segment:
    """One run of the logger: seq only increases inside it."""

    first_line: int
    first_seq: int
    last_line: int = 0
    last_seq: int = 0
    samples: int = 0
    gaps: list[tuple[int, int]] = field(default_factory=list)
    period_min: int | None = None
    period_max: int | None = None
    late: int = 0
    axes: dict[str, Running] = field(default_factory=lambda: {k: Running() for k in AXES})

    @property
    def lost(self) -> int:
        return (self.last_seq - self.first_seq + 1) - self.samples

    @property
    def minutes(self) -> float:
        return self.samples * PERIOD_US / 6e7


@dataclass
class Capture:
    segments: list[Segment] = field(default_factory=list)
    bad_lines: list[int] = field(default_factory=list)
    last_counters: str = "none printed"

    def longest(self) -> Segment | None:
        return max(self.segments, key=lambda s: s.samples, default=None)

    def bad_lines_inside(self, segment: Segment) -> list[int]:
        """Unreadable lines between the first and last sample of a segment.

        Boot output and a line cut when the monitor opens fall between segments and are
        expected. A broken line inside a segment means corrupted data."""
        return [n for n in self.bad_lines if segment.first_line < n < segment.last_line]


def parse(line: str) -> tuple[int, ...] | None:
    fields = line.split(",")
    if len(fields) != 9:
        return None
    try:
        return tuple(int(f) for f in fields)
    except ValueError:
        return None


def check(path: Path) -> Capture:
    capture = Capture()
    segment: Segment | None = None
    previous_time = 0

    for number, raw_line in enumerate(path.read_text(errors="replace").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith(("seq", "---")):
            continue
        if line.startswith("#"):
            if "readErrors" in line:
                capture.last_counters = line.lstrip("# ")
            continue

        values = parse(line)
        if values is None:
            capture.bad_lines.append(number)
            continue
        seq, t_us, *readings = values

        # seq never goes back inside a run, so going back means the board restarted.
        if segment is None or seq <= segment.last_seq:
            segment = Segment(first_line=number, first_seq=seq)
            capture.segments.append(segment)
        elif seq != segment.last_seq + 1:
            segment.gaps.append((segment.last_seq, seq))
        else:
            period = (t_us - previous_time) & 0xFFFFFFFF   # micros() wraps at 2^32
            segment.period_min = period if segment.period_min is None else min(segment.period_min, period)
            segment.period_max = period if segment.period_max is None else max(segment.period_max, period)
            if period > LATE_US:
                segment.late += 1

        segment.samples += 1
        segment.last_seq = seq
        segment.last_line = number
        previous_time = t_us
        for name, value in zip(AXES, readings):
            segment.axes[name].add(value)

    return capture


def extract(source: Path, segment: Segment, target: Path) -> None:
    """Write the lines of one segment as a plain CSV, without comments or boot output."""
    lines = source.read_text(errors="replace").splitlines()[segment.first_line - 1 : segment.last_line]
    rows = [line.strip() for line in lines if parse(line.strip()) is not None]
    target.write_text(HEADER + "\n" + "\n".join(rows) + "\n")


def print_report(path: Path, capture: Capture) -> Segment | None:
    print(f"File: {path}")
    if not capture.segments:
        print("No samples found.")
        return None

    print(f"Segments: {len(capture.segments)} (seq restarts at every reset of the board)")
    for i, s in enumerate(capture.segments, start=1):
        print(
            f"  {i}: lines {s.first_line}-{s.last_line}, seq {s.first_seq}-{s.last_seq}, "
            f"{s.samples} samples ({s.minutes:.1f} min), lost {s.lost} in {len(s.gaps)} gaps, "
            f"period {s.period_min}-{s.period_max} us, {s.late} late"
        )
    shown = ", ".join(str(n) for n in capture.bad_lines[:10])
    print(f"Unreadable lines: {len(capture.bad_lines)}" + (f" (line {shown})" if capture.bad_lines else ""))
    print(f"Logger counters at the end: {capture.last_counters}")

    best = capture.longest()
    print(f"\nLongest segment: {capture.segments.index(best) + 1}")
    print("Axis   mean (raw)   std (raw)   mean (units)    std (units)")
    for name, acc in best.axes.items():
        if name == "temp":
            # Datasheet: degrees C = raw / 340 + 36.53
            print(f"{name:<5} {acc.mean:>11.1f} {acc.std:>11.2f}   {acc.mean / 340 + 36.53:>9.2f} C   {acc.std / 340:>9.3f} C")
            continue
        scale, unit = (GYRO_LSB_PER_DPS, "deg/s") if name.startswith("g") else (ACCEL_LSB_PER_G, "g")
        print(f"{name:<5} {acc.mean:>11.1f} {acc.std:>11.2f}   {acc.mean / scale:>9.4f} {unit:<5} {acc.std / scale:>9.4f} {unit}")

    stray = capture.bad_lines_inside(best)
    usable = best.lost == 0 and best.late == 0 and not stray
    print("\nVerdict: longest segment usable for the Allan variance" if usable
          else "\nVerdict: check the longest segment before using it")
    return best


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--extract", type=Path, help="write the longest segment to this CSV")
    args = parser.parse_args(argv)

    capture = check(args.capture)
    best = print_report(args.capture, capture)
    if args.extract and best is not None:
        extract(args.capture, best, args.extract)
        print(f"Longest segment written to {args.extract}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
