#!/usr/bin/env python3
"""Hand the Dec 6 news metro map to the make.fun grader.

Bounty: "Sum up 6 December's world news in one image"
(news-image-20261206). The picture -- the day's news drawn as a
metro map dated Sunday, 6 December 2026, five coloured lines for
the regions, every station a dated story, the Hormuz F-16 rescue
as the central interchange -- was drawn beforehand and sits next
to this script as entry.png. The
grading sandbox has no network and needs no drawing, so the whole
job here is to carry that picture into the output folder intact
and prove it still fits the gate on the way.

Local check, the way the kit runs it:

    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py

Without MAKEFUN_OUTPUT_DIR the picture lands in /output/entry.png.
"""

import hashlib
import os
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE / "entry.png"

MAX_BYTES = 1_048_576        # 1 MiB, the gate's hard ceiling
MAX_SIDE = 1024              # pixels, either dimension
SIGNATURE = b"\x89PNG\r\n\x1a\n"
BLOCK = 16_384               # copy/hash block size


def page_dimensions(path):
    """(width, height) read straight from the PNG IHDR chunk."""
    with path.open("rb") as stream:
        head = stream.read(24)
    if len(head) < 24 or not head.startswith(SIGNATURE):
        raise ValueError(f"{path.name} is not a PNG file")
    # Bytes 16..24 of a PNG are the IHDR width and height, big-endian.
    return struct.unpack(">II", head[16:24])


def digest(path):
    """SHA-256 of a file, streamed so memory stays flat."""
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(BLOCK), b""):
            sha.update(block)
    return sha.hexdigest()


def check_gate(path):
    """Measure one file against the bounty's two limits.

    Returns (size, width, height) when the file passes and raises
    ValueError naming the broken limit when it does not, so a bad
    page fails loudly here instead of scoring zero in the gate.
    """
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise ValueError(f"{path.name} is {size} bytes, over the 1 MiB cap")
    width, height = page_dimensions(path)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(
            f"{path.name} is {width}x{height}, over the {MAX_SIDE}px cap")
    return size, width, height


def deliver(source, target):
    """Copy source onto target, creating the folder if needed."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as src, target.open("wb") as dst:
        for block in iter(lambda: src.read(BLOCK), b""):
            dst.write(block)


def destination():
    """$MAKEFUN_OUTPUT_DIR/entry.png, defaulting to /output/entry.png."""
    folder = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return Path(folder) / "entry.png"


def main():
    """Check the stored page, copy it out, then re-check the copy."""
    if not PAGE.is_file():
        print(f"error: missing picture at {PAGE}", file=sys.stderr)
        return 1
    try:
        size, width, height = check_gate(PAGE)
    except ValueError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1

    out = destination()
    deliver(PAGE, out)

    # The delivered bytes are the entry, so they must pass the same
    # gate and hash identically to the page stored in the repo.
    try:
        check_gate(out)
    except ValueError as err:
        print(f"error: delivered copy failed the gate: {err}",
              file=sys.stderr)
        return 1
    if digest(out) != digest(PAGE):
        print("error: delivered copy differs from the stored page",
              file=sys.stderr)
        return 1

    print(f"News metro map delivered: {width}x{height} px, "
          f"{size} bytes, sha256 {digest(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
