"""Every number, table and figure of the paper, from the records in ../results.

    python3 paper/analysis.py            writes paper/generated/
    python3 paper/analysis.py --check    fails if the tables and numbers there differ from what the records give
"""
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
from scipy.stats import wilcoxon

matplotlib.use("pdf")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.frozen import summary_formulas as SF  # noqa: E402

RES, OUT = ROOT / "results", ROOT / "paper/generated"
INK, MUTED, BLUE, ORANGE = "#191919", "#666666", "#257de0", "#f47230"
NUMBERS, FILES = {}, {}


def rows(name):
    return [json.loads(x) for x in (RES / name).open(encoding="utf-8")]


def by_table(name):
    return {r["table"]: r for r in rows(name)}


def pct(new, old, digits=1):
    """A change in percent, with a real minus sign."""
    v = round(100 * (new / old - 1), digits) + 0.0
    return f"${v:+.{digits}f}$"


def num(n):
    return f"{n:,}".replace(",", "\\,")


def number(**k):
    for name, v in k.items():
        assert name.isalpha() and name not in NUMBERS, name
        NUMBERS[name] = str(v)
        if str(v).startswith("$-") and str(v).endswith("\\%"):       # the same without its sign, for "saves 3%"
            NUMBERS[name + "Saved"] = str(v).replace("$", "").replace("-", "")


def table(name, spec, head, body):
    lines = [f"\\begin{{tabular}}{{{spec}}}", "\\toprule", head + " \\\\", "\\midrule"]
    lines += [x if x.startswith("\\") and x.endswith("rule") else x + " \\\\" for x in body]
    FILES[name + ".tex"] = "\n".join(lines + ["\\bottomrule", "\\end{tabular}"]) + "\n"


def compare(a, a0, b, b0, seed=1, draws=10000):
    """Method a against method b, each relative to its own baseline, over the same tables."""
    a, a0, b, b0 = (np.asarray(v, float) for v in (a, a0, b, b0))
    d = np.log(a / a0) - np.log(b / b0)
    at = np.random.default_rng(seed).integers(0, len(a), (draws, len(a)))
    diff = 100 * (a[at].sum(1) / a0[at].sum(1) - b[at].sum(1) / b0[at].sum(1))
    lo, hi = np.percentile(diff, [2.5, 97.5])
    p = wilcoxon(d).pvalue
    return {"wins": int((d < 0).sum()), "n": len(d), "ci": f"$[{lo:+.1f}, {hi:+.1f}]$", "p": f"{p:.2f}" if p >= 0.01 else f"{p:.3f}" if p >= 0.001 else "<0.001",
            "median": 100 * (np.exp(np.median(d)) - 1)}


# ---------------------------------------------------------------- 4.1 the mixer told the columns

def columns():
    old, new = {r["file"]: r for r in rows("columns/columns-24mib.jsonl")}, {r["file"]: r for r in rows("columns/control.jsonl")}
    names = {"noaa-2020-prefix": "Weather 2020", "noaa-1990-prefix": "Weather 1990$^\\dagger$", "covertype-prefix": "Forest cover$^\\dagger$"}
    table("columns", "lrrrr", "Table (24\\,MiB) & Bytes & Control & Told the columns & Change",
          [f"{label} & {num(old[f]['base'])} & {pct(new[f]['control'], old[f]['base'])}\\% & {num(old[f]['columns'])} & {pct(old[f]['columns'], old[f]['base'])}\\%"
           for f, label in names.items()])
    e = json.loads((RES / "columns/columns-enwik8.json").read_text())
    number(enwik=num(e["archive_bytes"]))


# ---------------------------------------------------------------- 5.1 formula search

def exact(r):
    return any(f["rank0"] >= .95 for f in r["info"]["formulas"])


def formulas():
    held, dev = rows("formulas/held-out.jsonl"), rows("formulas/development.jsonl")
    h, d = SF.summary(held), SF.summary(dev)
    ch, cd = SF.cm3(rows("formulas/cm3-held-out.jsonl")), SF.cm3(rows("formulas/cm3-development.jsonl"))
    two = lambda f: f"{f(h, ch)} & {f(d, cd)}"  # noqa: E731
    p = lambda v: f"${v:+.1f}$\\%"  # noqa: E731
    table("formulas", "lrr", " & Held-out & Development", [
        "Tables & " + two(lambda s, c: s["tables"]),
        "\\quad with at least one formula kept & " + two(lambda s, c: s["found"]),
        "\\quad with an exact formula & " + two(lambda s, c: s["found_with_exact"]),
        "\\quad shuffled copy keeps a formula & " + two(lambda s, c: s["shuffled"]["found"]),
        "\\midrule",
        "xz, all tables: formulas & " + two(lambda s, c: p(s["total"]["formula"]["change_percent"])),
        "\\quad control: lookup & " + two(lambda s, c: p(s["total"]["lookup"]["change_percent"])),
        "\\quad control: constant & " + two(lambda s, c: p(s["total"]["constant"]["change_percent"])),
        "\\quad median table & " + two(lambda s, c: p(s["median_all"]["formula"])),
        "\\midrule",
        "CM3, tables with a formula: formulas & " + two(lambda s, c: p(c["formula"]["total_change_percent"])),
        "\\quad control: lookup & " + two(lambda s, c: p(c["lookup"]["total_change_percent"])),
        "\\quad control: constant & " + two(lambda s, c: p(c["constant"]["total_change_percent"])),
    ])
    found = [r for r in held if r["packed"]]
    saved = lambda g: sum(SF.size(r["original"]) - SF.size(r["formula"]) for r in g)  # noqa: E731
    s = json.loads((RES / "formulas/sensitivity-held-out.json").read_text())
    group = {g["group"]: g for g in s if "group" in g}
    number(tables=h["tables"] + d["tables"], heldout=h["tables"], development=d["tables"], found=h["found"], kept=h["formulas"], foundexact=h["found_with_exact"],
           foundestimates=h["found"] - h["found_with_exact"], falsealarms=h["shuffled"]["found"], xztotal=p(h["total"]["formula"]["change_percent"]),
           xzlookup=p(h["total"]["lookup"]["change_percent"]), xzmedian=p(h["median_all"]["formula"]),
           exactshare=f"{100 * saved([r for r in found if exact(r)]) / saved(found):.0f}\\%",
           cmlarger=ch["tables"] - ch["formula"]["smaller_in"], notextbook=p(group["without wooldridge"]["total"]["formula"]),
           notwins=p(group["without twins and without wooldridge"]["total"]["formula"]),
           searchmedian=round(h["seconds"]["median"]), searchmax=round(h["seconds"]["largest"] / 60))


# ---------------------------------------------------------------- 5.2 the row above

def recurrences():
    r = rows("recurrences/held-out.jsonl")
    c, diff = by_table("recurrences/cm3-held-out.jsonl"), by_table("recurrences/differences-held-out.jsonl")
    used = [x for x in r if any(f["lag"] for f in x["row above info"]["formulas"])]
    size = SF.size
    xz = lambda g, get: pct(sum(get(x) for x in g), sum(size(x["original"]) for x in g)) + "\\%"  # noqa: E731
    cm = lambda get: pct(sum(get(x["table"]) for x in used), sum(c[x["table"]]["original"] for x in used)) + "\\%"  # noqa: E731
    plain = lambda x: size(diff[x["table"]]) if x["table"] in diff else size(x["same row"])  # noqa: E731
    table("recurrences", "lrrr", f"Formulas & xz, all {len(r)} & xz, {len(used)} tables & CM3, {len(used)} tables", [
        f"inside the row & {xz(r, lambda x: size(x['same row']))} & {xz(used, lambda x: size(x['same row']))} & {cm(lambda t: c[t]['same row'])}",
        f"\\ldots\\ and plain differences & {xz(r, plain)} & {xz(used, plain)} & {cm(lambda t: diff[t]['cm3 columns'])}",
        f"\\ldots\\ and searched recurrences & {xz(r, lambda x: size(x['row above']))} & {xz(used, lambda x: size(x['row above']))} & {cm(lambda t: c[t]['row above'])}"])
    number(lagtables=len(r), lagused=len(used), lagfalse=sum(any(f[1] for f in x["shuffled"]["formulas"]) for x in r))


# ---------------------------------------------------------------- 5.3 hints on the population

def hints():
    body = []
    for part, label in (("held-out", "Held-out"), ("development", "Development")):
        h, old, f = by_table(f"hints/{part}.jsonl"), by_table(f"formulas/cm3-{part}.jsonl"), by_table(f"formulas/{part}.jsonl")
        groups = [("all", sorted(h)), ("exact", [t for t in sorted(h) if exact(f[t])]), ("estimates", [t for t in sorted(h) if not exact(f[t])])]
        if body:
            body.append("\\midrule")
        for name, ts in groups:
            a = compare([h[t]["two hints"] for t in ts], [h[t]["as it is"] for t in ts], [old[t]["formula"] for t in ts], [old[t]["original"] for t in ts])
            col = lambda arm: pct(sum(h[t][arm] for t in ts), sum(h[t]["as it is"] for t in ts))  # noqa: E731
            ranks = pct(sum(old[t]["formula"] for t in ts), sum(old[t]["original"] for t in ts))
            body.append(f"{label if name == 'all' else ''} & {name} & {len(ts)} & {col('moved')} & {ranks} & {col('lookup hint')} & {col('formula hint')} & "
                        f"{col('two hints')} & {col('wrong rows')} & {a['ci']} & {a['wins']} & ${a['p']}$".replace("$<", "$<"))
            key = ("H" if part == "held-out" else "D") + name
            number(**{f"ranks{key}": ranks + "\\%", f"hints{key}": col("two hints") + "\\%", f"p{key}": a["p"], f"wins{key}": a["wins"], f"ci{key}": a["ci"]})
        if part == "held-out":
            m = by_table("hints/ordered-held-out.jsonl")
            ts = groups[0][1]
            number(ranksmoved=pct(sum(m[t]["ranks, moved"] for t in ts), sum(h[t]["as it is"] for t in ts)) + "\\%",
                   smallest=pct(sum(min(h[t]["as it is"], h[t]["two hints"], old[t]["formula"]) for t in ts), sum(h[t]["as it is"] for t in ts)) + "\\%")
    table("hints", "llrrrrrrrrrr", "& Formulas & $n$ & Moved & Ranks & Lookup & Formula & Both & Wrong rows & 95\\% CI & Wins & $p$", body)


# ---------------------------------------------------------------- 5.4 long tables

def long_tables():
    forest, power = ({r["arm"]: r["archive"] for r in rows(f"hints/{n}-24mib.jsonl")} for n in ("covertype", "power"))
    hand = {r["stream"]: r["cm3 columns"] for r in rows("hillshade/results.jsonl") if r["kind"] == "large"}
    line = lambda label, arm: f"{label} & {num(forest[arm])} & {pct(forest[arm], forest['as it is'])}\\% & {num(power[arm])} & {pct(power[arm], power['as it is'])}\\%"  # noqa: E731
    only = lambda label, v: f"{label} & {num(v)} & {pct(v, forest['as it is'])}\\% & --- & ---"  # noqa: E731
    table("long", "lrrrr", "& \\multicolumn{2}{c}{Forest cover$^\\dagger$} & \\multicolumn{2}{c}{Electricity}", [
        f"As it is & {num(forest['as it is'])} & & {num(power['as it is'])} &",
        line("Columns moved only", "moved"), "\\midrule", line("Ranks, formulas found", "ranks"), line("Ranks, columns moved", "ranks, moved"),
        only("Ranks, formula by hand", hand["formula"]), only("Ranks, lookup only", hand["lookup"]), "\\midrule",
        line("Hint: lookup", "lookup hint"), line("Hint: formula", "formula hint"), line("\\textbf{Hints: both}", "two hints"),
        line("Control: wrong rows", "wrong rows")])
    of = lambda t, a, b="as it is": pct(t[a], t[b]) + "\\%"  # noqa: E731
    number(forestranks=of(forest, "ranks"), foresthints=of(forest, "two hints"), forestmoved=of(forest, "moved"), foresthand=pct(hand["formula"], forest["as it is"]) + "\\%",
           forestvalue=of(forest, "two hints", "moved"), powerranks=of(power, "ranks"), powerhints=of(power, "two hints"), powermoved=of(power, "moved"),
           powervalue=of(power, "two hints", "moved"), forestwrong=of(forest, "wrong rows"))


def full_length():
    r = sorted(rows("full-length/held-out.jsonl"), key=lambda x: -x["bytes"])
    assert not [x for x in r if "error" in x], "errors in the full-length run"
    ok = [x for x in r if x["ranks"]]
    short, old = by_table("hints/held-out.jsonl"), by_table("formulas/cm3-held-out.jsonl")
    a = compare([x["two hints"] for x in ok], [x["as it is"] for x in ok], [x["ranks"] for x in ok], [x["as it is"] for x in ok])
    total = lambda arm, g=ok: pct(sum(x[arm] for x in g), sum(x["as it is"] for x in g)) + "\\%"  # noqa: E731
    big = [x for x in ok if x["bits"] == 20]
    b = compare([x["two hints"] for x in big], [x["as it is"] for x in big], [x["ranks"] for x in big], [x["as it is"] for x in big])
    at2 = lambda src, arm, base: pct(sum(src[x["table"]][arm] for x in ok), sum(src[x["table"]][base] for x in ok)) + "\\%"  # noqa: E731
    number(fulln=len(r), fullok=len(ok), fullranks=total("ranks"), fullhints=total("two hints"), fullmoved=total("moved"), fullwins=a["wins"], fullp=a["p"], fullci=a["ci"],
           fullmib=f"{sum(x['bytes'] for x in ok) / 2 ** 20:.0f}", bign=len(big), bigranks=total("ranks", big), bighints=total("two hints", big), bigwins=b["wins"], bigp=b["p"],
           firstranks=at2(old, "formula", "original"), firsthints=at2(short, "two hints", "as it is"))
    # post hoc: the same tables at 2 MiB, and the total without the longest table
    full_gap = np.log([x["two hints"] / x["ranks"] for x in ok])
    short_gap = np.log([short[x["table"]]["two hints"] / old[x["table"]]["formula"] for x in ok])
    geo = lambda d: f"{100 * (1 - np.exp(d.mean())):.1f}\\%"  # noqa: E731
    number(firstwins=int((short_gap < 0).sum()), firstp=f"{wilcoxon(short_gap).pvalue:.3f}", fullgeo=geo(full_gap), firstgeo=geo(short_gap),
           gapp=f"{wilcoxon(full_gap - short_gap).pvalue:.2f}", restranks=total("ranks", ok[1:]), resthints=total("two hints", ok[1:]),
           hintsbelow=sum(x["two hints"] < x["as it is"] for x in ok), ranksbelow=sum(x["ranks"] < x["as it is"] for x in ok))
    cell = lambda x, arm: pct(x[arm], x["as it is"]) if x[arm] else "---"  # noqa: E731
    table("full", "lrrrrr", "Held-out table & MiB & As it is & Moved & Ranks & Hints",
          [f"\\texttt{{{x['table'].replace('_', chr(92) + '_')}}} & {x['bytes'] / 2 ** 20:.1f} & {num(x['as it is'])} & {cell(x, 'moved')} & {cell(x, 'ranks')} & {cell(x, 'two hints')}" for x in r]
          + ["\\midrule", f"Total ({len(ok)} tables) & {sum(x['bytes'] for x in ok) / 2 ** 20:.1f} & {num(sum(x['as it is'] for x in ok))} & "
             + " & ".join(total(m).replace("\\%", "") for m in ("moved", "ranks", "two hints"))])

    # figure: one row per table
    style()
    fig, ax = plt.subplots(figsize=(4.6, 0.21 * len(ok) + 0.9))
    for y, x in enumerate(reversed(ok)):
        rk, h = (100 * (x[m] / x["as it is"] - 1) for m in ("ranks", "two hints"))
        ax.plot([rk, h], [y, y], color="#c8c8c8", lw=2, zorder=1, solid_capstyle="round")
        ax.scatter([rk], [y], s=34, marker="D", color=ORANGE, zorder=2, edgecolor="white", linewidth=0.8, label="cells replaced by ranks" if not y else None)
        ax.scatter([h], [y], s=44, color=BLUE, zorder=3, edgecolor="white", linewidth=0.8, label="cells kept, predictions as hints" if not y else None)
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.set_yticks(range(len(ok)), [f"{x['table'].split('/')[1]}  ({x['bytes'] / 2 ** 20:.1f} MiB)" for x in reversed(ok)])
    ax.set_xlabel("change of the CM3 archive against the table as it is (%)")
    ax.grid(axis="x", color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2, frameon=False)
    save(fig, "full-length")


# ---------------------------------------------------------------- 6 the limit of searching

def limit():
    d = json.loads((RES / "search-limit/counting.json").read_text())
    style()
    fig, ax = plt.subplots(figsize=(4.3, 3.1))
    ax.plot([16, 40], [16, 40], color=MUTED, lw=1, ls=(0, (4, 3)), zorder=1)
    ax.annotate("bits gained = bits to name the rule", (25.5, 12.3), color=MUTED, fontsize=7.5)
    ax.scatter([x[1] for x in d["real"]], [x[2] for x in d["real"]], s=26, color=BLUE, edgecolor="white", linewidth=0.7, label="real and random data", zorder=3)
    ax.scatter([x[1] for x in d["planted"]], [x[2] for x in d["planted"]], s=30, marker="D", color=ORANGE, edgecolor="white", linewidth=0.7,
               label="planted: made by a rule of the family", zorder=3)
    ax.set_yscale("log", base=2)
    ax.set_yticks([16, 64, 256, 1024], ["16", "64", "256", "1024"])
    ax.set_ylim(11, 4000)
    ax.set_xlim(16, 40)
    ax.set_xlabel("bits needed to name the best candidate")
    ax.set_ylabel("bits it reproduces")
    ax.grid(color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=2, frameon=False, handletextpad=0.2, columnspacing=1)
    save(fig, "search-limit")
    gap = [x[2] - x[1] for x in d["real"]]
    number(limitn=len(gap), limitbest=f"{max(gap):+.0f}", limitworst=f"{min(gap):+.0f}".replace("-", "$-$"))


def replication():
    pairs = [(x[a], y[b]) for x in rows("replication/hints-held-out-sample.jsonl") for y, arms in (
        (by_table("hints/held-out.jsonl")[x["table"]], ("as it is", "moved", "formula hint", "lookup hint", "two hints", "wrong rows")),
        (by_table("hints/ordered-held-out.jsonl")[x["table"]], ("ranks, moved",))) for a in arms for b in (a,)]
    n = len({x["table"] for x in rows("replication/hints-held-out-sample.jsonl")})
    number(repn=n, reparchives=len(pairs), repsame=sum(a == b for a, b in pairs), repworst=max(abs(a - b) for a, b in pairs))


def style():
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Latin Modern Roman", "CMU Serif", "DejaVu Serif"], "font.size": 8.5, "axes.edgecolor": MUTED, "axes.linewidth": 0.6,
                         "axes.spines.top": False, "axes.spines.right": False, "xtick.color": MUTED, "ytick.color": INK, "ytick.major.size": 0, "text.color": INK,
                         "axes.labelcolor": INK, "legend.fontsize": 8, "pdf.fonttype": 42})


def save(fig, name):
    if "--check" not in sys.argv:
        OUT.mkdir(exist_ok=True)
        fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None})
        fig.savefig(OUT / f"{name}.svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)


def finish(name):
    """Writes the tables and the numbers, or compares them with the ones that are there."""
    FILES[name + ".tex"] = f"% written by {Path(sys.argv[0]).name}\n" + "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in sorted(NUMBERS.items()))
    if "--check" in sys.argv:
        bad = [f for f, t in FILES.items() if not (OUT / f).exists() or (OUT / f).read_text() != t]
        sys.exit(f"differs from the records: {bad}" if bad else 0)
    OUT.mkdir(exist_ok=True)
    for f, t in FILES.items():
        (OUT / f).write_text(t)
    print("".join(f"{k} = {v}\n" for k, v in NUMBERS.items()))


if __name__ == "__main__":
    for part in (columns, formulas, recurrences, hints, long_tables, full_length, limit, replication):
        part()
    finish("numbers")
