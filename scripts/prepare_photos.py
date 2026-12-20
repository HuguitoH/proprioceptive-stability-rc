"""Prepare photos for the public repository: upright, at most 1600 px wide, no metadata.

        uv run --group dev python scripts/prepare_photos.py            # process every photo folder
        uv run --group dev python scripts/prepare_photos.py --check    # only report, change nothing

Phones store photos sideways and record the rotation in the EXIF data, next to the
GPS position, the phone model and the time. This script turns the pixels upright
first, so dropping the metadata cannot leave a photo sideways, then writes the
image again without any metadata. Photos already prepared are left as they are.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageOps

PHOTO_FOLDERS = ("docs/build", "docs/setups", "docs/evidence")
EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_WIDTH_PX = 1600
JPEG_QUALITY = 85


def needs_work(image: Image.Image) -> list[str]:
    """What is wrong with a photo for the public repository. Empty when it is ready."""
    reasons = []
    if image.getexif():
        reasons.append("has metadata")
    if image.width > MAX_WIDTH_PX:
        reasons.append(f"{image.width} px wide")
    return reasons


def prepare(path: Path) -> None:
    with Image.open(path) as image:
        upright = ImageOps.exif_transpose(image)
        if upright.width > MAX_WIDTH_PX:
            height = round(upright.height * MAX_WIDTH_PX / upright.width)
            upright = upright.resize((MAX_WIDTH_PX, height), Image.LANCZOS)
        if path.suffix.lower() == ".png":
            upright.save(path, "PNG", optimize=True)
        else:
            upright.convert("RGB").save(path, "JPEG", quality=JPEG_QUALITY, optimize=True)


def photos(root: Path) -> list[Path]:
    found = []
    for folder in PHOTO_FOLDERS:
        found += [p for p in (root / folder).rglob("*") if p.suffix.lower() in EXTENSIONS]
    return sorted(found)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="report photos that need work, change nothing")
    parser.add_argument("--root", type=Path, default=Path("."), help="repository root")
    args = parser.parse_args(argv)

    pending = 0
    for path in photos(args.root):
        with Image.open(path) as image:
            reasons = needs_work(image)
        if not reasons:
            print(f"ok       {path}")
            continue
        pending += 1
        if args.check:
            print(f"needs    {path}: {', '.join(reasons)}")
        else:
            prepare(path)
            print(f"prepared {path} ({', '.join(reasons)})")
    if args.check and pending:
        print(f"\n{pending} photo(s) need preparing. Run without --check.")
    return 1 if args.check and pending else 0


if __name__ == "__main__":
    sys.exit(main())
