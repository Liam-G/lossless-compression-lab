"""Recompression inside a file: expand the deflate streams embedded in ZIP/JAR entries, then compress the whole.

For every ZIP local header (PK 03 04, method 8) whose deflate stream can be rebuilt byte for byte by zlib at some
level, the stream is replaced by its decompressed content. The decoder needs, per stream: where it was, how long
the expanded content is and which zlib level rebuilds it (the recipe). Streams that zlib cannot rebuild exactly
are left untouched. The transformed file plus the recipes is compressed with the same tools as the original,
then decoded, re-deflated and compared with the original file byte for byte.

Usage: python3 embedded.py INPUT OUT.json
"""
import json
import lzma
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

LEVELS = (6, 9, 1, 2, 3, 4, 5, 7, 8)


def deflate(data, level):
    c = zlib.compressobj(level, zlib.DEFLATED, -15, 8, 0)
    return c.compress(data) + c.flush()


def find_streams(d):
    out, pos = [], 0
    while True:
        i = d.find(b"PK\x03\x04", pos)
        if i < 0 or i + 30 > len(d):
            return out
        pos = i + 4
        _, flag, method, _, _, _, cs, us, fl, el = struct.unpack("<HHHHHIIIHH", d[i + 4:i + 30])
        start = i + 30 + fl + el
        if method != 8 or cs == 0 or flag & 8 or start + cs > len(d):
            continue
        raw = d[start:start + cs]
        try:
            body = zlib.decompressobj(-15).decompress(raw)
        except zlib.error:
            continue
        if len(body) != us:
            continue
        for lvl in LEVELS:
            if deflate(body, lvl) == raw:
                out.append((start, cs, lvl, body))
                pos = start + cs
                break


def transform(d):
    streams = find_streams(d)
    parts, recipes, last = [], [], 0
    for start, cs, lvl, body in streams:
        parts += [d[last:start], body]
        recipes.append((start - last, cs, lvl, len(body)))     # gap before, compressed length, level, expanded length
        last = start + cs
    parts.append(d[last:])
    side = b"".join(struct.pack("<IIBI", *r) for r in recipes)
    return b"".join(parts), side, streams


def inverse(t, side):
    out, pos = [], 0
    for k in range(len(side) // 13):
        gap, cs, lvl, n = struct.unpack("<IIBI", side[13 * k:13 * k + 13])
        out.append(t[pos:pos + gap])
        body = t[pos + gap:pos + gap + n]
        r = deflate(body, lvl)
        assert len(r) == cs
        out.append(r)
        pos += gap + n
    out.append(t[pos:])
    return b"".join(out)


def sizes(data):
    s = {"xz -9e": len(lzma.compress(data, preset=9 | lzma.PRESET_EXTREME))}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "x"
        f.write_bytes(data)
        subprocess.run(["7z", "a", "-bd", "-bso0", "-t7z", "-m0=PPMd:mem=1g:o=8", str(f) + ".7z", str(f)], check=True)
        s["PPMd o8"] = (Path(str(f) + ".7z")).stat().st_size
    return s


def main():
    d = Path(sys.argv[1]).read_bytes()
    t, side, streams = transform(d)
    assert inverse(t, side) == d, "round trip failed"
    side_xz = lzma.compress(side, preset=9 | lzma.PRESET_EXTREME)
    before, after = sizes(d), sizes(t)
    res = {"input": Path(sys.argv[1]).name, "input_bytes": len(d), "streams_rebuilt": len(streams),
           "compressed_bytes_replaced": sum(s[1] for s in streams),
           "expanded_bytes": sum(len(s[3]) for s in streams), "transformed_bytes": len(t),
           "recipe_bytes_xz": len(side_xz), "original": before,
           "transformed_plus_recipe": {k: v + len(side_xz) for k, v in after.items()},
           "gain_percent": {k: round(100 * (before[k] - after[k] - len(side_xz)) / before[k], 2) for k in before},
           "verified": True}
    Path(sys.argv[2]).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
