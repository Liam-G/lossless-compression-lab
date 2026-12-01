"""Control for the page results: how much of the gain is the dot pattern that pdftoppm -mono draws in grey boxes?

The Valgrind pages (the 64 of the benchmark) and the 40 Ghostscript pages of pixels_eval.py are rendered again in grey
and thresholded at one half, so a light grey box becomes white and no dots remain (kind "no-dots"; this also changes letter
edges). Kind "erased" is the original bitmap with every isolated black pixel made white: the letters stay as they were. Every archive is decoded and compared.

Usage, from the repository root: python3 research/context-mixer/pixels_dither.py VALGRIND.pdf GHOSTSCRIPT.pdf WORKDIR OUT.jsonl [cheap]
The synthetic noisy scan of pixels_eval.py (kind "noise") is added for the glyph coder only.
       python3 research/context-mixer/pixels_dither.py count RAWDIR CORPUS OUT.jsonl   (dots in the full files)
cheap = JBIG, DjVu and the glyph coder only. Rows already in OUT.jsonl are skipped.
"""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pixels_eval import PIX, archive, djvu, jbig, sha  # noqa: E402
from pixels_eval import render as noisy  # noqa: E402


def isolated(data, width):
    """Black pixels with no black neighbour: dots of the pattern (and a few real specks)."""
    count = black = 0
    a = np.frombuffer(data, np.uint8).reshape(-1, width)
    for y in range(0, len(a), 2000):
        p = np.pad(np.unpackbits(a[y:y + 2000], axis=1), 1)
        near = sum(np.roll(p, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)) - p
        count += int(((p == 1) & (near == 0)).sum())
        black += int(p.sum())
    return count, black


def erase(data, width):
    """The same bitmap with every isolated black pixel made white; everything else is untouched."""
    a = np.frombuffer(data, np.uint8).reshape(-1, width)
    out = []
    for y in range(0, len(a), 2000):
        lo = max(0, y - 1)
        p = np.pad(np.unpackbits(a[lo:y + 2001], axis=1), 1)
        near = sum(np.roll(p, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)) - p
        p[(p == 1) & (near == 0)] = 0
        out.append(np.packbits(p[1:-1, 1:-1], axis=1)[y - lo:y - lo + min(2000, len(a) - y)].tobytes())
    return b"".join(out)


def render(pdf, work, first, last, pixels, mono):
    out = []
    with TemporaryDirectory(dir=work) as t:
        subprocess.run(["pdftoppm", "-f", str(first), "-l", str(last), "-mono" if mono else "-gray", "-scale-to-x",
                        str(pixels), "-scale-to-y", "-1", pdf, Path(t) / "p"], check=True)
        for f in sorted(Path(t).glob("p-*"), key=lambda f: int(f.stem.rsplit("-", 1)[1])):
            with Image.open(f) as im:
                if mono:
                    out.append(im.tobytes("raw", "1;I"))
                else:
                    out.append(np.packbits(np.asarray(im) < 128, axis=1).tobytes())
    return b"".join(out)


def glyphs(path, width, work):
    coder = HERE.parent / "glyph-residuals/codec.py"
    a, b = work / "g.glr", work / "g.raw"
    for f in (a, b):
        f.unlink(missing_ok=True)
    for args in (["encode", path, a, "--width", str(8 * width), "--profile", "position"], ["decode", a, b]):
        subprocess.run([sys.executable, coder, *args], check=True)
    assert sha(path) == sha(b)
    return a.stat().st_size


def count(raw, corpus, out):
    """Dots in the full benchmark pages and the fax page, and the glyph coder on the fax page."""
    rows = []
    for path in [*(raw / n for n in ("manual-library", "manual-transfer", "manual-graphs", "manual-valgrind")),
                 corpus / "canterbury/ptt5"]:
        iso, black = isolated(path.read_bytes(), 216)
        rows.append({"file": path.name, "sha256": sha(path)[:16], "isolated_dots": iso, "black": black})
    with TemporaryDirectory() as t:
        rows[-1]["glyphs"] = glyphs(path.resolve(), 216, Path(t))
    out.write_text("".join(json.dumps(r) + "\n" for r in rows))


def main():
    if sys.argv[1] == "count":
        return count(*map(Path, sys.argv[2:5]))
    valgrind, ghost, work, out = map(Path, sys.argv[1:5])
    cheap = sys.argv[5:] == ["cheap"]
    work.mkdir(parents=True, exist_ok=True)
    done = {(json.loads(x)["file"], json.loads(x)["kind"]) for x in out.open()} if out.exists() else set()
    for name, pdf, first, last, width in (("valgrind", valgrind, 1, 64, 216), ("ghostscript", ghost, 21, 60, 275)):
        for kind in ("dots", "no-dots", "erased", *(["noise"] if name == "ghostscript" else [])):
            if (name, kind) in done:
                continue
            with TemporaryDirectory(dir=work) as t:
                tmp = Path(t)
                if kind == "noise":
                    data = noisy(pdf, tmp, "gs-scan")
                else:
                    data = render(pdf, tmp, first, last, 8 * width, kind != "no-dots")
                if kind == "erased":
                    data = erase(data, width)
                path = tmp / name
                path.write_bytes(data)
                iso, black = isolated(data, width)
                row = {"file": name, "kind": kind, "bytes": len(data), "sha256": sha(path)[:16],
                       "pdf_sha256": sha(pdf)[:16], "isolated_dots": iso, "black": black,
                       "jbig": jbig(data, width, tmp), "djvu": djvu(data, width, tmp), "glyphs": glyphs(path, width, tmp)}
                if not cheap and kind in ("no-dots", "erased"):
                    row["pixels"] = archive(path, PIX, tmp)
            with out.open("a") as f:
                print(json.dumps(row), file=f)
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
