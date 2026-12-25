#!/usr/bin/env python3
"""The Fish Did It, Obviously.

Entry for the make.fun competition "The Cat Clearly Did Not Knock Over
That Mug": one square picture of a calm orange tabby pointing an
accusing paw at a goldfish, beside a toppled red mug, a glossy coffee
spill and a trail of wet paw prints leading straight back to the cat.

The program validates the bundled artwork against the competition
gate -- a whole JPEG (start- and end-of-image markers present),
exactly 1024 by 1024 pixels, at most 1 MiB -- then writes it to
/output/entry.png and re-reads the copy to prove it landed whole.
"""

import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARTWORK = os.path.join(HERE, "artwork.jpg")
OUTPUT = "/output/entry.png"
MAX_BYTES = 1_048_576
EXPECTED = (1024, 1024)
# Start-of-frame markers that carry the picture dimensions.
SOF_MARKERS = (0xC0, 0xC1, 0xC2)


def jpeg_size(data):
    """Return (width, height) parsed from a JPEG byte string."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("artwork is not a JPEG (missing SOI marker)")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("artwork JPEG is truncated (missing EOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG marker stream")
        marker = data[pos + 1]
        if marker == 0xD9:  # EOI before any frame: no picture inside
            break
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2:
            raise ValueError("corrupt JPEG segment length")
        if marker in SOF_MARKERS:
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + length
    raise ValueError("no start-of-frame marker found in artwork")


def load_artwork(path):
    """Read the artwork and check every part of the gate."""
    with open(path, "rb") as handle:
        data = handle.read()
    if not data:
        raise SystemExit("artwork.jpg is empty")
    if len(data) > MAX_BYTES:
        raise SystemExit(f"artwork is {len(data)} bytes, over the 1 MiB gate")
    size = jpeg_size(data)
    if size != EXPECTED:
        raise SystemExit(f"artwork is {size[0]}x{size[1]}, gate wants 1024x1024")
    return data, size


def write_output(data, destination):
    """Write the picture out and verify the copy byte for byte."""
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    with open(destination, "wb") as handle:
        handle.write(data)
    with open(destination, "rb") as handle:
        landed = handle.read()
    if hashlib.sha256(landed).digest() != hashlib.sha256(data).digest():
        raise SystemExit("output copy does not match the artwork")


def main():
    data, size = load_artwork(ARTWORK)
    write_output(data, OUTPUT)
    digest = hashlib.sha256(data).hexdigest()[:12]
    print(f"wrote {OUTPUT}: {size[0]}x{size[1]} JPEG, "
          f"{len(data)} bytes, sha256 {digest}...")
    print("the cat points at the fish; the paw prints point at the cat")
    return 0


if __name__ == "__main__":
    sys.exit(main())
