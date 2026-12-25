"""Figures for README.md, drawn from the result files only."""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
R = lambda name: json.load(open(os.path.join(HERE, "results", name)))
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, SOFT, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": SOFT,
    "axes.edgecolor": GRID, "xtick.color": SOFT, "ytick.color": SOFT, "axes.spines.top": False,
    "axes.spines.right": False, "figure.facecolor": "white", "axes.facecolor": "white",
    "svg.fonttype": "none",
})


def save(fig, name):
    for ext in ("svg", "png"):
        fig.savefig(os.path.join(HERE, "results", f"{name}.{ext}"), dpi=160, bbox_inches="tight")
    plt.close(fig)


def census():
    levels = R("census.json")["levels"]
    names = [l["name"] for l in levels]
    counts = [l["shorter_than_raw"] for l in levels]
    fig, ax = plt.subplots(figsize=(8.2, 3.4))
    y = range(len(levels))[::-1]
    ax.barh(list(y), counts, height=0.55, color=BLUE)
    for yi, l, c in zip(y, levels, counts):
        ax.text(c + max(counts) * 0.012, yi, f"{c:,}  ({l['moves']:,} moves, {l['move_bits']:.1f} bits each)",
                va="center", color=INK, fontsize=9)
    ax.set_yticks(list(y))
    ax.set_yticklabels(names, color=INK)
    ax.set_xlim(0, max(counts) * 1.75)
    ax.set_xlabel("states with a puzzle description shorter than 24 bits, out of 16,777,216")
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("Of 16.7 million states, at most a few thousand get shorter",
                 loc="left", fontsize=11, color=INK)
    save(fig, "census")


def scramble():
    recs = R("scramble.json")
    pictures = sorted({r["picture"] for r in recs})
    fig, axes = plt.subplots(1, len(pictures), figsize=(9.6, 3.6), sharey=False)
    series = (("scrambled, xz as it is", lambda r: r["scrambled_best"], BLUE),
              ("found by the search", lambda r: r["lookahead_2"]["total"], ORANGE),
              ("with the true key", lambda r: r["with_true_key"], AQUA))
    for ax, pic in zip(axes, pictures):
        rs = sorted((r for r in recs if r["picture"] == pic), key=lambda r: r["rounds"])
        for k, (label, get, colour) in enumerate(series):
            xs = [r["rounds"] + (k - 1) * 0.27 for r in rs]
            vals = [get(r) / 1000 for r in rs]
            ax.bar(xs, vals, width=0.24, color=colour, label=label)
            for x, v in zip(xs, vals):
                ax.text(x, v + 2, f"{v:.0f}", ha="center", va="bottom", fontsize=7.5, color=INK)
        ax.set_xticks([r["rounds"] for r in rs])
        ax.set_xticklabels([f"{r['rounds']} round{'s' if r['rounds'] > 1 else ''}" for r in rs], color=INK)
        ax.set_title(pic, loc="left", fontsize=10, color=INK)
        ax.set_ylabel("archive, kB")
        ax.yaxis.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(axis="x", length=0)
        ax.set_ylim(0, max(r["scrambled_best"] for r in rs) / 1000 * 1.15)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0.005, 1.0), ncol=3)
    fig.suptitle("A picture scrambled by rounds of row and column rotations: the search reaches the true-key size up to three rounds",
                 x=0.012, ha="left", y=1.07, fontsize=11, color=INK)
    fig.subplots_adjust(top=0.84, wspace=0.22)
    save(fig, "scramble")


def lists():
    """Section 5: compressed move lists against the compressed file, xz, as a ratio."""
    bl, ml = R("blocklists.json"), R("movelist-256.json")["files"]
    names = [k for k in bl if k != "random"] + ["random"]
    best = lambda k, what: min(s[f"{what} | xz"] for s in ml[k]["solvers"].values()) / ml[k]["raw"]["xz"]
    series = (("shortest list of every 3-byte block (first MiB)", [bl[k]["list"]["xz"] / bl[k]["file"]["xz"] for k in names], BLUE, "o"),
              ("whole file, one fetch per cell (first 64 KiB)", [best(k, "fetches") for k in names], ORANGE, "s"),
              ("whole file, every move (first 64 KiB)", [best(k, "moves") for k in names], AQUA, "D"))
    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    y = list(range(len(names)))[::-1]
    for yi, k in zip(y, names):
        vals = [s[1][names.index(k)] for s in series]
        ax.plot([1, max(vals)], [yi, yi], color=GRID, linewidth=2, zorder=1)
    for label, vals, colour, marker in series:
        ax.scatter(vals, y, s=70, color=colour, marker=marker, label=label, zorder=3, edgecolor="white", linewidth=1.5)
    ax.axvline(1, color=INK, linewidth=1)
    ax.text(1, len(names) - 0.42, " same size as xz on the file", color=SOFT, fontsize=8.5, va="bottom", ha="left")
    ax.set_xscale("log")
    ax.set_xticks([1, 2, 5, 10, 20])
    ax.set_xticklabels(["1x", "2x", "5x", "10x", "20x"])
    ax.minorticks_off()
    ax.set_xlim(0.85, 30)
    ax.set_ylim(-0.6, len(names) - 0.1)
    ax.set_yticks(y)
    ax.set_yticklabels(names, color=INK)
    ax.set_xlabel("xz on the move list, relative to xz on the file (log scale)")
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0.0, -0.2), ncol=1, handletextpad=0.3)
    ax.set_title("Every kind of move list, compressed, is larger than the compressed file",
                 loc="left", fontsize=11, color=INK)
    save(fig, "lists")


def regular():
    """Section 5.4: lists of solvers chosen for the compressor, xz, relative to xz on the file."""
    d, old = R("regular-256.json")["files"], R("movelist-256.json")["files"]
    names = [k for k in d if k != "random"] + ["random"]
    lanes = lambda k: min(d[k]["torus"]["file order, lanes"][f"{w} | xz"] for w in ("fetches", "fetches by row"))
    series = (("solver of 5.2, plain torus", [min(s["fetches | xz"] for s in old[k]["solvers"].values()) for k in names], SOFT, "X"),
              ("lanes solver, plain torus", [lanes(k) for k in names], BLUE, "o"),
              ("warehouse with hub, free cells", [d[k]["free"]["warehouse, hub"]["moves | xz"] for k in names], ORANGE, "s"),
              ("tall, free cells: the list holds the file", [d[k]["free"]["tall"]["moves | xz"] for k in names], AQUA, "D"))
    series = [(l, [v / d[k]["raw"]["xz"] for v, k in zip(vals, names)], c, m) for l, vals, c, m in series]
    fig, ax = plt.subplots(figsize=(8.2, 3.8))
    y = list(range(len(names)))[::-1]
    for i, yi in enumerate(y):
        ax.plot([1, max(s[1][i] for s in series)], [yi, yi], color=GRID, linewidth=2, zorder=1)
    for label, vals, colour, marker in series:
        ax.scatter(vals, y, s=70, color=colour, marker=marker, label=label, zorder=3, edgecolor="white", linewidth=1.5)
    ax.axvline(1, color=INK, linewidth=1)
    ax.text(1, len(names) - 0.42, " same size as xz on the file", color=SOFT, fontsize=8.5, va="bottom", ha="left")
    ax.set_xscale("log")
    ax.set_xticks([1, 1.5, 2, 3, 5, 8])
    ax.set_xticklabels(["1x", "1.5x", "2x", "3x", "5x", "8x"])
    ax.minorticks_off()
    ax.set_xlim(0.9, max(max(s[1]) for s in series) * 1.15)
    ax.set_ylim(-0.6, len(names) - 0.1)
    ax.set_yticks(y)
    ax.set_yticklabels(names, color=INK)
    ax.set_xlabel("xz on the move list, relative to xz on the file (log scale)")
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0.0, -0.2), ncol=2, handletextpad=0.3)
    ax.set_title("The more regular the list, the closer xz on it comes to xz on the file",
                 loc="left", fontsize=11, color=INK)
    save(fig, "regular")


if __name__ == "__main__":
    census()
    scramble()
    lists()
    regular()
