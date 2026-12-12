"""Steering angle from top-down photos of a pointer fixed to the wheel (task 3.4).

    uv run steering-angle data/steering/photos/*.jpg

For each photo, click two points on the 0 deg reference line, then two points
on the pointer. The angle between the two lines is written to a CSV together
with the clicked pixels, so anyone can re-measure from the same photos.

The angle between two lines does not change with their distance to the camera,
as long as the phone is parallel to the table. The pointer may sit at a small
angle to the wheel, so the steering angle is always taken relative to the
centre photo of the same session, which cancels that mounting offset.

Photo names carry the metadata: <wheel>_<trial>_<pulse_us>_<label>.jpg,
for example left_t1_999_full.jpg or left_t1_1509_fromleft.jpg.
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path

Point = tuple[float, float]

DEFAULT_OUTPUT = Path("data/steering/angles.csv")
CSV_FIELDS = ["photo", "wheel", "trial", "pulse_us", "label",
              "ref_x1", "ref_y1", "ref_x2", "ref_y2",
              "ptr_x1", "ptr_y1", "ptr_x2", "ptr_y2", "angle_deg"]


@dataclass(frozen=True)
class PhotoName:
    wheel: str
    trial: str
    pulse_us: int
    label: str


def parse_photo_name(path: Path) -> PhotoName:
    parts = path.stem.split("_")
    if len(parts) != 4 or not parts[2].isdigit():
        raise ValueError(f"{path.name}: expected <wheel>_<trial>_<pulse_us>_<label>")
    return PhotoName(parts[0], parts[1], int(parts[2]), parts[3])


def line_angle_deg(p1: Point, p2: Point) -> float:
    """Direction of the line through p1 and p2, with image y pointing down."""
    return math.degrees(math.atan2(-(p2[1] - p1[1]), p2[0] - p1[0]))


def angle_between_deg(reference: tuple[Point, Point], pointer: tuple[Point, Point]) -> float:
    """Signed angle from the reference line to the pointer, in (-90, 90].

    A line has no direction, so the click order on each line must not matter:
    the difference is folded into a half-turn.
    """
    diff = line_angle_deg(*pointer) - line_angle_deg(*reference)
    diff = (diff + 90.0) % 180.0 - 90.0
    return 90.0 if diff == -90.0 else diff


def click_lines(photo: Path) -> tuple[tuple[Point, Point], tuple[Point, Point]]:
    import matplotlib.pyplot as plt

    image = plt.imread(photo)
    fig, ax = plt.subplots(figsize=(9, 12))
    ax.imshow(image)
    ax.set_title(f"{photo.name}\nClick 2 points on the reference line, then 2 on the pointer")
    points = plt.ginput(4, timeout=0)
    plt.close(fig)
    if len(points) != 4:
        raise RuntimeError(f"{photo.name}: expected 4 clicks, got {len(points)}")
    return (points[0], points[1]), (points[2], points[3])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("photos", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    try:
        names = [parse_photo_name(p) for p in args.photos]
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1

    new_file = not args.output.exists()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("a", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        if new_file:
            writer.writeheader()
        for photo, name in zip(args.photos, names):
            reference, pointer = click_lines(photo)
            angle = angle_between_deg(reference, pointer)
            writer.writerow({
                "photo": photo.name, "wheel": name.wheel, "trial": name.trial,
                "pulse_us": name.pulse_us, "label": name.label,
                "ref_x1": round(reference[0][0], 1), "ref_y1": round(reference[0][1], 1),
                "ref_x2": round(reference[1][0], 1), "ref_y2": round(reference[1][1], 1),
                "ptr_x1": round(pointer[0][0], 1), "ptr_y1": round(pointer[0][1], 1),
                "ptr_x2": round(pointer[1][0], 1), "ptr_y2": round(pointer[1][1], 1),
                "angle_deg": round(angle, 2),
            })
            handle.flush()
            print(f"{photo.name}: {angle:+.2f} deg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
