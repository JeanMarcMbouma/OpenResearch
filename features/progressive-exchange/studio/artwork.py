"""Standalone local exports from the retained pieces. Only standard library imports."""
import struct
import zlib
from tiles import PALETTE
from exchange import require, valid, write_once

COLOURS = [bytes.fromhex(v[1:]) for v in PALETTE]


def chunk(kind, body):
    return (struct.pack(">I", len(body)) + kind + body
            + struct.pack(">I", zlib.crc32(kind + body)))


def strip(tiles, scale=16, repeats=8):
    """Every 8-row band is a complete tile. No joins, third party or later file needed."""
    require(1 <= len(tiles) <= 3 and all(valid(t) for t in tiles), "Keep a tile first.")
    require(1 <= scale <= 32 and 1 <= repeats <= 12, "Unsupported size.")
    w, h = 8 * scale * repeats, len(tiles) * 8 * scale
    rows = bytearray()
    for tile in tiles:
        for i in range(0, 64, 8):
            unit = b"".join(COLOURS[int(p)] * scale for p in tile[i:i+8])
            rows.extend((b"\0" + unit * repeats) * scale)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w,h,8,2,0,0,0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def export_png(path, tiles):
    write_once(path, strip(tiles))
