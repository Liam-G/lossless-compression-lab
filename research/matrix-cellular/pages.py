"""Pipeline B on data that really is two-dimensional: rendered manual pages (1 bit per pixel, 1728 px wide).

For each page M (H x 1728 bits, 1 = black):
    rank-k GF(2) factors   M = U V xor E                  (k = 1, 2, 4, 8)
    reverse automaton      every 8 x 8 block run backwards by pipeline B's rule, sparsest state kept
    scanline XOR           E = M xor (M shifted down one row)       (the transform of chapter 4)
Each result is costed two ways: the order-0 combinatorial cost of its bits,
    L = log2(n + 1) + log2 C(n, m)            (n bits, m ones),
plus the side information (U, V, step counts), and the real size of the stream through xz -9e (stream and side
information compressed together) and through JBIG (the fax standard's lossless bilevel coder, which models each
pixel from its 2-D neighbourhood; side information added after xz).
Every transform is inverted and compared with the page.

Usage: python3 pages.py <raster> <documents.json> <name> <out.json> [--pages 3]
       python3 pages.py <raster> <documents.json> <name> --figure     (crops of one page, report/figures/page-transforms-*)
"""
import argparse
import json
import lzma
import math
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from pipeline import fit, to_blocks, from_blocks, reverse_search, forward, mask_cost_bits


def jbig_bytes(grid):
    h, w = grid.shape
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "p.pbm"
        f.write_bytes(f"P4\n{w} {h}\n".encode() + np.packbits(grid, axis=1).tobytes())
        out = subprocess.run(["pbmtojbg", "-q", str(f)], capture_output=True, check=True).stdout
    return len(out)


def xz_bytes(blob):
    return len(lzma.compress(blob, preset=9 | lzma.PRESET_EXTREME))


def measure(name, grid, side_bits=0, side_blob=b""):
    return {"stream": name, "ones": int(grid.sum()),
            "order0_bits": round(mask_cost_bits(grid) + side_bits, 1),
            "xz": xz_bytes(np.packbits(grid, axis=1).tobytes() + side_blob),
            "jbig": jbig_bytes(grid) + (xz_bytes(side_blob) if side_blob else 0),   # side information xz-compressed
            "side_xz": xz_bytes(side_blob) if side_blob else 0}


def page_study(m):
    h, w = m.shape
    rows = [measure("page as is", m)]
    for k in (1, 2, 4, 8):
        u, v, e = fit(m, k)
        assert np.array_equal(((u.astype(np.int64) @ v) % 2).astype(np.uint8) ^ e, m)
        side = np.packbits(u).tobytes() + np.packbits(v).tobytes()
        rows.append(measure(f"rank-{k} factors: E", e, side_bits=k * (h + w), side_blob=side))
    blocks, h8 = to_blocks(m)
    seeds, steps = reverse_search(blocks)
    assert np.array_equal(forward(seeds, steps), blocks)
    ca = m.copy()
    ca[:h8] = from_blocks(seeds, h8, w)
    step_blob = steps.astype(np.uint8).tobytes()
    moved = int((steps > 0).sum())
    # step counts: which blocks moved (combinatorial cost) + 8 bits for each moved block's count
    step_bits = mask_cost_bits(steps > 0) + 8 * moved
    rows.append(measure("reverse automaton: sparsest blocks", ca, side_bits=step_bits,
                        side_blob=step_blob) | {"blocks_moved": moved, "blocks": len(steps)})
    x = m.copy()
    x[1:] ^= m[:-1]
    back = x.copy()
    for r in range(1, h):
        back[r] ^= back[r - 1]
    assert np.array_equal(back, m)
    rows.append(measure("scanline XOR (row above)", x))
    return rows


def page_figure(m, top=300, left=150, h=180, w=420):
    """Same crop of the page, as is and after each transform (black = 1)."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "report"))
    from charts import render
    _, _, e4 = fit(m, 4)
    blocks, h8 = to_blocks(m)
    seeds, _ = reverse_search(blocks)
    ca = m.copy()
    ca[:h8] = from_blocks(seeds, h8, m.shape[1])
    x = m.copy()
    x[1:] ^= m[:-1]
    crops = [("page as is", m), ("rank-4 GF(2) residual E", e4), ("reverse automaton (sparsest 8×8 states)", ca),
             ("scanline XOR (row above)", x)]

    def draw(fig, ax, t):
        ax.remove()
        for i, (name, g) in enumerate(crops):
            a = fig.add_subplot(2, 2, i + 1)
            c = g[top:top + h, left:left + w]
            a.imshow(c, cmap="gray_r" if t["surface"] == "#ffffff" else "gray", vmin=0, vmax=1,
                     interpolation="nearest")
            a.set_title(f"{name}: {int(c.sum()):,} black of {c.size:,}", fontsize=9, color=t["text"])
            a.set_xticks([])
            a.set_yticks([])
            for sp in a.spines.values():
                sp.set_color(t["muted"])
        fig.subplots_adjust(left=0.01, right=0.99, top=0.94, bottom=0.01, wspace=0.04, hspace=0.16)

    render("page-transforms", draw, size=(10, 4.9), tight=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raster")
    ap.add_argument("documents")
    ap.add_argument("name")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--figure", action="store_true")
    ap.add_argument("--pages", type=int, default=3)
    ap.add_argument("--skip", type=int, default=5, help="skip the first pages (covers, blank)")
    a = ap.parse_args()
    doc = json.loads(Path(a.documents).read_text())[a.name]
    w = doc["width_bits"]
    heights = [hh for book in doc["books"] for hh in book["page_heights"]]
    raw = Path(a.raster).read_bytes()
    pos, pages = 0, []
    for i, hh in enumerate(heights[: a.skip + a.pages]):
        size = hh * w // 8
        if i >= a.skip:
            grid = np.unpackbits(np.frombuffer(raw[pos:pos + size], np.uint8)).reshape(hh, w)
            if a.figure:
                page_figure(grid)
                return
            pages.append({"page": i, "height": hh, "width": w, "results": page_study(grid)})
            print(json.dumps(pages[-1]), flush=True)
        pos += size
    Path(a.out).write_text(json.dumps({"input": a.name, "pages": pages}, indent=1))


if __name__ == "__main__":
    main()
