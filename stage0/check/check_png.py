"""Check the stage-zero 1280 x 720 RGB8 test render using only the standard library."""
from pathlib import Path
import struct
import sys
import zlib

WIDTH, HEIGHT = 1280, 720
STRIDE = WIDTH * 3


def decode(data):
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("invalid PNG signature")
    pos = 8
    compressed = bytearray()
    previous = None
    while True:
        length, tag = struct.unpack_from(">I4s", data, pos)
        end = pos + 8 + length
        payload = data[pos + 8:end]
        crc, = struct.unpack_from(">I", data, end)
        if crc != zlib.crc32(tag + payload):
            raise ValueError(f"bad CRC for {tag!r}")
        if previous is None:
            if tag != b"IHDR" or payload != struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0):
                raise ValueError("expected 1280x720 RGB8 non-interlaced PNG")
        elif tag == b"IDAT":
            if compressed and previous != b"IDAT":
                raise ValueError("non-consecutive IDAT chunks")
            compressed.extend(payload)
        elif tag == b"IEND":
            if length or end + 4 != len(data):
                raise ValueError("invalid PNG ending")
            break
        elif tag != b"PLTE" and tag[0] & 32 == 0:
            raise ValueError(f"unexpected critical chunk {tag!r}")
        previous = tag
        pos = end + 4

    expected = (STRIDE + 1) * HEIGHT
    decoder = zlib.decompressobj()
    raw = decoder.decompress(compressed, expected + 1)
    if len(raw) != expected or not decoder.eof or decoder.unused_data:
        raise ValueError("invalid pixel stream")
    return raw


def paeth(a, b, c):
    da, db, dc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
    return a if da <= db and da <= dc else b if db <= dc else c


def check(raw):
    above = bytearray(STRIDE)
    low, high = 2550000, 0
    solid = None
    varied = False
    for pos in range(0, len(raw), STRIDE + 1):
        mode = raw[pos]
        if mode > 4:
            raise ValueError("invalid scanline filter")
        row = bytearray(raw[pos + 1:pos + 1 + STRIDE])
        if mode:
            for i, value in enumerate(row):
                a = row[i - 3] if i >= 3 else 0
                b = above[i]
                c = above[i - 3] if i >= 3 else 0
                pred = a if mode == 1 else b if mode == 2 else (a + b) // 2 if mode == 3 else paeth(a, b, c)
                row[i] = (value + pred) & 255
        if solid is None:
            solid = row[:3] * WIDTH
        varied |= row != solid
        for r, g, b in struct.iter_unpack("BBB", row):
            y = 2126 * r + 7152 * g + 722 * b
            low, high = min(low, y), max(high, y)
        above = row
    if not varied:
        raise ValueError(f"uniform RGB {tuple(solid[:3])}")
    return low / 10000, high / 10000


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 check_png.py FILE.png")
    try:
        lo, hi = check(decode(Path(sys.argv[1]).read_bytes()))
    except (OSError, ValueError, struct.error, zlib.error) as exc:
        sys.exit(f"FAIL {exc}")
    print(f"PASS {sys.argv[1]} 1280x720 RGB8 non-interlaced CRC OK, nonuniform, Rec.709 luma {lo:.2f}–{hi:.2f} / 255")
