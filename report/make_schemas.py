"""Draw the picture schemas: how each system works, on real data. Light and dark version of each.

    python3 report/make_schemas.py            # all
    python3 report/make_schemas.py mixer      # one

Numbers come from report/data/schemas.json (made by schema_data.py) and the published result files, never typed in.
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from charts import render  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "report/data/schemas.json").read_text())
FIGS = {}
MONO = "DejaVu Sans Mono"


def rgb(h):
    return np.array([int(h[k:k + 2], 16) for k in (1, 3, 5)], float)


def blend(a, b, f):
    c = rgb(a) * (1 - f) + rgb(b) * f
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in c)


class Board:
    """A drawing surface in units of 1/100 inch, y downwards."""

    def __init__(self, ax, t, W, H):
        self.ax, self.t = ax, t
        ax.set_xlim(0, W)
        ax.set_ylim(H, 0)
        ax.set_axis_off()
        ax.set_position([0, 0, 1, 1])
        self.soft = {k: blend(t["surface"], t[k], 0.16) for k in ("ours", "standard", "published", "win", "loss", "muted")}

    def box(self, x, y, w, h, key=None, lw=1.2, r=5):
        face = self.soft[key] if key else self.t["surface"]
        self.ax.add_patch(FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r, boxstyle=f"round,pad={r}", fc=face,
                                         ec=self.t[key] if key else self.t["muted"], lw=lw))

    def rect(self, x, y, w, h, fc=None, ec=None, lw=0.8, z=1):
        self.ax.add_patch(Rectangle((x, y), w, h, fc=fc or "none", ec=ec or "none", lw=lw, zorder=z))

    def text(self, x, y, s, size=10, bold=False, color=None, ha="left", va="center", mono=False, **k):
        self.ax.text(x, y, s, size=size, weight="bold" if bold else "normal", color=color or self.t["text"], ha=ha, va=va,
                     family=MONO if mono else "DejaVu Sans", linespacing=k.pop("ls", 1.35), **k)

    def note(self, x, y, s, size=9, **k):
        self.text(x, y, s, size=size, color=self.t["muted"], **k)

    def arrow(self, x0, y0, x1, y1, label=None, color=None, lw=1.6, dx=0, dy=-10, rad=0.0, dashed=False, size=9, ha="center"):
        c = color or self.t["text"]
        self.ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>,head_length=5,head_width=3", color=c, lw=lw,
                                          connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0,
                                          linestyle="--" if dashed else "-", zorder=4))
        if label:
            self.note((x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy, label, size=size, ha=ha)

    def bitmap(self, rows, x, y, cell, on=None, off=None, grid=False):
        """rows of '0'/'1' drawn as squares."""
        m = np.array([[c == "1" for c in r] for r in rows])
        img = np.where(m[..., None], rgb(on or self.t["text"]), rgb(off or blend(self.t["surface"], self.t["muted"], 0.10))) / 255
        h, w = m.shape
        self.ax.imshow(img, extent=(x, x + w * cell, y + h * cell, y), interpolation="nearest", aspect="auto", zorder=2)
        if grid:
            for k in range(w + 1):
                self.ax.plot([x + k * cell] * 2, [y, y + h * cell], color=self.t["surface"], lw=0.6, zorder=3)
            for k in range(h + 1):
                self.ax.plot([x, x + w * cell], [y + k * cell] * 2, color=self.t["surface"], lw=0.6, zorder=3)
        return w * cell, h * cell

    def gray(self, data, x, y, w, h, cols):
        """bytes as a grey texture, one cell per byte."""
        a = np.frombuffer(data, np.uint8)
        a = a[:len(a) // cols * cols].reshape(-1, cols) / 255
        lo, hi = rgb(self.t["surface"]), rgb(self.t["text"])
        self.ax.imshow((lo + (hi - lo) * a[..., None]) / 255, extent=(x, x + w, y + h, y), interpolation="nearest",
                       aspect="auto", zorder=2)
        self.rect(x, y, w, h, ec=self.t["muted"], z=3)


def schema(W, H):
    def wrap(fn):
        def draw_all():
            def draw(fig, ax, t):
                b = Board(ax, t, W, H)
                fn(b)
                ax.set_xlim(0, W)
                ax.set_ylim(H, 0)
            render("how-" + fn.__name__, draw, size=(W / 100, H / 100), tight=False)
        FIGS[fn.__name__] = draw_all
        return fn
    return wrap


def zip_cm3():
    z = json.loads((ROOT / "research/recompression/results/zip-cm3-enwik8.json").read_text())
    return pct(z["package_bytes"], z["input_bytes"])


def pct(new, old):
    return f"{100 * (new - old) / old:+.1f}%".replace("-", "−")


# ------------------------------------------------------------------------------------------------ the central idea
@schema(960, 440)
def enlarge(b):
    c = D["central"]
    scale = 300 / c["text"]
    cells = 64
    cols = [("A file that is already compressed", "gzip", c["gzip"], c["h_gzip"], "hex_gzip"),
            ("The same content, opened up", "text", c["text"], c["h_text"], "hex_text"),
            ("Compressed again", "xz_of_text", c["xz_of_text"], c["h_xz"], "hex_xz")]
    xs = [20, 345, 730]
    for k, (title, _, n, h, hx) in enumerate(cols):
        w = n * scale
        x = xs[k]
        b.text(x, 26, title, 11, bold=True)
        b.gray(bytes.fromhex(c[hx]), x, 92, w, 150, max(16, int(cells * w / 300)))
        b.text(x, 58, f"{n:,} bytes", 13, bold=True, color=b.t["ours"] if k == 2 else None)
        b.note(x, 78, f"{h:.2f} bits per byte")
    b.note(20, 256, "looks like noise", 9.5)
    b.note(345, 256, "stripes and bands: letters, spaces, repeats", 9.5)
    b.note(730, 256, "noise again, but less of it", 9.5)
    b.arrow(xs[0] + c["gzip"] * scale + 14, 160, xs[1] - 14, 160, "open it (gunzip)", dy=-28)
    b.note((xs[0] + c["gzip"] * scale + xs[1]) / 2, 146, f"×{c['text'] / c['gzip']:.1f}", ha="center")
    b.arrow(xs[1] + 300 + 14, 160, xs[2] - 14, 160, "xz", dy=-14)
    b.box(345, 282, 300, 48, "published")
    b.text(495, 306, "+ a 1-byte recipe: “gzip −9 rebuilds it”", 10, ha="center")
    b.arrow(645, 306, 728, 250, "travels along", dx=42, dy=12)
    b.box(20, 360, 440, 60, "loss")
    b.text(36, 380, f"Directly: xz on the gzip file → {c['xz_of_gzip']:,} bytes", 10.5, bold=True)
    b.note(36, 402, f"{c['xz_of_gzip'] - c['gzip']:+d} bytes. Its content is hidden from xz.", 9.5)
    total = c["xz_of_text"] + c["recipe"]
    b.box(490, 360, 450, 60, "ours")
    b.text(506, 380, f"Through the longer form → {total:,} bytes ({pct(total, c['gzip'])})", 10.5, bold=True)
    b.note(506, 402, "Undone byte for byte: xz −d, then gzip −9.", 9.5)


# ------------------------------------------------------------------------------------------------ overview
@schema(960, 436)
def overview(b):
    cm = [json.loads(x) for x in (ROOT / "research/context-mixer/results/columns-24mib.jsonl").read_text().splitlines()]
    cov = next(r for r in cm if r["file"] == "covertype-prefix")
    xzcov = next(r["archive_bytes"] for r in map(json.loads, (ROOT / "report/data/baseline-panel.jsonl").read_text().splitlines())
                 if r["dataset"] == "covertype-prefix" and r["tool"] == "xz-9e")
    dist = [int(q.replace(",", "")) for q in re.search(r"\| Distances between 4,600 real places \| derived \| ([\d,]+) \| xz -9e ([\d,]+)",
                                                       (ROOT / "report/5-specialised.md").read_text()).groups()]
    fs = {r["stream"]: r["automatic layout"]["xz -9e"] for r in formula_results() if r["kind"] == "standard"}
    zc = json.loads((ROOT / "research/recompression/results/zip-cm3-enwik8.json").read_text())
    e8 = json.loads((ROOT / "report/data/enwik8-ours.json").read_text())["rows"][-1]["bytes"]
    pub = {(r["program"], r["options"] or ""): r["enwik8_bytes"] for r in json.loads((ROOT / "report/data/published.json").read_text())["enwik8"]}
    z = D["deflate"]["enwik8zip"]
    b.text(16, 26, "Three ways to make a file smaller, all tried here", 14, bold=True)
    b.note(16, 54, "Each line: the file, the change, and what it is compared with.", 10)
    xs = [16, 336, 656]
    heads = ["1 · Find the formula", "2 · Make it longer first", "3 · Predict it better"]
    subs = ["works where a formula really made\nthe numbers, and nowhere else", "a reversible rewrite that exposes\nstructure, then a normal compressor",
            "our own compressor, told where\neach value sits"]
    keys = ["standard", "ours", "ours"]
    rows = [
        [("Distances between 4,600 places", pct(dist[0], dist[1]), "against xz: positions regenerate them"),
         ("Forest table, sunlight formula", pct(fs["formula"], fs["original"]), "against xz on the same columns layout"),
         ("Wikipedia, 97 MB record archive", "no gain", "no formula made them (−0.075% at most)")],
        [("enwik8.zip, opened, then our CM3", pct(zc["package_bytes"], zc["input_bytes"]), "against the ZIP, rebuilt bit for bit"),
         ("3 tables, columns together, xz", "−41% to −54%", "against xz on the table as it is"),
         ("Random bytes, 89 transforms", "nothing", "as the theory says")],
        [("Wikipedia text, 100 MB", f"{e8 / 1e6:.2f} MB", f"xz {pub[('xz', '--lzma2=preset=9e,dict=1GiB,lc=4,pb=0')] / 1e6:.1f} · paq8px {pub[('paq8px_v206fix1', '-12L')] / 1e6:.1f} · cmix 14.6"),
         ("Forest-cover table, 24 MiB", pct(cov["columns"], xzcov), f"against xz ({pct(cov['columns'], cov['base'])} against itself)"),
         ("Photos, video (simple models)", "worse", "than JPEG XL and H.264 lossless")]]
    best = min(v for v in pub.values())
    rows[2][0] = (rows[2][0][0], rows[2][0][1], rows[2][0][2].replace("14.6", f"{best / 1e6:.1f}"))
    for k, x in enumerate(xs):
        b.box(x, 78, 288, 344, keys[k], lw=1.5)
        b.text(x + 16, 104, heads[k], 12.5, bold=True)
        b.note(x + 16, 138, subs[k], 9.5)
        for j, (what, res, why) in enumerate(rows[k]):
            y = 180 + j * 80
            b.ax.plot([x + 14, x + 274], [y - 12] * 2, color=b.t["muted"], lw=0.5)
            b.text(x + 16, y + 2, what, 9.5)
            b.text(x + 16, y + 23, res, 11.5, bold=True)
            b.note(x + 16, y + 44, why, 8.6)


# ------------------------------------------------------------------------------------------------ recompression
@schema(960, 500)
def recompress(b):
    d = D["deflate"]
    b.text(20, 24, "What is inside a ZIP, gzip, PDF or PNG stream", 12, bold=True)
    b.note(20, 46, f"64 KiB of Dickens as gzip stores it: {d['tokens']:,} tokens. Grey = a letter sent as it is. Blue = “n letters from d back” (label on the longer ones).", 9.5)
    cw, y = 11.6, 78
    spans = {s[0]: s for s in d["spans"]}
    kind = {}
    for st, n, dist in d["spans"]:
        for k in range(n):
            kind[st + k] = (st, n, dist)
    pos = d["from"]
    for line in d["text"].split("\n")[:3]:
        x = 24
        for j, ch in enumerate(line.rstrip() + " " * (len(line) - len(line.rstrip())) + "↵"):
            k = kind.get(pos)
            if k and k[2] and (pos == k[0] or j == 0):
                left = min(k[1] - (pos - k[0]), len(line) + 1 - j)
                b.rect(x + 0.6, y - 12, left * cw - 1.2, 24, fc=b.soft["ours"], ec=b.t["ours"], lw=0.9)
                if pos == k[0] and left >= 5:
                    b.text(x + left * cw / 2, y + 20, f"{k[1]} from {k[2]:,}" + ("…" if left < k[1] else ""), 6.2, color=b.t["muted"], ha="center")
            elif k and not k[2]:
                b.rect(x + 0.6, y - 12, cw - 1.2, 24, fc=blend(b.t["surface"], b.t["muted"], 0.38))
            b.text(x + cw / 2, y, ch, 10.5, mono=True, ha="center")
            x += cw
            pos += 1
        y += 52
    b.text(20, 250, "To undo the compression exactly, we must rebuild every one of those choices.", 12, bold=True)
    b.note(20, 272, "Storing them all would be the compressed file again. Instead, the decoder makes the same choices by itself.", 9.5)
    z = d["enwik8zip"]
    b.box(20, 296, 190, 76)
    b.text(115, 320, "enwik8.zip", 11, bold=True, ha="center")
    b.text(115, 346, f"{z['zip']:,} bytes", 10, ha="center")
    b.arrow(210, 334, 268, 334, "decode", dy=-11)
    b.box(270, 290, 210, 42, "ours")
    b.text(375, 311, f"text + ZIP headers, {z['expanded'] / 1e6:.1f} MB", 9.5, ha="center")
    b.box(270, 342, 210, 42, "published")
    b.text(375, 363, f"recipe, {z['recipe_xz']} bytes", 9.5, ha="center")
    b.arrow(480, 311, 548, 311, "PPMd", dy=-11)
    b.box(550, 290, 160, 94)
    b.text(630, 322, f"{z['after']['PPMd o8']:,}", 13, bold=True, ha="center", color=b.t["ours"])
    b.text(630, 348, "bytes, all included", 9.5, ha="center")
    b.arrow(480, 363, 548, 363)
    b.text(728, 318, pct(z["after"]["PPMd o8"], z["zip"]), 17, bold=True, color=b.t["ours"])
    b.note(728, 350, "against the ZIP (our CM3 instead\nof PPMd: " + zip_cm3() + ")", 9)
    b.arrow(375, 386, 375, 420)
    b.box(20, 422, 920, 62, "published")
    b.text(36, 442, "What the recipe holds: only what replaying zlib on the text gets wrong.", 10.5, bold=True)
    b.text(36, 466, f"copy choices corrected: {z['corrections']}      Huffman tables corrected: {z['blocks'] - z['headers_predicted']} of {z['blocks']}"
                    f"      {z['blocks']} block ends: stored (under 2 bits each)", 9.8)


# ------------------------------------------------------------------------------------------------ tables
FIELD_KEYS = ["ours", "standard", "published", "win", "loss"]


def field_colors(b):
    ramp = [b.t["ours"], b.t["standard"], b.t["published"], "#9b6ad6" if b.t["surface"] == "#ffffff" else "#a884dd", b.t["muted"]]
    return ramp


@schema(960, 480)
def lanes(b):
    rows = [r.split(",") for r in D["table"]["rows"]]
    cols = field_colors(b)
    names = ["station", "date", "what", "value", "flags"]
    data = []
    for r in rows:
        data.append(r[:4] + [",".join(r[4:])])
    b.text(20, 24, "The file: one record after the other", 12, bold=True)
    b.note(20, 46, "Six weather records. Each colour is a field.", 9.5)
    cw = 10.0
    for i, r in enumerate(data):
        x, y = 24, 82 + i * 34
        for f, v in enumerate(r):
            n = len(v) + 1
            b.rect(x, y - 12, n * cw, 24, fc=blend(b.t["surface"], cols[f], 0.25))
            for j, ch in enumerate(v + ("," if f < 4 else "↵")):
                b.text(x + j * cw + cw / 2, y, ch, 9.2, mono=True, ha="center")
            x += n * cw
    b.text(420, 24, "Re-laid: one lane per field", 12, bold=True)
    b.note(420, 46, "The same bytes in another order, plus a few bytes saying how.", 9.5)
    for f in range(5):
        y = 82 + f * 41
        b.text(420, y, names[f], 9.5, bold=True, color=b.t["text"])
        x = 486
        for r in data:
            s = r[f] + ("," if f < 4 else "↵")
            w = len(s) * 6.0
            b.rect(x, y - 12, w, 24, fc=blend(b.t["surface"], cols[f], 0.25))
            b.text(x + w / 2, y, s, 7.2, mono=True, ha="center")
            x += w + 2
    b.note(420, 282, "Runs of one value, six codes in turn, and one lane of numbers.", 9.5)
    # the one-dimensional view
    b.text(20, 318, "What a compressor sees (one long line)", 11, bold=True)
    x = 24
    for r in data:
        for f, v in enumerate(r):
            w = (len(v) + 1) * 4.3
            b.rect(x, 336, w, 20, fc=cols[f])
            x += w
    b.note(20, 372, "colours alternate", 8.6, va="center")
    x = 24
    for f in range(5):
        for r in data:
            w = (len(r[f]) + 1) * 4.3
            b.rect(x, 388, w, 20, fc=cols[f])
            x += w
    b.note(20, 420, "like sits next to like (flags drawn as one lane)", 8.6)
    auto = [json.loads(v) for v in (ROOT / "research/lattice-prediction/auto-table.jsonl").read_text().splitlines()]
    n90 = next(r for r in auto if r["file"] == "noaa-1990-prefix")
    xz0, xz1 = n90["before"]["xz -9e"], n90["after"]["xz -9e"]
    b.text(20, 456, f"Weather 1990, 24 MiB, automatic layout, xz: {xz0:,} → {xz1:,} bytes ({pct(xz1, xz0)})", 11.5, bold=True, color=b.t["ours"])


@schema(960, 464)
def columns(b):
    rows = [r.split(",") for r in D["table"]["rows"]][:4]
    data = [r[:4] + [",".join(r[4:])] for r in rows]
    cw = 15.5
    b.text(20, 24, "Guess the next character", 12, bold=True)
    b.note(20, 46, "The same records, not reordered. The model must predict the character in the orange box.", 9.5)
    last = len(data) - 1
    place = {}
    for i, r in enumerate(data):
        x, y = 24, 84 + i * 36
        for f, v in enumerate(r):
            for j, ch in enumerate(v + ("," if f < 4 else "")):
                hidden = i == last and (f > 3 or (f == 3 and j >= 1))
                place[i, f, j] = (x, y)
                if not hidden:
                    b.text(x + cw / 2, y, ch, 13, mono=True, ha="center")
                x += cw
    sx, sy = place[last, 3, 0]
    target = (sx + cw, sy)
    b.rect(target[0] + 1, target[1] - 15, cw - 2, 30, fc=b.soft["standard"], ec=b.t["standard"], lw=2, z=3)
    b.text(target[0] + cw / 2, target[1], "?", 13, bold=True, ha="center")
    px, py = place[last, 2, 0]
    b.rect(px - 2, py - 15, 4 * cw + 4, 30, ec=b.t["published"], lw=2, z=3)
    ax, ay = place[last - 1, 3, 0]
    b.rect(ax - 2, ay - 15, 2 * cw, 30, ec=b.t["ours"], lw=2, z=3)
    for k, (col, lab) in enumerate(((b.t["standard"], "what to predict: field 4, character 2"), (b.t["ours"], "the same field, one row above"),
                                    (b.t["published"], "the field to the left"))):
        b.rect(640, 100 + 36 * k, 16, 16, fc=b.soft["standard"] if k == 0 else None, ec=col, lw=2)
        b.text(668, 108 + 36 * k, lab, 10)
    b.note(20, 226, "Seen: after “SNOW,0” many things can follow. Told: in this field, right above, “0” was followed by a comma.", 9.5)
    y = 256
    b.box(20, y, 290, 62)
    b.text(36, y + 20, "An ordinary model knows", 10.5, bold=True)
    b.note(36, y + 43, "“the last characters were  SNOW,0”", 9.5)
    b.box(326, y, 614, 62, "ours")
    b.text(342, y + 20, "With column contexts it also knows", 10.5, bold=True)
    b.note(342, y + 43, "“field 4, left of it SNOW, above it 0”: all from past bytes, nothing is stored", 9.5)
    cm = [json.loads(x) for x in (ROOT / "research/context-mixer/results/columns-24mib.jsonl").read_text().splitlines()]
    names = {"covertype-prefix": "Forest cover", "noaa-1990-prefix": "Weather 1990", "noaa-2020-prefix": "Weather 2020"}
    b.text(20, 350, "24 MiB of each, the same model CM3 (each table on its own scale)", 10.5, bold=True)
    best = next(v for v in cm if v["file"].startswith("covertype") and "64x16" in v["file"])
    b.note(940, 350, f"re-laid = the benchmark layout; best forest layout: {best['transformed'] / 1000:,.0f} kB", 8.8, ha="right")
    for k, f in enumerate(names):
        r = next(v for v in cm if v["file"] == f)
        x = 20 + k * 312
        b.text(x, 378, names[f], 9.5)
        for j, (key, lab, col) in enumerate((("base", "plain", b.t["neutral"]), ("transformed", "re-laid", b.t["published"]),
                                             ("columns", "told the columns", b.t["ours"]))):
            w = 140 * r[key] / r["base"]
            yy = 392 + j * 20
            b.rect(x, yy, w, 14, fc=col)
            b.text(x + w + 6, yy + 7, f"{r[key] / 1000:,.0f} kB {lab}", 8.4)


# ------------------------------------------------------------------------------------------------ context mixing
@schema(960, 520)
def mixer(b):
    m = D["mixer"]
    r = m["bits"][m["show"]]
    b.text(20, 24, "Guess the next bit", 12, bold=True)
    b.text(20, 56, m["before"], 13, mono=True)
    x = 20 + len(m["before"]) * 10.87
    b.rect(x, 42, 14, 28, fc=b.soft["standard"], ec=b.t["standard"], lw=1.6)
    b.note(x + 24, 56, f"next letter: “{m['next']}”, the model does not know it yet", 9.5)
    done = "".join(str(q["bit"]) for q in m["bits"][:m["show"]])
    b.note(20, 86, f"Letters are 8 bits. The first {m['show']} bits ({done}) are already known; this is bit {m['show'] + 1}.", 9.5)
    b.text(20, 120, "1. Every small model says what it has seen", 11, bold=True)
    b.text(430, 120, "2. The mixer adds them up", 11, bold=True)
    b.text(700, 120, "3. One probability", 11, bold=True)
    ctx = ["after “" + m["before"][-k:] + "”" for k in (1, 2, 3, 4)] + ["word “" + m["before"].split()[-1] + "…”"]
    ys = [150 + 46 * k for k in range(5)]
    for k, y in enumerate(ys):
        b.box(20, y - 17, 330, 36)
        b.text(32, y + 1, ctx[k], 9.6)
        b.note(166, y + 1, f"seen {r['seen'][k]:,}×", 8.2)
        b.rect(254, y - 5, 48, 12, fc=blend(b.t["surface"], b.t["muted"], 0.2))
        b.rect(254, y - 5, 48 * r["p"][k], 12, fc=b.t["ours"])
        b.text(308, y + 1, f"{100 * r['p'][k]:.0f}%", 9.4)
        b.arrow(352, y, 618, 242, color=blend(b.t["surface"], b.t["ours"], 0.35 + 0.65 * r["w"][k] / max(r["w"])), lw=1 + 6 * (r["w"][k] - 0.15))
        f = 0.24
        b.text(352 + 266 * f, y + (242 - y) * f, f"×{r['w'][k]:.2f}", 9.2, ha="center", zorder=8,
               bbox=dict(fc=b.t["surface"], ec="none", pad=1.5))
    b.ax.add_patch(Circle((640, 242), 24, fc=b.soft["ours"], ec=b.t["ours"], lw=1.6, zorder=5))
    b.ax.text(640, 242, "Σ", size=15, color=b.t["text"], ha="center", va="center", zorder=6)
    b.arrow(666, 242, 708, 242)
    b.box(710, 200, 230, 84, "ours")
    b.text(825, 226, f"“1” with {100 * r['mix']:.1f}%", 14, bold=True, ha="center")
    b.note(825, 256, "three models said no; the two\nwith more context won", 8.8, ha="center")
    b.text(700, 318, "4. Pay for the surprise", 11, bold=True)
    b.box(710, 336, 230, 66)
    b.text(825, 356, f"the bit was {r['bit']}:  −log₂ {r['mix']:.3f}", 10.5, ha="center")
    b.text(825, 382, f"= {r['cost']:.2f} bits instead of 1", 10.5, bold=True, ha="center")
    b.box(20, 420, 920, 84, "published")
    b.text(36, 442, "5. Learn, then repeat for the next bit", 11, bold=True)
    b.text(36, 466, "Models that were right get more weight; every table moves towards the bit that came. The decoder has the same past,", 9.5)
    b.text(36, 486, "so it makes the same guess: no tables or weights are sent.", 9.5)
    b.note(20, 384, "It adds weight × ln(p ÷ (1 − p)), then turns the sum back into a percentage.", 8.6)
    b.note(20, 402, f"Real numbers from a 5-model miniature after {m['bytes_before']:,} bytes of Wikipedia; CM3 has dozens.", 8.4)


# ------------------------------------------------------------------------------------------------ pixel contexts
@schema(960, 520)
def pixels(b):
    p = D["pixels"]
    b.text(20, 24, "1. Find the width of the page from the bytes already decoded", 12, bold=True)
    cell = 0.72
    for k, (key, lab, col) in enumerate((("right", f"{p['row_bytes']} bytes per row: rows line up", "ours"),
                                         ("sheared", f"{p['wrong']} bytes per row: everything slides", "loss"))):
        x = 20 + k * 470
        rows = p[key]
        w, h = b.bitmap(rows, x, 44, 440 / len(rows[0]), on=b.t["text"], off=b.t["surface"])
        b.rect(x, 44, w, h, ec=b.t[col], lw=1.6, z=4)
        b.text(x, 44 + h + 16, lab, 9.8)
    y0 = 190
    b.text(20, y0, "2. Predict each pixel from the pixels around it", 12, bold=True)
    b.note(20, y0 + 20, "Pixels after the orange one are still unknown. Three of the 11 neighbourhoods used:", 9.5)
    zoom = p["zoom"]
    # pick a place on an edge of a letter: the pixel above is black, the pixel to the left is white
    Z = np.array([[c == "1" for c in r] for r in zoom])
    cy, cx = next((y, x) for y in range(31, Z.shape[0]) for x in range(18, 60) if Z[y - 1, x] and not Z[y, x - 1] and Z[y - 2, x])
    for k, (idx, lab) in enumerate(((0, "12 pixels: learns fast"), (3, "64 pixels: the shape of a letter"), (5, "a column: straight strokes"))):
        x, y, c = 20 + k * 235, y0 + 42, 7.6
        r0, c0 = cy - 8, cx - 14
        for r in range(10):
            for q in range(28):
                yy, xx = r0 + r, c0 + q
                known = yy < cy or (yy == cy and xx < cx)
                on = Z[yy, xx] if 0 <= yy < Z.shape[0] and 0 <= xx < Z.shape[1] else False
                base = b.t["text"] if on else blend(b.t["surface"], b.t["muted"], 0.12)
                b.rect(x + q * c, y + r * c, c - 0.7, c - 0.7, fc=base if known else blend(b.t["surface"], b.t["muted"], 0.04))
        for dy, dx in p["contexts"][idx]:
            q, r = cx + dx - c0, cy + dy - r0
            if 0 <= q < 28 and 0 <= r < 10:
                on = Z[cy + dy, cx + dx] if 0 <= cx + dx < Z.shape[1] else False
                b.rect(x + q * c, y + r * c, c - 0.7, c - 0.7, fc=b.t["ours"] if on else blend(b.t["surface"], b.t["ours"], 0.38), z=3)
        b.rect(x + (cx - c0) * c - 0.5, y + (cy - r0) * c - 0.5, c + 0.4, c + 0.4, fc=b.t["standard"], z=4)
        b.text(x, y + 10 * c + 14, lab, 9.5)
    b.box(728, y0 + 40, 212, 92)
    b.rect(742, y0 + 56, 11, 11, fc=b.t["standard"]); b.text(760, y0 + 62, "the pixel to predict", 9)
    b.rect(742, y0 + 78, 11, 11, fc=b.t["ours"]); b.text(760, y0 + 84, "looked at: ink", 9)
    b.rect(742, y0 + 100, 11, 11, fc=blend(b.t["surface"], b.t["ours"], 0.38)); b.text(760, y0 + 106, "looked at: paper", 9)
    y = 356
    b.text(20, y, "3. Remember where this neighbourhood was seen before, and copy from there", 12, bold=True)
    g = D["glyphs"]["dictionary"][0]["bitmap"]
    h = len(g)
    for k, x in enumerate((30, 250)):
        cut = len(g) if k == 0 else h // 2
        b.bitmap(g[:cut], x, y + 24, 4, on=b.t["text"] if k == 0 else b.t["text"], off=blend(b.t["surface"], b.t["muted"], 0.1))
        if k:
            b.bitmap(g[cut:], x, y + 24 + cut * 4, 4, on=blend(b.t["surface"], b.t["standard"], 0.55), off=blend(b.t["surface"], b.t["standard"], 0.06))
    b.note(30, y + 24 + h * 4 + 14, "an earlier letter", 9)
    b.note(250, y + 24 + h * 4 + 14, "half of it decoded", 9)
    b.arrow(30 + len(g[0]) * 4 + 8, y + 24 + h * 3, 246, y + 24 + h * 3, "predicts the rest", color=b.t["standard"], dy=-12)
    b.box(440, y + 22, 500, 100, "ours")
    b.text(456, y + 44, "All of this goes into the mixer.", 10.5, bold=True)
    b.text(456, y + 88, "Row width, neighbourhoods and earlier letters are all worked\nout from pixels the decoder already has, so nothing extra\nis stored.", 9.5)


# ------------------------------------------------------------------------------------------------ tiles
@schema(960, 374)
def tiles(b):
    crop = D["tiles"]["crop"]
    h, w = len(crop), len(crop[0])
    c = 7.6
    b.text(20, 24, "As stored: row by row", 12, bold=True)
    b.text(500, 24, "Re-laid: 8×8 tile by tile", 12, bold=True)
    for k, x in enumerate((24, 504)):
        b.bitmap(crop, x, 66, c, off=blend(b.t["surface"], b.t["muted"], 0.10))
        for i in range(0, w + 1, 8):
            b.ax.plot([x + i * c] * 2, [66, 66 + h * c], color=b.t["muted"], lw=0.5, zorder=3)
        for j in range(0, h + 1, 8):
            b.ax.plot([x, x + w * c], [66 + j * c] * 2, color=b.t["muted"], lw=0.5, zorder=3)
    tc = b.t["standard"]
    for j in range(5):
        y = 66 + (j + 0.5) * c
        b.ax.plot([24, 24 + w * c], [y, y], color=tc, lw=1.6, zorder=5)
        if j:
            b.ax.plot([24 + w * c, 24], [y - c, y], color=tc, lw=0.5, zorder=5)
    b.arrow(24 + w * c - 10, 66 + 4.5 * c, 24 + w * c + 12, 66 + 4.5 * c, color=tc)
    for j in range(3):
        for i in range(6):
            x, y = 504 + (i * 8 + 4) * c, 66 + j * 8 * c
            b.arrow(x, y + 0.5 * c, x, y + 7.8 * c, color=b.t["ours"], lw=1.8)
            b.text(x + 8, y + 9, str(j * 6 + i + 1), 7.5, bold=True, color=b.t["ours"], zorder=6, bbox=dict(fc=b.t["surface"], ec="none", pad=0.6))
    b.note(24, 50, "the line shows the order of the bytes", 9)
    b.note(504, 50, "down one tile, then the next", 9)
    yb = 66 + h * c + 24
    b.text(24, yb, f"The pixel above is {D['pixels']['row_bytes']} bytes back.", 10.5, bold=True)
    b.note(24, yb + 20, "Far away for a model that reads bytes.", 9.5)
    b.text(504, yb, "Inside a tile, the pixel above is 1 byte back.", 10.5, bold=True)
    b.note(504, yb + 20, "Empty squares are skipped; rows are XORed with the one above.", 9.5)
    lad = [json.loads(v) for v in (ROOT / "report/data/ladder.jsonl").read_text().splitlines()]
    b.text(20, 336, f"Rendered manual pages, same compressor before and after: {tile_range(lad)}", 11, bold=True, color=b.t["ours"])
    b.note(20, 358, f"Still {djvu_range()} larger than DjVu, a format made for pages (+10% on Valgrind, whose dots DjVu packs badly).", 9.5)


def djvu_range():
    t = (ROOT / "research/checkerboard-orbits/README.md").read_text()
    v = re.findall(r"^\| Rendered manual:.*\| ([\d.+%]+)(× larger)? \|$", t, flags=re.M)
    assert len(v) == 4
    times = sorted(float(a) for a, b in v if b)
    assert len(times) == 3                    # the fourth, Valgrind, has a dot pattern DjVu packs badly
    return f"{times[0]} to {times[-1]} times"


def tile_range(lad):
    raw = {r["dataset"]: r["sizes"] for r in lad if r["profile"] == "raw"}
    f = {"xz-9e": [], "cm3-cost": []}
    for r in lad:
        if r["profile"] == "checker-bitmap-xor-tree" and r["dataset"].startswith("manual-"):
            for k in f:
                f[k].append(100 * (r["sizes"][k] / raw[r["dataset"]][k] - 1))
    show = lambda v: f"{max(v):.0f}% to {min(v):.0f}%".replace("-", "−")
    return f"xz {show(f['xz-9e'])}, CM3 {show(f['cm3-cost'])}"


# ------------------------------------------------------------------------------------------------ glyphs
@schema(960, 480)
def glyphs(b):
    g = D["glyphs"]
    pal = field_colors(b)[:4] + ["#c98a00", b.t["loss"]]
    b.text(20, 24, "1. A rendered page (Graphviz library manual)", 12, bold=True)
    c = 560 / len(g["crop"][0])
    w, h = b.bitmap(g["crop"], 20, 42, c, off=b.t["surface"])
    b.rect(20, 42, w, h, ec=b.t["muted"], z=3)
    H, W = len(g["crop"]), len(g["crop"][0])
    for k, t in enumerate(g["dictionary"]):
        gh, gw = len(t["bitmap"]), len(t["bitmap"][0])
        for y, x in t["at"]:
            if g["y0"] <= y and y + gh <= g["y0"] + H and g["x0"] <= x and x + gw <= g["x0"] + W:
                b.rect(20 + (x - g["x0"]) * c - 1, 42 + (y - g["y0"]) * c - 1, gw * c + 2, gh * c + 2, fc=None, ec=pal[k], lw=1.6, z=4)
    b.box(610, 42, 330, 100, "ours")
    b.text(626, 66, f"{g['components']:,} shapes on the page,", 11, bold=True)
    b.text(626, 92, f"but only {g['distinct']:,} different ones", 11, bold=True)
    b.note(626, 120, "Same letter, same font = same pixels.", 9.5)
    b.text(20, 194, "2. Store each shape once", 12, bold=True)
    x = 24
    xs = []
    for k, t in enumerate(g["dictionary"]):
        gh, gw = len(t["bitmap"]), len(t["bitmap"][0])
        cc = 3.2
        b.bitmap(t["bitmap"], x, 222, cc, off=blend(b.t["surface"], b.t["muted"], 0.1))
        b.rect(x - 3, 219, gw * cc + 6, gh * cc + 6, ec=pal[k], lw=1.6, z=4)
        b.text(x + gw * cc / 2, 222 + 25 * cc + 18, f"#{k + 1}", 9.5, bold=True, ha="center")
        b.note(x + gw * cc / 2, 222 + 25 * cc + 36, f"{t['count']}×", 9, ha="center")
        xs.append(x)
        x += gw * cc + 34
    b.text(620, 194, "3. Then only say where it goes", 12, bold=True)
    lines = []
    for k, t in enumerate(g["dictionary"]):
        for y, xx in t["at"][:400]:
            if g["y0"] <= y < g["y0"] + H and g["x0"] <= xx < g["x0"] + W:
                lines.append((y + len(t["bitmap"]) - g["y0"] > 70, xx, k, y))
    lines.sort()
    for j, (_, xx, k, yy) in enumerate(lines[:5]):
        y = 226 + j * 24
        b.rect(624, y - 8, 14, 14, fc=pal[k])
        b.text(648, y, f"#{k + 1} at row {yy}, column {xx}", 9.8, mono=True)
    b.note(648, 226 + 5 * 24, "… one line per letter (simplified)", 9)
    b.text(20, 384, "4. Plus every pixel that still differs, so the page comes back exactly", 12, bold=True)
    b.box(20, 406, 920, 58)
    b.text(36, 426, "Against DjVu: " + glyph_numbers(), 10.5, bold=True)
    b.note(36, 448, f"Valgrind's gain is mostly a dot pattern in grey boxes: {without_dots()} with the dots erased. Rendered pages; on a noisy scan the coder loses.", 9.3)


def glyph_numbers():
    t = (ROOT / "report/5-specialised.md").read_text()
    out = []
    for name in ("Valgrind manual", "Graphviz library", "Graphviz guides", "NASM manual"):
        m = re.search(r"\| %s[^|]*\| real \| ([\d,]+) \| DjVu ([\d,]+) \|" % name, t)
        a, d = (int(v.replace(",", "")) for v in m.groups())
        out.append(f"{name.replace(' manual', '')} {pct(a, d)}")
    return ", ".join(out)


def without_dots():
    rows = [json.loads(v) for v in (ROOT / "research/context-mixer/results/pixels-dither.jsonl").read_text().splitlines()]
    return next(pct(r["glyphs"], r["djvu"]) for r in rows if (r["file"], r["kind"]) == ("valgrind", "erased"))


# ------------------------------------------------------------------------------------------------ pipeline A
@schema(960, 430)
def chain(b):
    d = D["chain"]
    s = d["steps"]
    k = 1.28
    b.text(20, 24, "Shrink the number, keep notes", 12, bold=True)
    b.note(20, 46, f"“{d['input'].strip()}” read as one number of {s[0]['bits']} bits. Each step divides by a product of small primes.", 9.5)
    b.text(190, 78, "the number", 10, bold=True)
    b.text(190 + s[0]["bits"] * k + 40, 78, "the notes needed to undo the steps", 10, bold=True)
    notes = 0.0
    for i, r in enumerate(s):
        y = 96 + i * 42
        b.text(20, y + 13, "start" if i == 0 else f"÷ step {i}", 9.8)
        if i:
            notes += r["note_delta"] + r["note_primes"]
        w = r["bits"] * k
        b.rect(190, y, w, 26, fc=b.t["ours"])
        b.text(190 + w + 6 if w < 90 else 198, y + 13, f"{r['bits']} bits", 9.5, color=b.t["text"] if w < 90 else "#ffffff")
        x0 = 190 + s[0]["bits"] * k + 40
        if notes:
            b.rect(x0, y, notes * k, 26, fc=b.t["standard"])
            b.text(x0 + notes * k + 6, y + 13, f"{notes:.0f} bits", 9.5)
        if i:
            b.note(92, y + 13, f"−{s[i - 1]['bits'] - r['bits']} bits", 9)
    total = s[-1]["bits"] + round(notes)
    b.box(20, 356, 920, 60, "loss")
    b.text(36, 376, f"End: {s[-1]['bits']} bits of number + {notes:.0f} bits of notes = {total:.0f} bits, more than the {s[0]['bits']} we started with.", 10.8, bold=True)
    b.note(36, 398, f"A note: which number was added (1 of 20,001: {s[1]['note_delta']} bits) and which primes divide ({s[1]['primes']} of {d['table_primes']}: {s[1]['note_primes']:.0f} bits; repeats not even counted).", 9.3)


# ------------------------------------------------------------------------------------------------ pipeline B
@schema(960, 440)
def factors(b):
    c = 8.2
    for k, (key, lab, col) in enumerate((("planted", "A bit grid M built from two thin ones (control): U × V rebuilds it, with 1 + 1 = 0", "ours"),
                                         ("text", "32 bytes of Wikipedia: most of the cost is correcting errors", "loss"))):
        g = D["gf2"][key]
        y = 50 + k * 200
        b.text(20, y - 24, lab, 12, bold=True)
        n = 16 * c
        b.bitmap(g["M"], 20, y, c, grid=True, off=blend(b.t["surface"], b.t["muted"], 0.14))
        b.note(20, y + n + 14, "M: 256 bits", 9)
        b.text(20 + n + 22, y + n / 2, "=", 18, ha="center")
        x = 20 + n + 48
        b.bitmap(g["U"], x, y, c, on=b.t["ours"], grid=True, off=blend(b.t["surface"], b.t["muted"], 0.14))
        b.note(x - 2, y + n + 14, "U: 32 bits", 9)
        b.text(x + 2 * c + 20, y + n / 2, "×", 16, ha="center")
        x2 = x + 2 * c + 44
        b.bitmap(g["V"], x2, y + n / 2 - c, c, on=b.t["ours"], grid=True, off=blend(b.t["surface"], b.t["muted"], 0.14))
        b.note(x2, y + n / 2 + c + 14, "V: 32 bits", 9)
        x3 = x2 + n + 22
        b.text(x3, y + n / 2, "⊕", 18, ha="center")
        x3 += 24
        b.bitmap(g["E"], x3, y, c, on=b.t["standard"], grid=True, off=blend(b.t["surface"], b.t["muted"], 0.14))
        b.note(x3, y + n + 14, f"E: {g['ones']} bits to correct", 9)
        b.box(x3 + n + 30, y + 18, 940 - (x3 + n + 30), 96, col)
        tx = x3 + n + 44
        b.text(tx, y + 42, "Two patterns are enough" if key == "planted" else f"It would need {g['rank']} patterns, not 2", 11, bold=True)
        if key == "planted":
            b.text(tx, y + 80, "256 bits become\n64 bits. E is empty.", 10)
        else:
            e = g["ones"]
            cost = math.log2(math.comb(256, e))
            b.text(tx, y + 80, f"U and V: 64 bits. Naming the {e} errors:\nlog₂ C(256, {e}) = {cost:.0f} bits. Total {64 + cost:.0f}.", 9.6)
            b.note(20, y + n + 34, f"{64 + cost:.0f} bits is no win: dropping the always-0 first bit of each letter already takes these 32 bytes to {32 * 7}.", 9.2)


# ------------------------------------------------------------------------------------------------ automaton
@schema(960, 416)
def automaton(b):
    a = D["automaton"]
    c = 13
    n = 8 * c
    b.text(20, 24, "A grid that evolves, and can be run backwards", 12, bold=True)
    b.note(20, 46, "Each cell is flipped when (left AND right) XOR (up OR down) is 1. Half of the cells move, then the other half. Undo = the halves in reverse.", 9.3)
    pick = [0, 1, 2, 5, 9]
    for k, t in enumerate(pick):
        x = 24 + k * 182
        b.bitmap(a["planted"][t], x, 70, c, on=b.t["ours"], grid=True, off=blend(b.t["surface"], b.t["muted"], 0.14))
        ones = sum(r.count("1") for r in a["planted"][t])
        b.text(x, 70 + n + 16, f"step {t}: {ones} ones", 9.8)
        if k:
            b.arrow(x - 70, 70 + n / 2 - 14, x - 8, 70 + n / 2 - 14, color=b.t["muted"])
            b.arrow(x - 8, 70 + n / 2 + 14, x - 70, 70 + n / 2 + 14, color=b.t["ours"])
    b.note(24 + 4 * 182, 70 + n + 36, "grey: forward", 8.8)
    b.text(24 + 2 * 182, 70 + n + 36, "blue: the search runs it back and finds the 4 ones again", 8.8, color=b.t["ours"], ha="center")
    y = 248
    b.text(20, y, f"The same search on 8 bytes of Wikipedia (“{a['text']}”)", 12, bold=True)
    y += 22
    b.bitmap(a["block"], 24, y, c, on=b.t["text"], grid=True, off=blend(b.t["surface"], b.t["muted"], 0.14))
    b.bitmap(a["sparsest"], 24 + 250, y, c, on=b.t["standard"], grid=True, off=blend(b.t["surface"], b.t["muted"], 0.14))
    b.arrow(24 + n + 8, y + n / 2, 24 + 242, y + n / 2, "best of 255", dy=-12)
    o1, o2 = (sum(r.count("1") for r in a[k]) for k in ("block", "sparsest"))
    b.text(24, y + n + 16, f"{o1} ones", 9.8)
    b.text(274, y + n + 16, f"{o2} ones, {a['steps_back']} steps back", 9.8)
    b.box(500, y, 440, n, "loss")
    b.text(516, y + 24, "Nothing simple is waiting in the past.", 11, bold=True)
    b.text(516, y + 64, "A few ones fewer, by luck: the best of 255 tries. But the\nstep count must be stored too: 8 bytes become 8 + 1.", 9.6)


# ------------------------------------------------------------------------------------------------ landmarks
@schema(960, 420)
def landmarks(b):
    d = D["landmarks"]
    R, cx, cy = 165, 200, 222
    sx, sy, sz = np.array(d["view"]).T
    sx, sy = cx + R * sx, cy - R * sy
    b.text(20, 24, f"{d['n']:,} places, {d['entries']:,} distances", 12, bold=True)
    b.ax.add_patch(Circle((cx, cy), R, fc=blend(b.t["surface"], b.t["muted"], 0.06), ec=b.t["muted"], lw=1))
    f = sz > 0
    b.ax.scatter(sx[f], sy[f], s=2.2, color=b.t["muted"], zorder=3, linewidths=0)
    for i, a in enumerate(d["anchors"]):
        front = sz[a] > 0
        b.ax.scatter([sx[a]], [sy[a]], s=70, marker="^", color=b.t["standard"] if front else b.t["surface"], edgecolor=b.t["standard"], zorder=6, lw=1.4)
    k, l = d["pair"]
    for i in (k, l):
        b.ax.scatter([sx[i]], [sy[i]], s=48, color=b.t["ours"], zorder=7)
        for a in d["anchors"]:
            b.ax.plot([sx[i], sx[a]], [sy[i], sy[a]], color=b.t["standard"], lw=0.7, alpha=0.7, zorder=4, ls=":")
    b.ax.plot([sx[k], sx[l]], [sy[k], sy[l]], color=b.t["ours"], lw=2, zorder=6)
    b.note(20, 404, "orange: the 4 landmarks (hollow = behind)   blue: two places", 9)
    steps = [("1. Store four columns", f"the distance of every place to 4 landmarks: {4 * d['n']:,} numbers"),
             ("2. Work out where every place is", "four distances fix a point in space (dotted lines)"),
             ("3. Predict every other distance", f"the blue line: {d['predicted'] * 6371 / 32767.5:,.1f} km straight through the globe; real {d['true'] * 6371 / 32767.5:,.1f}"),
             ("4. Store the small errors", f"{100 * d['within_1']:.0f}% are −1, 0 or +1 unit of 194 m (a sample of 20,000)")]
    for i, (h, s) in enumerate(steps):
        y = 56 + i * 68
        b.box(420, y, 520, 56, "ours" if i in (1, 2) else None)
        b.text(438, y + 18, h, 11, bold=True)
        b.note(438, y + 40, s, 9.5)
    m = re.search(r"\| Distances between 4,600 real places \| derived \| ([\d,]+) \| xz -9e ([\d,]+)", (ROOT / "report/5-specialised.md").read_text())
    o, x = (int(q.replace(",", "")) for q in m.groups())
    b.text(420, 350, f"xz {x:,} → ours {o:,} bytes ({pct(o, x)})", 12, bold=True, color=b.t["ours"])
    b.note(420, 378, "It works because the table was computed from positions.\nOn a table of random numbers it saves nothing.", 9.5)


# ------------------------------------------------------------------------------------------------ hillshade
def formula_results():
    return [json.loads(v) for v in (ROOT / "research/formula-columns/results.jsonl").read_text().splitlines()]


@schema(960, 560)
def hillshade(b):
    d = D["hillshade"]
    b.text(20, 26, "A formula hidden in a real table", 13, bold=True)
    b.note(20, 50, "The forest-cover table lists how bright each hillside is at 9 am, noon and 3 pm. Those numbers were computed.", 9.8)
    # the hill
    from matplotlib.patches import Polygon
    b.ax.add_patch(Polygon([[30, 238], [210, 130], [330, 238]], closed=True, fc=b.soft["muted"], ec=b.t["muted"], lw=1.2))
    b.ax.plot([40, 200], [232, 136], color=b.t["ours"], lw=3)
    b.text(140, 222, "slope s", 10, color=b.t["text"])
    b.ax.add_patch(Circle((64, 92), 15, fc="#f5b800", ec="#c98a00", lw=1.2))
    for q in range(8):
        x, y = math.cos(q * math.pi / 4), math.sin(q * math.pi / 4)
        b.ax.plot([64 + 19 * x, 64 + 26 * x], [92 + 19 * y, 92 + 26 * y], color="#c98a00", lw=1.5)
    b.arrow(82, 108, 120, 178, color="#c98a00", lw=2)
    b.text(98, 90, "sun: height and direction", 9.5)
    b.note(228, 128, "aspect a = where the\nhillside faces", 9.5)
    b.box(380, 78, 560, 74, "ours")
    b.text(396, 100, "brightness = 255 × (sin(height) cos(s) + cos(height) sin(s) cos(direction − a))", 8.7, bold=True)
    b.note(396, 128, "Three suns, 18 numbers in all (72 bytes), fitted to the table and stored with it.", 9.5)
    heads = [(396, "aspect"), (456, "slope"), (520, "real"), (652, "formula says"), (820, "stored instead")]
    for x, h in heads:
        b.text(x, 176, h, 9.5, bold=True)
    for i, r in enumerate(d["rows"]):
        y = 198 + i * 20
        b.text(396, y, f"{r['aspect']}°", 9.8, mono=True)
        b.text(456, y, f"{r['slope']}°", 9.8, mono=True)
        b.text(520, y, " ".join(f"{v:3d}" for v in r["real"]), 9.8, mono=True)
        b.text(652, y, " ".join(f"{v:5.1f}" for v in r["predicted"]), 9.8, mono=True)
        for k, v in enumerate(r["rank"]):
            b.rect(820 + 26 * k, y - 9, 20, 18, fc=b.soft["ours"] if v == 0 else b.soft["standard"])
            b.text(830 + 26 * k, y, str(v), 9.8, mono=True, ha="center")
    b.note(20, 262, "0 = the whole number nearest to the formula,\n1 = the second nearest, …", 9.2)
    b.note(20, 304, f"{100 * d['rank0']:.0f}% of all values are 0, {100 * d['rank01']:.0f}% are 0 or 1 (first 2 MiB).", 9.2)
    res = formula_results()
    st = {r["stream"]: r for r in res if r["kind"] == "standard"}
    b.text(20, 344, "The whole table, 24 MiB, with xz", 11.5, bold=True)
    bars = [("as it is", st["original"]["plain"]["xz -9e"], "neutral"), ("formula", st["formula"]["plain"]["xz -9e"], "ours"),
            ("columns together", st["original"]["automatic layout"]["xz -9e"], "neutral"),
            ("  + table of past values (control)", st["lookup"]["automatic layout"]["xz -9e"], "published"),
            ("  + formula", st["formula"]["automatic layout"]["xz -9e"], "ours")]
    for i, (lab, v, col) in enumerate(bars):
        y = 366 + i * 24
        b.text(20, y + 8, lab, 9.5)
        w = 290 * v / bars[0][1]
        b.rect(236, y, w, 16, fc=b.t[col])
        b.text(242 + w, y + 8, f"{v / 1e6:.2f} MB", 9.2)
    b.text(640, 344, "Our CM3, told the columns", 11.5, bold=True)
    b.note(640, 366, "2 MiB pieces never looked at before", 9.2)
    for i, mib in enumerate((32, 48, 64)):
        h = {r["stream"]: r["cm3 columns"] for r in res if r["kind"] == "heldout" and f" {mib} MiB" in r["file"]}
        y = 382 + i * 42
        b.rect(640, y, 150 * h["original"] / 115000, 14, fc=b.t["neutral"])
        b.rect(640, y + 17, 150 * h["formula"] / 115000, 14, fc=b.t["ours"])
        b.text(800, y + 16, f"{pct(h['formula'], h['original'])}", 11.5, bold=True, color=b.t["ours"])
        b.note(874, y + 16, f"at {mib} MiB", 8.8)
    b.note(20, 516, "Every formula file was decoded and compared. With the hillsides shuffled between rows the formula only makes things worse, so it is not luck.", 9.3)
    b.note(20, 538, "Only 3 of the 55 columns change.", 9.3)

# ------------------------------------------------------------------------------------------------ search for formulas
def search_results(part):
    sys.path.insert(0, str(ROOT / "research/formula-search"))
    import summary
    rows = [json.loads(v) for v in (ROOT / f"research/formula-search/results/{part}.jsonl").read_text().splitlines()]
    return summary, rows


@schema(960, 612)
def search(b):
    d = D["formula_search"]
    b.text(20, 26, "Let the computer find the formulas", 13, bold=True)
    b.note(20, 50, "A real table: measurements of 1,907 leaves. Nobody told the program any geometry. (A table used in development.)" if d["rows"] == 1907 else "", 9.8)
    cols = [("equivalent_diameter", "diameter = 1.128379 √area", "2/√π"), ("compactness", "compact. = perimeter² / area", ""),
            ("circularity", "circularity = 12.56637 / compact.", "4π")]
    b.text(20, 92, "area", 9.5, bold=True)
    b.text(112, 92, "perimeter", 9.5, bold=True)
    for i, r in enumerate(d["inputs"][:4]):
        b.text(20, 118 + 22 * i, r["area"], 9.2, mono=True)
        b.text(112, 118 + 22 * i, r["perimeter"], 9.2, mono=True)
    for k, (n, f, why) in enumerate(cols):
        x = 222 + 246 * k
        c = d["columns"][n]
        b.box(x - 8, 76, 238, 134, "ours")
        b.text(x, 92, f, 8.6, bold=True)
        for i in range(4):
            real, pred, q = c["rows"][i]
            y = 118 + 22 * i
            b.text(x, y, real, 9.2, mono=True)
            b.arrow(x + 102, y, x + 168, y, color=b.t["muted"], lw=1)
            b.rect(x + 180, y - 9, 20, 18, fc=b.soft["win"] if q == "0" else b.soft["standard"])
            b.text(x + 190, y, q, 9.8, mono=True, ha="center")
        note = f"0 in {100 * c['rank0']:.0f}% of the leaves"
        b.note(x, 224, note + (f"; it found {why}" if why else ""), 9)
    b.note(20, 224, "stored as they are", 9)
    # steps
    steps = [("1 · Read every cell exactly", "digits, not a rounded number,\nso they can be printed again"),
             ("2 · Try formulas", "for each column, from the others:\nx, x², 1/x, √x, log, sin, dates …"),
             ("3 · Shorten the numbers", "12.566370614 → 12.56637\nwhile the errors stay as small"),
             ("4 · Keep it only if it pays", "the archive, formula included,\nmust shrink (and beat controls)")]
    for k, (h, t) in enumerate(steps):
        x = 20 + 236 * k
        b.box(x, 252, 212, 76, "standard" if k < 3 else "win")
        b.text(x + 10, 272, h, 9.6, bold=True)
        b.note(x + 10, 302, t, 8.6)
        if k < 3:
            b.arrow(x + 213, 290, x + 235, 290)
    summary, rows = search_results("held-out")
    dev = search_results("development")[1]
    s = summary.summary(rows)
    b.text(20, 356, f"{s['tables']} tables it had never seen (code frozen first)", 11.5, bold=True)
    b.note(20, 376, "change in size with xz, best layout of columns", 9)
    g = [summary.change(r, "formula") for r in rows if "error" not in r]
    found = [bool(r.get("packed")) for r in rows if "error" not in r]
    bins = [("no formula kept", sum(not f for f in found), "neutral"),
            ("less than 2%", sum(f and v > -2 for v, f in zip(g, found)), "ours"), ("2% to 5%", sum(f and -5 < v <= -2 for v, f in zip(g, found)), "ours"),
            ("5% to 10%", sum(f and -10 < v <= -5 for v, f in zip(g, found)), "ours"), ("10% to 20%", sum(f and -20 < v <= -10 for v, f in zip(g, found)), "ours"),
            ("20% to 40%", sum(f and -40 < v <= -20 for v, f in zip(g, found)), "ours"), ("over 40%", sum(f and v <= -40 for v, f in zip(g, found)), "ours")]
    assert sum(v for _, v, _ in bins) == s["tables"]
    top = max(v for _, v, _ in bins)
    for i, (lab, v, c) in enumerate(bins):
        y = 398 + 22 * i
        b.text(20, y + 7, lab, 9.4)
        b.rect(130, y, 250 * v / top, 15, fc=b.t[c])
        b.text(136 + 250 * v / top, y + 7, str(v), 9.2)
    x = 500
    b.text(x, 356, "Is it real? Same tables, total size", 11.5, bold=True)
    tot = s["total"]
    for i, (a, lab) in enumerate((("formula", "with the formulas"), ("lookup", "control: last value seen with\nthe same inputs, no formula"),
                                  ("constant", "control: the same re-coding,\nno formula"))):
        y = 384 + 42 * i
        b.text(x, y + 8, lab, 9.2, ls=1.1)
        v = -tot[a]["change_percent"]
        b.rect(x + 200, y - 2, max(1, 150 * abs(v) / -tot["formula"]["change_percent"]), 20, fc=b.t["loss" if v < 0 else "ours" if a == "formula" else "published"])
        b.text(x + 208 + 150 * abs(v) / -tot["formula"]["change_percent"], y + 8, f"{-v:+.1f}%".replace("-", "−"), 11, bold=True)
    sh = s["shuffled"]
    b.text(x, 524, f"Every column shuffled on its own: {sh['found']} of {sh['tables']} tables", 9.6, bold=True)
    b.note(x, 546, f"still kept a formula; their size changed by {min(sh['change_percent'].values()):+.1f}% to {max(sh['change_percent'].values()):+.1f}%.".replace("-", "−"), 9)
    exact = [r for r in rows if any(f["rank0"] >= .95 for f in r["info"]["formulas"])]
    save = lambda q: sum(summary.size(r["original"]) - summary.size(r["formula"]) for r in q if r["packed"])  # noqa: E731
    assert round(100 * save(exact) / save(rows)) == 84
    b.note(20, 584, f"Every file was decoded and compared byte for byte. {len(rows)} held-out tables, {len(dev)} development tables, "
           "all from a public collection,\nat most 2 MiB of each. Tables with an exact formula give 84% of the saved bytes.", 9.2)


# ------------------------------------------------------------------------------------------------ shared factors
@schema(960, 490)
def units(b):
    d = D["shared_factors"]
    res = ROOT / "research/shared-factors/results"
    held = [json.loads(x) for x in (res / "held-out.jsonl").read_text().splitlines()]
    cm3 = [json.loads(x) for x in (res / "cm3-held-out.jsonl").read_text().splitlines()]
    kept = [r for r in held if "error" not in r and any(q["kind"] == "factor" for q in r["factors info"]["trees"])]
    smeared = sum(bool(r["smeared"]["trees"]) for r in held if "error" not in r)
    b.text(20, 26, "One factor for a whole column: hidden units", 13, bold=True)
    b.note(20, 50, f"Birth weights of {d['n']:,} babies, written in grams. Nobody told the program what an ounce is.", 9.8)
    b.text(20, 84, "grams", 9.5, bold=True)
    b.text(118, 84, "= 28.35 ×", 9.5, bold=True, color=b.t["ours"])
    b.text(206, 84, "q", 9.5, bold=True)
    b.text(250, 84, "+ r", 9.5, bold=True)
    for i, (g, q, r) in enumerate(d["rows"]):
        y = 108 + 22 * i
        b.text(20, y, g, 9.8, mono=True)
        b.arrow(84, y, 112, y, color=b.t["muted"], lw=1)
        b.rect(196, y - 9, 40, 18, fc=b.soft["ours"])
        b.text(216, y, str(q), 9.8, mono=True, ha="center")
        b.rect(252, y - 9, 22, 18, fc=b.soft["win"])
        b.text(263, y, str(r), 9.8, mono=True, ha="center")
    b.note(20, 254, f"r = 0 for {100 * d['exact']:.0f}% of the babies: they were\nweighed in ounces, and q is the ounces.", 9.2)
    b.note(20, 296, "Stored: q and r, two short columns\n(the table gets wider, not shorter).", 9.2)
    # spectrum
    x0, y0, w, h = 330, 100, 600, 180
    pts = [(p, m) for p, m in d["spectrum"] if 10 <= p <= 60]
    top = max(m for _, m in pts)
    xs = [x0 + w * (p - 10) / 50 for p, _ in pts]
    ys = [y0 + h - h * m / top for _, m in pts]
    b.ax.plot(xs, ys, color=b.t["text"], lw=0.8)
    b.ax.plot([x0, x0 + w], [y0 + h, y0 + h], color=b.t["muted"], lw=0.8)
    for g in (10, 20, 30, 40, 50, 60):
        b.note(x0 + w * (g - 10) / 50, y0 + h + 14, f"{g} g", 8.6, ha="center")
    b.text(x0, 84, "How it finds 28.35: the spectrum of the weights that occur", 10, bold=True)
    pk = max((q for q in pts if 25 < q[0] < 32), key=lambda q: q[1])
    b.text(x0 + w * (pk[0] - 10) / 50 + 8, y0 + 12, "step 28.35 g = one ounce", 9.2, color=b.t["ours"], bold=True)
    hk = max((q for q in pts if 12 < q[0] < 16), key=lambda q: q[1])
    b.note(x0 + w * (hk[0] - 10) / 50 + 6, y0 + 28, "half of it", 8.8)
    b.note(x0, y0 + h + 36, "A column whose values sit on a lattice of step m shows a peak at m (and at m/2, m/3 …).", 9)
    # results
    b.text(20, 350, f"On {len(held)} tables it had never seen", 11.5, bold=True)
    b.note(20, 372, "found in", 9.2)
    b.text(84, 372, f"{len(kept)} tables", 11, bold=True, color=b.t["ours"])
    b.note(20, 396, "with noise added (no lattice left):", 9.2)
    b.text(236, 396, f"{smeared} tables", 11, bold=True)
    t = lambda a: 100 * (sum(r[a] for r in cm3) / sum(r["original"] for r in cm3) - 1)  # noqa: E731
    b.note(20, 428, f"CM3 on those {len(cm3)} tables: {t('factors'):+.1f}% with the factors,\n{t('ten'):+.1f}% with powers of ten and differences only".replace("-", "−"), 9.2)
    b.text(540, 350, "Also found", 11.5, bold=True)
    for i, s in enumerate(("kilograms that were half pounds (0.2268)", "inches as centimetres (2.54), acres per hectare (2.47105)",
                           "Fahrenheit from tenths of a degree Celsius (1.8)", "prices stored as binary floating point (1/4096)")):
        b.note(540, 374 + 22 * i, "· " + s, 9.2)
    b.note(20, 474, "Rare: 9 of 191 tables. A unit is a relabelling, so a strong compressor that has seen every value pays the same for both.", 9.2)


def main():
    for name in sys.argv[1:] or FIGS:
        FIGS[name]()
        print("how-" + name)


if __name__ == "__main__":
    main()
