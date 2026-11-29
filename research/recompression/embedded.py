"""Recompression inside a file: expand the deflate streams embedded in ZIP/JAR entries, then compress the whole.

For every ZIP local header (PK 03 04, method 8) whose deflate stream can be rebuilt byte for byte by zlib with
some setting, the stream is replaced by its decompressed content. The decoder needs, per stream: where it was,
how long the expanded content is and which zlib setting rebuilds it (the recipe). Streams that no setting
rebuilds exactly are left untouched. The transformed file plus the recipes is compressed with the same tools as
the original, then decoded, re-deflated and compared with the original file byte for byte.

The recipe only works with the deflate implementation that made the file. Most ZIP/JAR files were made by
classic zlib (or code derived from it). Python's zlib module is linked against whatever the system provides,
which on some distributions is zlib-ng: it decodes the same streams but encodes them differently. Pass
--zlib PATH to use a classic zlib shared library instead (any libz.so built from zlib.net sources).

Usage: python3 embedded.py INPUT OUT.json [--zlib /path/to/libz.so]
"""
import argparse
import ctypes
import json
import lzma
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

# zlib settings tried in this order (index = the recipe byte): the default first, then the other levels, then
# other memory and window sizes
SETTINGS = ([(6, 8, -15)] + [(lv, 8, -15) for lv in (9, 1, 2, 3, 4, 5, 7, 8)]
            + [(lv, 9, -15) for lv in range(1, 10)]
            + [(lv, m, wb) for wb in (-14, -13, -12) for m in (8, 9) for lv in range(1, 10)])
RECIPE = struct.Struct("<IIBI")     # gap before the stream, compressed length, setting index, expanded length


class ZStream(ctypes.Structure):
    _fields_ = [("next_in", ctypes.c_void_p), ("avail_in", ctypes.c_uint), ("total_in", ctypes.c_ulong),
                ("next_out", ctypes.c_void_p), ("avail_out", ctypes.c_uint), ("total_out", ctypes.c_ulong),
                ("msg", ctypes.c_char_p), ("state", ctypes.c_void_p), ("zalloc", ctypes.c_void_p),
                ("zfree", ctypes.c_void_p), ("opaque", ctypes.c_void_p), ("data_type", ctypes.c_int),
                ("adler", ctypes.c_ulong), ("reserved", ctypes.c_ulong)]


def make_deflate(lib_path):
    """A deflate(data, level, mem, wbits) function backed by Python's zlib or by a given libz.so."""
    if lib_path is None:
        def deflate(data, level, mem, wbits):
            c = zlib.compressobj(level, zlib.DEFLATED, wbits, mem, 0)
            return c.compress(data) + c.flush()
        return deflate, zlib.ZLIB_RUNTIME_VERSION
    lib = ctypes.CDLL(lib_path)
    lib.zlibVersion.restype = ctypes.c_char_p
    version = lib.zlibVersion()

    def deflate(data, level, mem, wbits):
        s = ZStream()
        if lib.deflateInit2_(ctypes.byref(s), level, 8, wbits, mem, 0, version, ctypes.sizeof(s)) != 0:
            raise RuntimeError("deflateInit2 failed")
        cap = len(data) + len(data) // 8 + 1024
        src, out = ctypes.create_string_buffer(data, len(data)), ctypes.create_string_buffer(cap)
        s.next_in, s.avail_in = ctypes.addressof(src), len(data)
        s.next_out, s.avail_out = ctypes.addressof(out), cap
        r = lib.deflate(ctypes.byref(s), 4)           # Z_FINISH
        n = cap - s.avail_out
        lib.deflateEnd(ctypes.byref(s))
        if r != 1:                                    # Z_STREAM_END
            raise RuntimeError("deflate did not finish")
        return out.raw[:n]
    return deflate, version.decode()


def find_streams(d, deflate):
    out, pos, seen = [], 0, 0
    while True:
        i = d.find(b"PK\x03\x04", pos)
        if i < 0 or i + 30 > len(d):
            return out, seen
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
        seen += 1
        pos = start + cs
        for k, (lv, mem, wb) in enumerate(SETTINGS):
            if deflate(body, lv, mem, wb) == raw:
                out.append((start, cs, k, body))
                break


def transform(d, deflate):
    streams, seen = find_streams(d, deflate)
    parts, recipes, last = [], [], 0
    for start, cs, k, body in streams:
        parts += [d[last:start], body]
        recipes.append((start - last, cs, k, len(body)))
        last = start + cs
    parts.append(d[last:])
    side = b"".join(RECIPE.pack(*r) for r in recipes)
    return b"".join(parts), side, streams, seen


def inverse(t, side, deflate):
    """The decoder: sees only the transformed file and the recipes."""
    out, pos = [], 0
    for gap, cs, k, n in RECIPE.iter_unpack(side):
        out.append(t[pos:pos + gap])
        r = deflate(t[pos + gap:pos + gap + n], *SETTINGS[k])
        assert len(r) == cs
        out.append(r)
        pos += gap + n
    out.append(t[pos:])
    return b"".join(out)


def sizes(data):
    xz = lzma.compress(data, preset=9 | lzma.PRESET_EXTREME)
    assert lzma.decompress(xz) == data
    s = {"xz -9e": len(xz)}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "x"
        f.write_bytes(data)
        subprocess.run(["7z", "a", "-bd", "-bso0", "-t7z", "-m0=PPMd:mem=1g:o=8", str(f) + ".7z", str(f)], check=True)
        s["PPMd o8"] = (Path(str(f) + ".7z")).stat().st_size
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("out")
    ap.add_argument("--zlib", help="classic zlib shared library to rebuild the streams with")
    a = ap.parse_args()
    deflate, version = make_deflate(a.zlib)
    d = Path(a.input).read_bytes()
    t, side, streams, seen = transform(d, deflate)
    assert inverse(t, side, deflate) == d, "round trip failed"
    side_xz = lzma.compress(side, preset=9 | lzma.PRESET_EXTREME)
    before, after = sizes(d), sizes(t)
    used = {}
    for s in streams:
        key = "level %d, memLevel %d, window 2^%d" % (SETTINGS[s[2]][0], SETTINGS[s[2]][1], -SETTINGS[s[2]][2])
        used[key] = used.get(key, 0) + 1
    res = {"input": Path(a.input).name, "input_bytes": len(d), "zlib": version, "deflate_streams": seen,
           "streams_rebuilt": len(streams), "settings_used": used,
           "compressed_bytes_replaced": sum(s[1] for s in streams),
           "expanded_bytes": sum(len(s[3]) for s in streams), "transformed_bytes": len(t),
           "recipe_bytes_xz": len(side_xz), "original": before,
           "transformed_plus_recipe": {k: v + len(side_xz) for k, v in after.items()},
           "gain_percent": {k: round(100 * (before[k] - after[k] - len(side_xz)) / before[k], 2) for k in before},
           "verified": True}
    Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
