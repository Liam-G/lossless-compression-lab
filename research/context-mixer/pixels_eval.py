"""Pixel contexts of CM3 on black-and-white pages, against the same model without them, the 8x8 tile layout of the
ladder, JBIG, DjVu and the glyph coder. Every CM3 size is a real archive, decoded and compared; so are JBIG and DjVu.

Tuned on the first 4 MiB of manual-graphs, then frozen. Inputs:
  the four rendered manuals (1,728 pixels wide) and manual-graphs with its scanlines shuffled (control)
  ptt5, the Canterbury fax page (a real scan)
  gs-275: 40 pages of another PDF rendered 2,200 pixels wide (other width, other document)
  gs-scan: the same pages rendered in grey, rotated, blurred, with noise, then thresholded (a *synthetic* scan, seeded)

Usage, from the repository root: python3 research/context-mixer/pixels_eval.py RAWDIR CORPUS PDF WORKDIR OUT.jsonl
PDF: Ghostscript.pdf (hash recorded). Rows already in OUT.jsonl are skipped.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "large-scale")]
from columns_eval import ARMS, STRONG, archive, cost, sha  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
BASE = {**STRONG, "CM3_BITS": "20", **ARMS["base"]}
CONTROL = {**STRONG, "CM3_BITS": "20", **ARMS["control"]}
PIX = {**BASE, "CM3_PIX": "1"}


def pbm(data, width):
    h = len(data) // width
    return b"P4\n%d %d\n" % (8 * width, h) + data[:h * width]


def jbig(data, width, work):
    a, b, c = work / "j.pbm", work / "j.jbg", work / "j2.pbm"
    a.write_bytes(pbm(data, width))
    subprocess.run(["pbmtojbg", "-q", a, b], check=True)
    subprocess.run(["jbgtopbm", b, c], check=True)
    assert c.read_bytes()[-len(data) // width * width:] == data[:len(data) // width * width]
    return b.stat().st_size


def djvu(data, width, work):
    """Lossless cjb2 on bands of 32,760 rows, one symbol dictionary per band (as in the benchmark)."""
    pages, bands, rows = [], [], 32760 * width
    for k in range(0, len(data), rows):
        a, p = work / "d.pbm", work / f"d{k // rows}.djvu"
        bands.append(data[k:k + rows])
        a.write_bytes(pbm(bands[-1], width))
        subprocess.run(["cjb2", "-dpi", "300", a, p], check=True)
        pages.append(p)
    full = work / "d.djvu"
    full.unlink(missing_ok=True)
    subprocess.run(["djvm", "-c", full, *pages], check=True)
    for f in work.glob("o-*.pbm"):
        f.unlink()
    subprocess.run(["ddjvu", "-format=pbm", "-eachpage", full, work / "o-%04d.pbm"], check=True)
    for f, band in zip(sorted(work.glob("o-*.pbm")), bands):
        assert f.read_bytes()[-len(band):] == band
    return full.stat().st_size


def render(pdf, work, kind):
    out = []
    with TemporaryDirectory(dir=work) as t:
        size = ["-scale-to-x", "2200", "-scale-to-y", "-1"]
        mode = ["-mono"] if kind == "gs-275" else ["-gray"]
        subprocess.run(["pdftoppm", "-f", "21", "-l", "60", *mode, *size, pdf, Path(t) / "p"], check=True)
        rnd = np.random.default_rng(1730)
        for f in sorted(Path(t).glob("p-*")):
            with Image.open(f) as im:
                if kind == "gs-scan":
                    im = im.convert("L").rotate(float(rnd.uniform(-0.6, 0.6)), Image.BICUBIC, fillcolor=255)
                    g = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), np.float32)
                    g = g + rnd.normal(0, 22, g.shape)
                    im = Image.fromarray(g < 128)
                    out.append(np.packbits(np.asarray(im), axis=1).tobytes())
                else:
                    out.append(im.tobytes("raw", "1;I"))
    return b"".join(out)


def main():
    raw, corpus, pdf, work, out = map(Path, sys.argv[1:6])
    work.mkdir(parents=True, exist_ok=True)
    done = {json.loads(x)["file"] for x in out.open()} if out.exists() else set()
    ladder = {(r["dataset"], r["profile"]): r for r in
              map(json.loads, (HERE.parents[1] / "report/data/ladder.jsonl").open())}
    from preprocess import prepare
    jobs = [("ptt5", corpus / "canterbury/ptt5", 216, None), ("gs-275", None, 275, None), ("gs-scan", None, 275, None)]
    jobs += [(n, raw / n, 216, "checker-bitmap-xor-tree") for n in
             ("manual-library", "manual-transfer", "manual-valgrind", "manual-graphs")]
    jobs += [("graphs-shuffled-lines", raw / "graphs-shuffled-lines", 216, None)]
    for name, path, width, tiles in jobs:
        if name in done:
            continue
        with TemporaryDirectory(dir=work) as t:
            tmp = Path(t)
            if path is None:
                path = tmp / name
                path.write_bytes(render(pdf, tmp, name))
            data = path.read_bytes()
            row = {"file": name, "bytes": len(data), "sha256": sha(path)[:16], "row_bytes": width, "buckets": "2^20",
                   "cm3_binary_sha256": sha(HERE.parent / "build/cm3")[:16]}
            if path.parent == tmp:
                row["pdf_sha256"] = sha(pdf)[:16]
            if tiles:
                view = tmp / "tiles"
                with TemporaryDirectory(dir=tmp) as p:
                    view.write_bytes(prepare(path, tiles, Path(p)))
                for f, prof in ((path, "raw"), (view, tiles)):
                    r = ladder[name, prof]
                    assert sha(f) == r["stream_sha256"], (name, prof)
                    if name == "manual-library":
                        assert cost(f, {"CM3_BITS": "20"}) == r["sizes"]["cm3-cost"], (name, prof)
                row["tiles"] = archive(view, BASE, tmp)
            row["pixels"] = archive(path, PIX, tmp)
            row["pixels_wrong_width"] = archive(path, {**PIX, "CM3_PIXW": str(width - 1)}, tmp)
            row["base"] = archive(path, BASE, tmp)
            row["control"] = archive(path, CONTROL, tmp)
            row["jbig"] = jbig(data, width, tmp)
            row["djvu"] = djvu(data, width, tmp)
            with out.open("a") as f:
                print(json.dumps(row), file=f)
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
