"""A ZIP file stored as: our CM3 archive of its content + the rest of the ZIP + the recipe that rebuilds the deflate stream.

    python3 zip_cm3.py pack FILE.zip CONTENT.cm PACKAGE      CONTENT.cm = CM3 archive of the one file inside the ZIP
    python3 zip_cm3.py unpack PACKAGE CONTENT OUT.zip        CONTENT = what CM3 decodes from the archive in the package
    python3 zip_cm3.py archive PACKAGE OUT.cm                take the CM3 archive out, to decode it

Package: "ZCM1", then length-prefixed parts: xz(ZIP bytes around the stream + recipe), CM3 archive. Nothing else is needed
besides the two programs. CM3's own limit applies: the decoder must be the same binary on the same CPU type.
"""
import lzma
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from zipexpand import find_entries, vget, vput  # noqa: E402

REFLATE = Path(__file__).resolve().parents[1] / "build/reflate"


def pack(zip_path, cm, out):
    d = Path(zip_path).read_bytes()
    (start, n), = find_entries(d)
    with tempfile.TemporaryDirectory(dir=Path(out).resolve().parent) as t:
        t = Path(t)
        (t / "s").write_bytes(d[start:start + n])
        subprocess.run([REFLATE, "split", t / "s", t / "c", t / "r"], check=True, stdout=subprocess.DEVNULL)
        side = vput(start) + d[:start] + vput(len(d) - start - n) + d[start + n:] + (t / "r").read_bytes()
    side = min((lzma.compress(side, format=lzma.FORMAT_ALONE, filters=[{"id": lzma.FILTER_LZMA1, "preset": 9 | lzma.PRESET_EXTREME,
               "lc": lc, "lp": lp, "pb": pb}]) for lc, lp, pb in ((3, 0, 2), (0, 0, 0), (0, 2, 2), (4, 0, 0))), key=len)
    Path(out).write_bytes(b"ZCM1" + vput(len(side)) + side + Path(cm).read_bytes())
    print(f"{len(d)} -> {Path(out).stat().st_size} bytes (CM3 archive {Path(cm).stat().st_size}, rest {len(side)})")


def parts(package):
    p = Path(package).read_bytes()
    assert p[:4] == b"ZCM1"
    n, k = vget(p, 4)
    return lzma.decompress(p[k:k + n]), p[k + n:]


def unpack(package, content, out):
    side, _ = parts(package)
    n, k = vget(side, 0)
    head = side[k:k + n]
    m, k = vget(side, k + n)
    tail, recipe = side[k:k + m], side[k + m:]
    with tempfile.TemporaryDirectory(dir=Path(out).resolve().parent) as t:
        t = Path(t)
        (t / "r").write_bytes(recipe)
        subprocess.run([REFLATE, "join", content, t / "r", t / "s"], check=True)
        Path(out).write_bytes(head + (t / "s").read_bytes() + tail)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "pack":
        pack(*a[2:5])
    elif a[1] == "unpack":
        unpack(*a[2:5])
    else:
        Path(a[3]).write_bytes(parts(a[2])[1])
