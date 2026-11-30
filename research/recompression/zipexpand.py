"""Expand every deflate stream in a file (ZIP, JAR, a tar of JARs, nested), then compress the whole.

Each ZIP local entry with method 8 (deflate) is replaced by its decompressed content, and reflate stores the
recipe that rebuilds the original deflate stream bit for bit from that content (block lengths, Huffman headers
the zlib tree builder does not predict, and the tokens a zlib-style matcher does not predict). The scan is
repeated on the expanded file, so ZIP files inside the expanded entries (JARs in a tar in a ZIP) are expanded
too. The decoder sees only the expanded file and the recipes: it rebuilds the innermost streams first, then
the outer ones, and the result is compared with the original byte for byte.

    archive = B(expanded file) + xz(recipes)             compared with B(original file)

With --zlib it also expands zlib streams (PDF FlateDecode, single-chunk PNG and others: a 0x78 header whose stream
decodes to the end with a correct Adler-32, kept as plain bytes around the content). With --png it first joins the
IDAT chunks of every PNG into one run; the chunk lengths are stored, the CRCs are recomputed and checked.

Usage: python3 zipexpand.py INPUT OUT.json [--work DIR] [--reflate PATH] [--passes 3] [--no-ppmd] [--zlib] [--png]
"""
import argparse
import hashlib
import json
import lzma
import shutil
import struct
import subprocess
import tempfile
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# per entry: gap before the stream, expanded length, recipe length (varints), then reflate's recipe


def vput(v):
    out = bytearray()
    while v >= 128:
        out.append(v & 127 | 128)
        v >>= 7
    out.append(v)
    return bytes(out)


def vget(b, k):
    v = s = 0
    while True:
        c = b[k]
        k += 1
        v |= (c & 127) << s
        if c < 128:
            return v, k
        s += 7


def find_entries(d):
    """Local ZIP entries whose deflate stream decodes to the size the header announces."""
    pos = 0
    while True:
        i = d.find(b"PK\x03\x04", pos)
        if i < 0 or i + 30 > len(d):
            return
        pos = i + 4
        _, flag, method, _, _, _, cs, us, fl, el = struct.unpack("<HHHHHIIIHH", d[i + 4:i + 30])
        start = i + 30 + fl + el
        if method != 8 or cs == 0 or flag & 8 or start + cs > len(d):
            continue
        z = zlib.decompressobj(-15)
        try:
            body = z.decompress(d[start:start + cs])
        except zlib.error:
            continue
        if not z.eof or z.unused_data or len(body) != us:
            continue
        yield start, cs
        pos = start + cs


def find_zlib(d, skip=()):
    """zlib streams (deflate data only, without the 2-byte header and the Adler-32), not inside the ranges in skip."""
    skip, k, pos = sorted(skip), 0, 0
    while True:
        i = d.find(b"\x78", pos)
        if i < 0 or i + 8 > len(d):
            return
        pos = i + 1
        while k < len(skip) and skip[k][1] <= i:
            k += 1
        if k < len(skip) and skip[k][0] <= i:
            pos = skip[k][1]
            continue
        if d[i + 1] not in (1, 0x5E, 0x9C, 0xDA):
            continue
        z = zlib.decompressobj()
        try:                                       # fail fast on false headers
            if z.decompress(d[i:i + 2048], 4096) is None:
                continue
            z = zlib.decompressobj()
            body = z.decompress(d[i:])
        except zlib.error:
            continue
        if not z.eof or len(body) < 64:
            continue
        end = len(d) - len(z.unused_data)
        yield i + 2, end - 4 - (i + 2)
        pos = end


def join_png(d):
    """Join the IDAT chunks of every PNG: returns the file and, per PNG, the chunk lengths."""
    parts, side, last, pos = [], [], 0, 0
    while True:
        i = d.find(b"\x89PNG\r\n\x1a\n", pos)
        if i < 0:
            break
        pos = q = i + 8
        first, lens, end = None, [], None
        while q + 12 <= len(d):
            n = int.from_bytes(d[q:q + 4], "big")
            t = d[q + 4:q + 8]
            if q + 12 + n > len(d) or zlib.crc32(d[q + 4:q + 8 + n]) != int.from_bytes(d[q + 8 + n:q + 12 + n], "big"):
                break
            if t == b"IDAT":
                first = q if first is None else first
                lens.append(n)
                end = q + 12 + n
            elif first is not None:
                break
            q += 12 + n
            if t == b"IEND":
                break
        if len(lens) < 2:
            continue
        parts.append(d[last:first])
        q = first
        for n in lens:
            parts.append(d[q + 8:q + 8 + n])
            q += 12 + n
        side.append(vput(first - last) + vput(len(lens)) + b"".join(vput(n) for n in lens))
        last = pos = end
    parts.append(d[last:])
    return b"".join(parts), b"".join(side)


def split_png(t, side):
    out, pos, k = [], 0, 0
    while k < len(side):
        gap, k = vget(side, k)
        c, k = vget(side, k)
        out.append(t[pos:pos + gap])
        pos += gap
        for _ in range(c):
            n, k = vget(side, k)
            b = b"IDAT" + t[pos:pos + n]
            out.append(n.to_bytes(4, "big") + b + zlib.crc32(b).to_bytes(4, "big"))
            pos += n
    out.append(t[pos:])
    return b"".join(out)


def expand(d, work, reflate, with_zlib=False):
    """One pass: returns the expanded file, the recipes and per-entry statistics."""
    parts, side, stats, last = [], [], [], 0
    s_in, s_body, s_rec = work / "s.deflate", work / "s.content", work / "s.recipe"
    found = list(find_entries(d))
    if with_zlib:
        found = sorted(found + list(find_zlib(d, [(a, a + n) for a, n in found])))
    for start, cs in found:
        s_in.write_bytes(d[start:start + cs])
        r = subprocess.run([reflate, "split", s_in, s_body, s_rec], capture_output=True, text=True)
        if r.returncode:
            stats.append({"offset": start, "stream_bytes": cs, "rebuilt": False, "why": r.stderr.strip()})
            continue
        info = json.loads(r.stdout)
        body, recipe = s_body.read_bytes(), s_rec.read_bytes()
        parts += [d[last:start], body]
        side.append(vput(start - last) + vput(len(body)) + vput(len(recipe)) + recipe)
        last = start + cs
        stats.append({"offset": start, **info, "rebuilt": True})
    parts.append(d[last:])
    return b"".join(parts), b"".join(side), stats


def unexpand(t, side, work, reflate):
    """The decoder for one pass: sees only the expanded file and that pass's recipes."""
    out, pos, k = [], 0, 0
    c_in, c_rec, c_out = work / "j.content", work / "j.recipe", work / "j.deflate"
    while k < len(side):
        gap, k = vget(side, k)
        n, k = vget(side, k)
        rl, k = vget(side, k)
        out.append(t[pos:pos + gap])
        c_in.write_bytes(t[pos + gap:pos + gap + n])
        c_rec.write_bytes(side[k:k + rl])
        subprocess.run([reflate, "join", c_in, c_rec, c_out], check=True)
        out.append(c_out.read_bytes())
        k += rl
        pos += gap + n
    out.append(t[pos:])
    return b"".join(out)


def sizes(data, work, ppmd=True):
    f = work / "x"
    f.write_bytes(data)
    t = time.time()
    subprocess.run(["xz", "-9e", "-k", "-f", "-T1", f], check=True)
    xz = Path(str(f) + ".xz")
    s = {"xz -9e": xz.stat().st_size}
    subprocess.run(["xz", "-t", xz], check=True)
    xz.unlink()
    if ppmd:
        a = Path(str(f) + ".7z")
        a.unlink(missing_ok=True)
        subprocess.run(["7z", "a", "-bd", "-bso0", "-t7z", "-m0=PPMd:mem=1g:o=8", a, f], check=True)
        s["PPMd o8"] = a.stat().st_size
        a.unlink()
    f.unlink()
    s["seconds"] = round(time.time() - t)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("out")
    ap.add_argument("--work", help="scratch directory on disk (default: next to OUT)")
    ap.add_argument("--reflate", default=str(ROOT / "build" / "reflate"))
    ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--no-ppmd", action="store_true")
    ap.add_argument("--zlib", action="store_true", help="also expand zlib streams (PDF, PNG)")
    ap.add_argument("--png", action="store_true", help="join PNG IDAT chunks first")
    ap.add_argument("--keep", help="write the expanded file here")
    a = ap.parse_args()
    work = Path(tempfile.mkdtemp(dir=a.work or Path(a.out).resolve().parent, prefix="zipexpand-"))
    try:
        d = Path(a.input).read_bytes()
        layers = []
        cur, png_side = join_png(d) if a.png else (d, b"")
        for p in range(a.passes):
            t, side, stats = expand(cur, work, a.reflate, a.zlib)
            if not side:
                break
            layers.append((side, stats))
            cur = t
        # decode: innermost pass first
        back = cur
        for side, _ in reversed(layers):
            back = unexpand(back, side, work, a.reflate)
        back = split_png(back, png_side) if png_side else back
        assert back == d, "round trip failed"
        recipes = b"".join(vput(len(s)) + s for s, _ in layers) + (vput(len(png_side)) + png_side if a.png else b"")
        recipes_xz = lzma.compress(recipes, preset=9 | lzma.PRESET_EXTREME)
        if a.keep:
            Path(a.keep).write_bytes(cur)
        before = sizes(d, work, not a.no_ppmd)
        after = sizes(cur, work, not a.no_ppmd)
        res = {"input": Path(a.input).name, "input_bytes": len(d), "input_sha256": hashlib.sha256(d).hexdigest()[:16],
               "expanded_bytes": len(cur), "passes": [], "recipe_bytes": len(recipes), "recipe_bytes_xz": len(recipes_xz),
               "original": before, "expanded_plus_recipe": {k: v + len(recipes_xz) for k, v in after.items() if k != "seconds"},
               "gain_percent": {k: round(100 * (before[k] - after[k] - len(recipes_xz)) / before[k], 2)
                                for k in before if k != "seconds"},
               "verified": "decoded from the expanded file and recipes only, compared byte for byte"}
        for side, stats in layers:
            ok = [s for s in stats if s["rebuilt"]]
            res["passes"].append({
                "streams_found": len(stats), "streams_rebuilt": len(ok),
                "stream_bytes": sum(s["stream_bytes"] for s in ok),
                "content_bytes": sum(s["content_bytes"] for s in ok),
                "corrections": sum(s["corrections"] for s in ok),
                "dynamic_blocks": sum(s["dynamic_blocks"] for s in ok),
                "headers_predicted": sum(s["headers_predicted"] for s in ok),
                "levels": {str(lv): sum(1 for s in ok if s["level"] == lv) for lv in sorted({s["level"] for s in ok})},
                "recipe_bytes": len(side),
                "not_rebuilt": [{"stream_bytes": s["stream_bytes"], "why": s["why"]} for s in stats if not s["rebuilt"]]})
        Path(a.out).write_text(json.dumps(res, indent=1))
        print(json.dumps(res, indent=1))
    finally:
        shutil.rmtree(work)


if __name__ == "__main__":
    main()
