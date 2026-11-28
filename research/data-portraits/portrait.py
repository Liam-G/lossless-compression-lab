"""Data portraits: what 64 KiB of each kind of file looks like, and where the record archive is not random.

1. Byte map. 65,536 bytes laid along a Hilbert curve on a 256 x 256 grid (neighbouring bytes stay
   neighbouring pixels, and every 256 consecutive bytes fill one 16 x 16 square). Colour = byte class:
   0x00, 0xFF, printable ASCII, control, high (128-254).
2. Entropy map. Same layout; each 16 x 16 square is coloured by the order-0 entropy of its 256 bytes,
       H0 = -sum_b p_b log2 p_b      (at most log2 256 = 8; a random 256-byte window gives about 7.2).
3. Archive profile. The whole Neif archive (a Hutter Prize entry, 89 MB) in 1 MiB windows: the entropy deficit 8 - H0 of each window,
   divided by the deficit expected from pure chance for N uniform random bytes,
       E[8 - H0] ~ (256 - 1) / (2 N ln 2)          (1.75e-4 bits/byte for N = 2^20).
   (2 N ln 2)(8 - H0) is approximately chi-square with 255 degrees of freedom, so for random bytes the
   ratio is 1 +- 0.089 (one standard deviation). A window far above the band holds structure.

Usage: python3 portrait.py <out-data.json>   (reads inputs from runs/, writes report/figures/portrait-*)
"""
import json
import lzma
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "report"))
from charts import render, style  # noqa: E402

N = 65536
RAW = ROOT / "runs/large/raw"
EXT = ROOT / "runs/external"
CORPUS = ROOT.parent / "corpus"

# (label, path, offset)  - 64 KiB from the middle of each file unless an offset is given
PANELS = [
    ("Wikipedia text (enwik8)", CORPUS / "enwik8/enwik8", 10_000_000),
    ("Weather table (NOAA)", RAW / "noaa-2020-prefix", None),
    ("Forest table (Covertype)", RAW / "covertype-prefix", None),
    ("Program archive (Samba)", RAW / "samba", None),
    ("Photo, grey levels", RAW / "luma-jake", None),
    ("xz output of text", None, None),
    ("Hutter entry archive (Neif)", EXT / "neif-archive9", None),
    ("Random bytes", None, None),
]


def hilbert_xy(n, d):
    """Vectorised Hilbert-curve index -> (x, y) on an n x n grid (n a power of 2)."""
    x = np.zeros_like(d)
    y = np.zeros_like(d)
    t = d.copy()
    s = 1
    while s < n:
        rx = 1 & (t // 2)
        ry = 1 & (t ^ rx)
        swap = ry == 0
        flip = swap & (rx == 1)
        x = np.where(flip, s - 1 - x, x)
        y = np.where(flip, s - 1 - y, y)
        x, y = np.where(swap, y, x), np.where(swap, x, y)
        x += s * rx
        y += s * ry
        t //= 4
        s *= 2
    return x, y


XS, YS = hilbert_xy(256, np.arange(N))


def sample(label, path, offset):
    if label == "Random bytes":
        return np.random.default_rng(20261128).integers(0, 256, N, dtype=np.uint8).tobytes()
    if label == "xz output of text":
        text = (CORPUS / "enwik8/enwik8").read_bytes()[:2_000_000]
        return lzma.compress(text, preset=9)[100_000:100_000 + N]
    size = path.stat().st_size
    start = size // 2 if offset is None else offset
    with path.open("rb") as f:
        f.seek(start)
        return f.read(N)


def h0(b):
    c = np.bincount(np.frombuffer(b, np.uint8), minlength=256)
    p = c[c > 0] / len(b)
    return float(-(p * np.log2(p)).sum())


def classes(b):
    a = np.frombuffer(b, np.uint8)
    cls = np.full(N, 3)                               # high 128..254
    cls[(a >= 32) & (a < 127)] = 1                    # printable ASCII
    cls[((a > 0) & (a < 32)) | (a == 127)] = 2        # control
    cls[a == 0] = 0
    cls[a == 255] = 4
    grid = np.zeros((256, 256), int)
    grid[YS, XS] = cls
    return grid


def entropy_grid(b):
    a = np.frombuffer(b, np.uint8).reshape(-1, 256)
    ent = np.empty(len(a))
    for i, w in enumerate(a):
        c = np.bincount(w, minlength=256)
        p = c[c > 0] / 256
        ent[i] = -(p * np.log2(p)).sum()
    grid = np.zeros((256, 256))
    grid[YS, XS] = np.repeat(ent, 256)
    return grid


def portraits(data):
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch

    samples = [(label, sample(label, p, o)) for label, p, o in PANELS]
    stats = []
    for label, b in samples:
        xz = len(lzma.compress(b, preset=9 | lzma.PRESET_EXTREME))
        stats.append({"label": label, "H0": round(h0(b), 3), "xz_bits_per_byte": round(8 * xz / N, 3)})
    data["panels"] = stats

    def grid_of(b):
        g = np.zeros((256, 256), np.uint8)
        g[YS, XS] = np.frombuffer(b, np.uint8)
        return g

    def panels(fig, t, image, cmap, vmax, label, titles):
        ims = None
        for k, ((name, b), s) in enumerate(zip(samples, stats)):
            a = fig.add_subplot(2, 4, k + 1)
            ims = a.imshow(image(b), cmap=cmap, vmin=0, vmax=vmax, interpolation="nearest")
            a.set_title(titles(name, s), fontsize=8.5, color=t["text"])
            a.set_xticks([])
            a.set_yticks([])
        fig.subplots_adjust(left=0.02, right=0.98, top=0.92, bottom=0.14, hspace=0.28, wspace=0.06)
        cax = fig.add_axes([0.25, 0.06, 0.5, 0.022])
        cb = fig.colorbar(ims, cax=cax, orientation="horizontal")
        cb.set_label(label, color=t["text"], fontsize=9)
        cb.ax.tick_params(colors=t["muted"], labelcolor=t["text"])

    def byte_map(fig, ax, t):
        ax.remove()
        panels(fig, t, grid_of, "cividis", 255, "byte value (0-255); bytes follow a Hilbert curve, so neighbours stay neighbours",
               lambda n, s: f"{n}\nH0 {s['H0']:.2f} · xz {s['xz_bits_per_byte']:.2f} bits/byte")

    def ent_map(fig, ax, t):
        ax.remove()
        panels(fig, t, entropy_grid, "cividis", 8,
               "order-0 entropy of each 256-byte square, bits per byte (random 256 bytes give about 7.2)",
               lambda n, s: n)

    render("portrait-bytes", byte_map, size=(11, 6.6), tight=False)
    render("portrait-entropy", ent_map, size=(11, 6.6), tight=False)


def archive_profile(data):
    window = 1 << 20
    chance = 255 / (2 * window * math.log(2))
    rows = []
    with (EXT / "neif-archive9").open("rb") as f:
        k = 0
        while True:
            b = f.read(window)
            if len(b) < 4096:
                break
            xz = len(lzma.compress(b, preset=6))
            exp = 255 / (2 * len(b) * math.log(2))
            rows.append({"window": k, "bytes": len(b), "deficit": 8 - h0(b), "chance": exp,
                         "times_chance": round((8 - h0(b)) / exp, 3), "xz_ratio": round(xz / len(b), 6)})
            k += 1
    data["archive_profile"] = {"window_bytes": window, "chance_deficit": chance, "rows": rows}

    def draw(fig, ax, t):
        x = [r["window"] for r in rows]
        y = [r["times_chance"] for r in rows]
        band = 2 * math.sqrt(2 / 255)          # 2 standard deviations of chi-square(255) / 255
        ax.axhspan(1 - band, 1 + band, color=t["neutral"], alpha=0.4, linewidth=0)
        ax.axhline(1, color=t["muted"], linewidth=1, linestyle="--")
        ax.plot(x, y, color=t["ours"], linewidth=1.6, marker="o", markersize=3)
        ax.set_ylim(0, max(2.0, max(y) * 1.15))
        ax.text(0, 1 + band + 0.04, "grey band: where 95% of random files of the same length fall", fontsize=8.5,
                color=t["muted"])
        ax.set_xlabel("position in the Neif archive (MiB); one point per 1 MiB window")
        ax.set_ylabel("entropy deficit ÷ chance level")
        style(ax, t, grid_axis="y")

    render("archive-profile", draw, size=(9, 3.6))


def main():
    out = Path(sys.argv[1])
    data = {}
    portraits(data)
    archive_profile(data)
    out.write_text(json.dumps(data, indent=1))
    worst = max(data["archive_profile"]["rows"], key=lambda r: r["deficit"])
    print(json.dumps(data["panels"], indent=1))
    print("archive windows", len(data["archive_profile"]["rows"]), "largest deficit", worst)


if __name__ == "__main__":
    main()
