"""Figures drawn from the results in results/, in the style of analysis.plotting.

        uv run figures              # every figure whose results exist, for the thesis
        uv run figures gyro         # one topic
        uv run figures --poster     # the topics that have a poster version, in the poster style

They only read results: changing a figure never recomputes a number.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from analysis import results
from analysis.figures import gyro, speed_curve, steering, turning_radius, vibration

FIGURES_DIR = Path("docs/figures")
TOPICS = {"gyro": gyro.draw, "speed_curve": speed_curve.draw, "steering": steering.draw,
          "turning_radius": turning_radius.draw, "vibration": vibration.draw}
POSTER_TOPICS = {"speed_curve", "steering", "turning_radius"}   # the others are numbers on the poster, not figures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="figures", description=__doc__.split("\n")[0])
    parser.add_argument("topics", nargs="*", metavar="topic", help=f"one of {', '.join(sorted(TOPICS))}")
    parser.add_argument("--results", type=Path, default=results.RESULTS_DIR)
    parser.add_argument("--out", type=Path, default=FIGURES_DIR)
    parser.add_argument("--poster", action="store_true", help="larger text and lines for the A1 poster")
    args = parser.parse_args(argv)

    unknown = set(args.topics) - set(TOPICS)
    if unknown:
        parser.error(f"unknown topic: {', '.join(sorted(unknown))}")
    wanted = args.topics or [t for t in TOPICS if (args.results / f"{t}.json").exists()]
    if args.poster:
        wanted = [t for t in wanted if t in POSTER_TOPICS]
    if not wanted:
        print("no results found for these figures: run the analysis commands first", file=sys.stderr)
        return 1
    medium = "poster" if args.poster else "thesis"
    for topic in wanted:
        for path in TOPICS[topic](results.read(topic, args.results), args.out / topic, medium):
            print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
