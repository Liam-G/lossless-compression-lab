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
sys.path.insert(0, str(ROOT / "paper"))
import robust as R  # noqa: E402                          use 18: families, Holm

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
    p = R.note(f"two methods on {len(d)} tables of {int(a0.sum())} bytes", wilcoxon(d).pvalue)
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


# ---------------------------------------------------------------- 5.4 the formulas under a stronger mixer (use 12)

def stronger():
    """paq8px, without and with the number model of the sequel, on the first 256 KiB of the held-out tables where the search kept a formula."""
    from experiments.frozen import summary_numbers as SN
    r, f = rows("formulas/paq8px-held-out.jsonl"), by_table("formulas/held-out.jsonl")
    assert not [x for x in r if "error" in x], "errors in the run with paq8px"
    size, length = {}, {}
    for x in r:
        assert x["arm"] not in size.setdefault(x["table"], {}) and length.setdefault(x["table"], x["bytes"]) == x["bytes"], "an archive made twice, or not the same bytes"
        size[x["table"]][x["arm"]] = x["size"]
    assert set(size) == {t for t, x in f.items() if x["packed"]}, "not the tables with a formula"
    complete = all(len(v) == 6 for v in size.values())
    exact_ones = {t: v for t, v in size.items() if exact(f[t])}
    estimates = {t: v for t, v in size.items() if t not in exact_ones}
    small = lambda q: f"{q:.2f}" if q >= 0.01 else f"{q:.3f}" if q >= 0.001 else "<0.001"  # noqa: E731
    body = []
    for part in (("cmranks", "CM3, formulas", "CM3", "CM3: ranks / table"), None,
                             ("pq", "paq8px, formulas", "paq8px", "\\textbf{paq8px: ranks / table}"),
                             ("pqexact", "paq8px, formulas", "paq8px", "\\quad exact formulas"), ("pqestimates", "paq8px, formulas", "paq8px", "\\quad estimates"),
                             ("pqmodel", "paq8px + numbers, formulas", "paq8px + numbers", "paq8px$^{+}$: ranks / table"),
                             ("pqmodelexact", "paq8px + numbers, formulas", "paq8px + numbers", "\\quad exact formulas"),
                             ("pqmodelestimates", "paq8px + numbers, formulas", "paq8px + numbers", "\\quad estimates"), None,
                             ("pqnumbers", "paq8px + numbers", "paq8px", "paq8px$^{+}$ / paq8px"),
                             ("pqagainst", "paq8px + numbers", "paq8px, formulas", "paq8px$^{+}$ / paq8px with ranks"),
                             ("pqboth", "paq8px + numbers, formulas", "paq8px", "paq8px$^{+}$ with ranks / paq8px"), None,
                             ("pqbase", "paq8px", "CM3", "paq8px / CM3")):
        if part is None:
            body.append("\\midrule")
            continue
        key, a, b, label = part
        c = SN.compare(exact_ones if key.endswith("exact") else estimates if key.endswith("estimates") else size, a, b)
        if c is not None:
            R.note(f"{a} / {b}: {c['tables']} tables, {c['bytes'][1]} bytes", c["Wilcoxon p"])
        if c is None or c["tables"] < len(estimates if key.endswith("estimates") else exact_ones if key.endswith("exact") else size):      # the arms with the number model, if they did not end
            continue
        ci = "$[{:+.1f}, {:+.1f}]$".format(*c["95% interval of the mean"])
        body.append(f"{label} & {c['tables']} & {num(c['bytes'][1])} & {num(c['bytes'][0])} & ${c['total %']:+.1f}$ & ${c['mean %']:+.1f}$ & {ci} & {c['smaller in']} & ${small(c['Wilcoxon p'])}$")
        number(**{f"{key}total": f"${c['total %']:+.1f}$\\%", f"{key}mean": f"${c['mean %']:+.1f}$\\%", f"{key}wins": c["smaller in"], f"{key}losses": c["larger in"], f"{key}n": c["tables"],
                  f"{key}ci": ci, f"{key}p": small(c["Wilcoxon p"]), f"{key}old": num(c["bytes"][1]), f"{key}new": num(c["bytes"][0]),
                  f"{key}ptext": "$p" + ("" if small(c["Wilcoxon p"]).startswith("<") else "=") + small(c["Wilcoxon p"]) + "$"})
    body = [x for i, x in enumerate(body) if not (x.endswith("rule") and (i == 0 or body[i - 1].endswith("rule")))]      # no empty group
    table("stronger", "@{}lrrrrrrrr@{}", "New against old & $n$ & Old bytes & New bytes & Total & Mean & 95\\% CI & Smaller & $p$", body)
    # how much of the saving of the ranks in CM3 is left in paq8px, and with the number model
    share = lambda new, base: 100 * (1 - sum(v[new] for v in size.values()) / sum(v[base] for v in size.values()))  # noqa: E731
    number(pqshare=f"{100 * share('paq8px, formulas', 'paq8px') / share('CM3, formulas', 'CM3'):.0f}\\%", pqmib=f"{sum(length.values()) / 2 ** 20:.1f}",
           pqcut=sum(f[t]["bytes"] > length[t] for t in size), pqhours=f"{sum(x['seconds'] for x in r if x['arm'].startswith('paq8px')) / 3600:.0f}")
    if complete:
        number(pqmodelshare=f"{100 * share('paq8px + numbers, formulas', 'paq8px + numbers') / share('CM3, formulas', 'CM3'):.0f}\\%")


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
    number(firstwins=int((short_gap < 0).sum()), firstp=f"{R.note('hints against ranks at 2 MiB, the long tables', wilcoxon(short_gap).pvalue):.3f}", fullgeo=geo(full_gap), firstgeo=geo(short_gap),
           gapp=f"{R.note('hints against ranks, full length against 2 MiB', wilcoxon(full_gap - short_gap).pvalue):.2f}", restranks=total("ranks", ok[1:]), resthints=total("two hints", ok[1:]),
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


# ---------------------------------------------------------------- 7 the record holder as a target

def record():
    """cmix-max-flex 1.2, read as bytes (experiments/record.py)."""
    raw = rows("record/tools.jsonl")
    assert not any("error" in r for r in raw), "a tool failed"
    general = ["xz -9e", "zstd -19 --long=27", "bzip2 -9", "brotli -q 11", "PPMd (7z, order 16)"]
    whole = {(r["part"], r["tool"]): r for r in raw if "piece" not in r and "as" not in r}
    signed = lambda n: f"${n:+,}$".replace(",", "\\,")  # noqa: E731
    share = lambda new, old: f"${100 * (new / old - 1):+.2f}$"  # noqa: E731
    body = []
    for part, label in (("program", "program of the archive"), ("program of the compressor", "program of the compressor"), ("hints and order", "dictionary hints, article order"), ("weights", "weights of the network"),
                        ("coded text", "coded text"), ("random bytes", "\\emph{random bytes}")):
        best = min(general, key=lambda t: whole[part, t]["size"])
        r = whole[part, best]
        own = [x for x in raw if x["part"] == part and x["tool"] == "CM3" and "as" not in x]
        paq = [x for x in raw if x["part"] == part and x["tool"] == "paq8px -6" and "as" not in x]
        cells = [share(sum(x["size"] for x in v), sum(x["bytes"] for x in v)) if v else "" for v in (own, paq)]
        body.append(f"{label} & {num(r['bytes'])} & {signed(r['size'] - r['bytes'])} & {best.split()[0]} & {cells[0]} & {cells[1]}")
        key = part.split()[0] if part != "program of the compressor" else "compressor"
        number(**{f"record{key}bytes": num(r["bytes"]), f"record{key}best": signed(r["size"] - r["bytes"]), f"record{key}tool": best.split()[0]})
        number(**{f"record{key}added": num(r["size"] - r["bytes"])})
        assert r["size"] > r["bytes"], "a general tool made a part smaller"
        if own and paq:
            number(**{f"record{key}own": share(sum(x["size"] for x in own), sum(x["bytes"] for x in own)) + "\\%",
                      f"record{key}paq": share(sum(x["size"] for x in paq), sum(x["bytes"] for x in paq)) + "\\%"})
    for key, part in (("program", "program"), ("compressor", "program of the compressor")):
        paq = [x for x in raw if x["part"] == part and x["tool"] == "paq8px -6"][0]
        assert paq["size"] < paq["bytes"]
        number(**{f"record{key}shorter": paq["bytes"] - paq["size"]})
    table("record", "lrrlrr", "Part & Bytes & \\multicolumn{2}{l}{Best of five tools} & CM3 & paq8px", body)
    # the two published files together: what a long window finds is what they hold twice
    pair = min((r for r in raw if r["part"] == "comp9 + archive9"), key=lambda r: r["size"])
    number(recordpair=num(pair["bytes"]), recordpairsaved=num(pair["bytes"] - pair["size"]), recordweights=num(whole["weights", "xz -9e"]["bytes"]),
           recordarchive=num(whole["program", "xz -9e"]["bytes"] + whole["weights", "xz -9e"]["bytes"] + whole["coded text", "xz -9e"]["bytes"] + 8))
    # bytes written as numbers: larger first, then smaller, but not smaller than the bytes
    as_table = {(r["part"], r["tool"]): r for r in raw if "as" in r}
    for part in ("weights", "coded text", "random bytes"):
        mine = {t: r for (q, t), r in as_table.items() if q == part}
        if not mine:
            continue
        best = min(mine, key=lambda t: mine[t]["size"])
        r, key = mine[best], part.split()[0]
        number(**{f"table{key}text": num(r["bytes"]), f"table{key}bytes": num(r["of bytes"]), f"table{key}best": num(r["size"]),
                  f"table{key}over": f"{100 * (r['size'] / r['of bytes'] - 1):.1f}\\%", f"table{key}tool": best})
        assert mine["CM3 + formulas"]["size"] == mine["CM3, told the columns"]["size"], "the search kept a formula"
        assert r["size"] > r["of bytes"] and (part != "coded text" or best == "paq8px + numbers")
        for name, tool in (("formulas", "CM3 + formulas"), ("plain", "CM3, told the columns")):
            if tool in mine:
                number(**{f"table{key}{name}": num(mine[tool]["size"])})

    d = json.loads((RES / "record/search.json").read_text())
    z = {part: [abs(v) for k, v in d["statistics"][part].items() if k.endswith("z")] for part in ("coded text", "weights", "program")}
    number(recordprogrampairs=f"{d['statistics']['program']['chi-square of pairs, z']:.1f}", recordothersz=f"{max(z['coded text'] + z['weights']):.1f}")
    assert max(z["coded text"] + z["weights"]) < 3 < d["statistics"]["program"]["chi-square of pairs, z"]
    bits = lambda v, digits=1: f"${v:+.{digits}f}$"  # noqa: E731
    names = {"seeds": ("seeds of xorshift32", "$2^{32}$"), "roots": ("digits of $\\sqrt{n}$", "$2^{24}$"), "recurrence": ("linear recurrences", "all"),
             "fraction": ("fractions $p/q$", "all"), "power": ("$r^k+d$, $k\\le16$", "all")}
    body, worst, best = [], 0, 0
    for family, (label, count) in names.items():
        f = d["families"][family]
        real = [f[x]["saving"] for x in ("coded text", "weights", "program")]
        worst, best = min(worst, *real), max(best, *real)
        assert f["planted"]["saving"] > 1000 and max(real) < 8, "a planted rule was missed, or a rule was found"
        body.append(f"{label} & {count} & " + " & ".join(bits(v) for v in real) + f" & {bits(f['random bytes']['saving'])} & {bits(f['planted']['saving'], 0)}")
    table("record-search", "llrrrrr", "Family of rules & Rules & Coded text & Weights & Program & Random & Planted", body)
    number(recordwindow=d["window bits"], recordwindows=num(sum(v for k, v in d["windows"].items() if k != "random bytes")), recordsearchbest=bits(best), recordsearchworst=bits(worst),
           recordsearchrandom=bits(max(f["random bytes"]["saving"] for f in d["families"].values())),
           recordrandomworst=bits(min(f["random bytes"]["saving"] for f in d["families"].values())), recordcodedwindows=num(d["windows"]["coded text"]),
           recordplantedleast=num(round(min(f["planted"]["saving"] for f in d["families"].values()))),
           recordnumber=num(d["whole program as a number"]["bits"]), recordnumbercost=f"{-d['whole program as a number']['saving as r^k + d, k up to 5']:.0f}")
    assert d["whole program as a number"]["saving as r^k + d, k up to 5"] < 0


    # figure: the coded text against the law of fair bits, in the two families where the law is known exactly
    style()
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.5), gridspec_kw={"wspace": 0.28})
    n = d["windows"]["coded text"]
    seeds = {part: {int(k) - 32: v for k, v in d["families"]["seeds"][part]["windows by value"].items()} for part in ("coded text", "random bytes")}
    length = {part: {(d["window bits"] - 11 - int(k)) // 2 - d["window bits"] // 2: v for k, v in d["families"]["recurrence"][part]["windows by value"].items()}
              for part in ("coded text", "random bytes")}
    for ax, counts, law, label in ((axes[0], seeds, lambda k: 2.0 ** -(k + 1), "bits reproduced beyond the 32 of the seed"),
                                   (axes[1], length, lambda k: 0.5 if k == 0 else 4.0 ** -k if k > 0 else 4.0 ** k / 2, "shortest recurrence, distance from 1024")):
        ks = range(min(min(c) for c in counts.values()), max(max(c) for c in counts.values()) + 1)
        ax.plot(ks, [n * law(k) for k in ks], color=MUTED, lw=0.8, zorder=1, label="fair bits")
        ax.scatter(list(counts["random bytes"]), list(counts["random bytes"].values()), s=34, facecolor="none", edgecolor=ORANGE, linewidth=0.9, zorder=2, label="random bytes")
        ax.scatter(list(counts["coded text"]), list(counts["coded text"].values()), s=9, color=BLUE, zorder=3, label="coded text")
        ax.set_yscale("log")
        ax.set_ylim(0.5, 2 * n)
        ax.set_xlabel(label)
        ax.grid(color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("windows")
    axes[0].legend(loc="upper right", frameon=False, handletextpad=0.3)
    save(fig, "record-law")


def record_others():
    """The three entries below cmix-max-flex in the benchmark on 31 December 2026, their files read whole (experiments/record.py, others-*)."""
    raw = rows("record/others-tools.jsonl")
    assert not any("error" in r for r in raw), "a tool failed"
    d = json.loads((RES / "record/others-search.json").read_text())
    entries = ["eternal-sunshine 1.0", "cmix-harbor 1.0", "cmix-ma77e f3b"]
    assert sorted({r["entry"] for r in raw}) == sorted(entries) == sorted(d["windows"])
    general = ["xz -9e", "zstd -19 --long=27", "bzip2 -9", "brotli -q 11", "PPMd (7z, order 16)"]
    signed = lambda n: f"${n:+,}$".replace(",", "\\,")  # noqa: E731
    share = lambda v: 100 * (sum(x["size"] for x in v) / sum(x["bytes"] for x in v) - 1)  # noqa: E731
    bits = lambda v, digits=1: f"${v:+.{digits}f}$"  # noqa: E731
    body, added, own, paq, over, rule, cost, pair, comp, saved, compfront, front, last = [], [], [], [], [], [], [], [], [], [], [], {}, {}
    for e in entries:
        mine = [r for r in raw if r["entry"] == e]
        whole = {r["tool"]: r for r in mine if r["part"] == "archive9" and "piece" not in r and "as" not in r}
        best = min(general, key=lambda t: whole[t]["size"])
        a = whole[best]
        cm3 = [r for r in mine if r["part"] == "archive9" and r["tool"] == "CM3" and "as" not in r]
        px = {r["piece"]: r for r in mine if r["part"] == "archive9" and r["tool"] == "paq8px -6" and "as" not in r}
        tab = [r for r in mine if "as" in r]
        assert len(whole) == 5 and len(cm3) == 1 and len(px) == 3 and len(tab) == 8
        t = min(tab, key=lambda r: r["size"])
        families = {f: v[e] for f, v in d["families"].items()}
        top = max(families.values(), key=lambda v: v["saving"])
        as_number = d["whole files as numbers"][f"{e}, archive9"]["saving as r^k + d, k up to 5"]
        added.append(a["size"] - a["bytes"]); own.append(share(cm3)); paq.append(share([px["middle"]])); over.append(100 * (t["size"] / t["of bytes"] - 1))
        front[e], last[e] = px["first"]["bytes"] - px["first"]["size"], px["last"]["bytes"] - px["last"]["size"]      # bytes that paq8px takes from the two ends
        rule.append(top["saving"])
        cost.append(as_number)
        body.append(f"{e} & {num(a['bytes'])} & {signed(a['size'] - a['bytes'])} & ${share(cm3):+.2f}$ & ${paq[-1]:+.2f}$ & ${over[-1]:+.1f}$ & {bits(top['saving'])} & {bits(as_number, 0)}")
        both = [r for r in mine if r["part"] == "comp9 + archive9"]
        if both:
            c = {r["tool"]: r for r in mine if r["part"] == "comp9" and "piece" not in r}
            pair.append(min(r["size"] for r in both) - a["bytes"])           # the two files together against the archive alone
            saved.append(both[0]["bytes"] - min(r["size"] for r in both))
            comp.append(min(c[t]["size"] for t in general) - c["xz -9e"]["bytes"])
            compfront.append([r["bytes"] - r["size"] for r in mine if r["part"] == "comp9" and r["tool"] == "paq8px -6"][0])
            assert c["CM3"]["size"] > c["CM3"]["bytes"]
    table("record-others", "@{}lrrrrrrr@{}", "Entry & Bytes & Tools & CM3 & paq8px & As table & Rule & Number", body)
    assert min(added) > 0 and min(own) > 0 and min(paq) > 0 and min(over) > 0 and min(pair) > 0 and min(comp) > 0, "something made a file smaller"
    # the one gain, as on the record holder, is where the programs are: paq8px takes a little from the first 256 KiB of every file
    sun = "eternal-sunshine 1.0"
    cmix = [front[e] for e in entries if e != sun]
    assert 0 < min(cmix + compfront) and max(cmix + compfront) < 300 < front[sun] and last[sun] > 0 > max(last[e] for e in entries if e != sun)
    numbers = [v["saving as r^k + d, k up to 5"] for k, v in d["whole files as numbers"].items() if k not in ("random bytes", "planted")]
    planted = d["whole files as numbers"]["planted"]
    assert len(numbers) == 7 and max(numbers) < 0 and planted["saving as r^k + d, k up to 5"] > 0.7 * planted["bits"]
    assert all(f["planted"]["saving"] > 1000 for f in d["families"].values())
    where = [(f, e, v[e]) for f, v in d["families"].items() for e in entries if v[e]["saving"] == max(rule)]
    assert len(where) == 1 and where[0][:2] == ("fraction", "eternal-sunshine 1.0")
    # the best of everything else: every other family and entry, and in that family and entry every other window
    rest = [v[e]["saving"] for f, v in d["families"].items() for e in entries if (f, e) != where[0][:2]] + [where[0][2]["saving of the next best"]]
    assert max(rest) < 8 and where[0][2]["at byte"] < 192969 + 21965 + 2712, "the one find is not at the front, where the entry says its program and its ZIP file are"
    number(otherswindows=num(sum(d["windows"].values())), othersaddedleast=num(min(added)), othersaddedmost=num(max(added)),
           othersownleast=f"{min(own):.2f}\\%", othersownmost=f"{max(own):.2f}\\%", otherspaqleast=f"{min(paq):.2f}\\%", otherspaqmost=f"{max(paq):.2f}\\%",
           othersoverleast=f"{min(over):.1f}\\%", othersrule=f"{max(rule):.1f}", othersruleat=num(where[0][2]["at byte"]), othersrulerest=bits(max(rest)),
           othersruleworst=bits(min(v[e]["saving"] for v in d["families"].values() for e in entries)),
           othersnumberleast=f"{-max(numbers):.0f}", othersnumbermost=f"{-min(numbers):.0f}", othersnumberrandom=f"{-d['whole files as numbers']['random bytes']['saving as r^k + d, k up to 5']:.0f}",
           othersnumberbits=f"{max(v['bits'] for v in d['whole files as numbers'].values()) / 1e6:.0f}", otherspairleast=num(min(pair)), otherspairmost=num(max(pair)), otherssavedleast=f"{min(saved) / 1e6:.2f}", otherssavedmost=f"{max(saved) / 1e6:.2f}",
           otherscompleast=num(min(comp)), otherscompmost=num(max(comp)), othersfrontleast=min(cmix + compfront), othersfrontmost=max(cmix + compfront),
           othersfrontsunshine=num(front[sun]), otherslastsunshine=last[sun], othersfrontshare=f"{100 * front[sun] / d['statistics'][sun]['bytes']:.3f}\\%")


# ---------------------------------------------------------------- use 18: tables of one package as one family; many tests; the whole population

def families():
    """The main comparisons again with packages resampled, their spread, and each package left out. Computed after the runs."""
    pair = lambda v, digits=1: "$[{:+.{d}f}, {:+.{d}f}]$".format(*v, d=digits)  # noqa: E731
    change = lambda v: f"${round(v, 1) + 0.0:+.1f}$"  # noqa: E731
    small = lambda q: f"{q:.2f}" if q >= 0.01 else f"{q:.3f}" if q >= 0.001 else "<0.001"  # noqa: E731
    body = []
    paq = {}
    for x in rows("formulas/paq8px-held-out.jsonl"):
        paq.setdefault(x["table"], {})[x["arm"]] = x["size"]
    full = {x["table"]: x for x in rows("full-length/held-out.jsonl") if x.get("ranks")}
    for part, word in (("held-out", "H"), ("development", "D")):
        h, old = by_table(f"hints/{part}.jsonl"), by_table(f"formulas/cm3-{part}.jsonl")
        get = lambda d, k: {t: v[k] for t, v in d.items()}  # noqa: E731
        parts = [(f"fam{word}ranks", get(old, "formula"), get(old, "original"), "ranks / table"), (f"fam{word}hints", get(h, "two hints"), get(h, "as it is"), "both hints / table"),
                 (f"fam{word}gap", get(h, "two hints"), get(old, "formula"), "\\textbf{both hints / ranks}")]
        if part == "held-out":
            parts += [("famstronger", get(paq, "paq8px, formulas"), get(paq, "paq8px"), "paq8px, 256\\,KiB: ranks / table"),
                      ("famfull", get(full, "two hints"), get(full, "ranks"), "full length: both hints / ranks")]
        if body:
            body.append("\\midrule")
        body.append(f"\\multicolumn{{10}}{{@{{}}l}}{{\\emph{{{'Held-out' if part == 'held-out' else 'Development'}}}}}")
        for key, new, base, label in parts:
            g = R.stats(new, base, R.package)
            R.note(f"families: {key}", g["p, families"])
            body.append(f"\\quad {label} & {g['tables']} & {change(g['total %'])} & {pair(g['interval of the total, families'])} & {change(g['mean %'])} & {pair(g['interval of the mean, families'])} & "
                        f"{change(g['quartiles %'][1])} & {pair([g['quartiles %'][0], g['quartiles %'][2]])} & {g['families smaller']}/{g['families']} & ${small(g['p, families'])}$")
            number(**{f"{key}ci": pair(g["interval of the mean, families"]), f"{key}totalci": pair(g["interval of the total, families"]), f"{key}p": small(g["p, families"]),
                      f"{key}mean": change(g["mean %"]) + "\\%", f"{key}total": change(g["total %"]) + "\\%", f"{key}median": change(g["quartiles %"][1]) + "\\%",
                      f"{key}quartiles": pair([g["quartiles %"][0], g["quartiles %"][2]]), f"{key}out": pair(g["a family out, total %"]), f"{key}n": g["families"],
                      f"{key}wins": g["families smaller"], f"{key}narrow": pair(g["90% interval of the mean, families"]), f"{key}level": "yes" if R.level(g) else "no",
                      f"{key}outfive": change(g["total without the tables that save most %"][5]) + "\\%", f"{key}mover": g["family that moves the total most"].replace("_", "\\_"),
                      f"{key}without": change(g["total without it %"]) + "\\%"})
    table("families", "@{}lrrrrrrrrr@{}", "Comparison & $n$ & Total & 95\\% CI & Mean & 95\\% CI & Median & Quartiles & Packages & $p$", body)


def whole_population():
    """The saving of the formulas over all held-out tables that were searched, not only those where one was kept."""
    name = "formulas/cm3-held-out-none.jsonl"
    none, f = rows(name), by_table("formulas/held-out.jsonl")
    assert not [x for x in none if "error" in x] and {x["table"] for x in none} == {t for t, x in f.items() if not x["packed"]}, "not the tables without a formula"
    old, h = rows("formulas/cm3-held-out.jsonl"), by_table("hints/held-out.jsonl")
    rest, rest_hints = sum(x["original"] for x in none), sum(x["as it is"] for x in none)
    ranks = 100 * ((sum(x["formula"] for x in old) + rest) / (sum(x["original"] for x in old) + rest) - 1)
    hints_ = 100 * ((sum(x["two hints"] for x in h.values()) + rest_hints) / (sum(x["as it is"] for x in h.values()) + rest_hints) - 1)
    best = 100 * ((sum(min(h[x["table"]]["as it is"], h[x["table"]]["two hints"], x["formula"]) for x in old) + rest_hints) / (sum(x["as it is"] for x in h.values()) + rest_hints) - 1)
    number(wholen=len(old) + len(none), wholenone=len(none), wholeranks=f"${ranks:+.1f}$\\%", wholehints=f"${hints_:+.1f}$\\%", wholebest=f"${best:+.1f}$\\%",
           wholeshare=f"{100 * rest / (sum(x['original'] for x in old) + rest):.0f}\\%", wholebytes=num(sum(x["original"] for x in old) + rest))


def proxy():
    """The search accepts a formula by what it does to the xz archive. How well does that stand in for what it does under CM3? Computed afterwards."""
    from scipy.stats import spearmanr
    out = {}
    for part, key in (("held-out", "H"), ("development", "D")):
        f, c, h = by_table(f"formulas/{part}.jsonl"), by_table(f"formulas/cm3-{part}.jsonl"), by_table(f"hints/{part}.jsonl")
        found = sorted(t for t, r in f.items() if r["packed"])
        assert set(found) == set(c) == set(h)
        xz = np.array([100 * (SF.size(f[t]["formula"]) / SF.size(f[t]["original"]) - 1) for t in found])
        ranks = np.array([100 * (c[t]["formula"] / c[t]["original"] - 1) for t in found])
        hint = np.array([100 * (h[t]["two hints"] / h[t]["as it is"] - 1) for t in found])
        ex = np.array([exact(f[t]) for t in found])
        out[key] = dict(rho=spearmanr(xz, ranks).statistic, rhohints=spearmanr(xz, hint).statistic, xzsmaller=int((xz < 0).sum()), rankslarger=int((ranks > 0).sum()),
                        rankslargerestimates=int(((ranks > 0) & ~ex).sum()), hintslarger=int((hint > 0).sum()), bothlarger=int(((ranks > 0) & (hint > 0)).sum()),
                        med={k: (np.median(v[ex]), np.median(v[~ex])) for k, v in (("xz", xz), ("ranks", ranks), ("hints", hint))})
    g, d = out["H"], out["D"]
    m = lambda v: f"${v:+.1f}$\\%"  # noqa: E731
    number(proxyrho=f"{g['rho']:.2f}", proxyrhohints=f"{g['rhohints']:.2f}", proxyxzsmaller=g["xzsmaller"], proxyxzother=len(by_table("formulas/cm3-held-out.jsonl")) - g["xzsmaller"], proxyrankslarger=g["rankslarger"], proxyrankslargerestimates=g["rankslargerestimates"],
           proxyhintslarger=g["hintslarger"], proxybothlarger=g["bothlarger"], proxyexactxz=m(g["med"]["xz"][0]), proxyexactranks=m(g["med"]["ranks"][0]), proxyexacthints=m(g["med"]["hints"][0]),
           proxyestimatesxz=m(g["med"]["xz"][1]), proxyestimatesranks=m(g["med"]["ranks"][1]), proxyestimateshints=m(g["med"]["hints"][1]),
           proxydevrho=f"{d['rho']:.2f}", proxydevrankslarger=d["rankslarger"], proxydevhintslarger=d["hintslarger"])
    # what the search costs in time, over every table it read, with or without a formula at the end
    held = rows("formulas/held-out.jsonl")
    number(searchhours=f"{sum(r['seconds'] for r in held) / 3600:.1f}", searchpermb=f"{sum(r['seconds'] for r in held) / sum(r['bytes'] for r in held) * 1e6:.0f}",
           searchmb=f"{sum(r['bytes'] for r in held) / 1e6:.0f}")


def many_tests():
    h = R.holm()
    raw, kept = [x for x in h if x[1] < 0.05], [x for x in h if x[2] < 0.05]
    print("tests that are below 0.05 only before the correction:", *[f"{x[0]}  p={x[1]:.4f}" for x in raw if x[2] >= 0.05], sep="\n  ")
    number(tests=len(h), testsraw=len(raw), testskept=len(kept), testslost=len(raw) - len(kept))


def replication():
    pairs = [(x[a], y[b]) for x in rows("replication/hints-held-out-sample.jsonl") for y, arms in (
        (by_table("hints/held-out.jsonl")[x["table"]], ("as it is", "moved", "formula hint", "lookup hint", "two hints", "wrong rows")),
        (by_table("hints/ordered-held-out.jsonl")[x["table"]], ("ranks, moved",))) for a in arms for b in (a,)]
    n = len({x["table"] for x in rows("replication/hints-held-out-sample.jsonl")})
    number(repn=n, reparchives=len(pairs), repsame=sum(a == b for a, b in pairs), repworst=max(abs(a - b) for a, b in pairs))


def style():
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Latin Modern Roman", "CMU Serif", "DejaVu Serif"], "font.size": 8.5, "axes.edgecolor": MUTED, "axes.linewidth": 0.6,
                         "axes.spines.top": False, "axes.spines.right": False, "xtick.color": MUTED, "ytick.color": INK, "ytick.major.size": 0, "text.color": INK,
                         "axes.labelcolor": INK, "legend.fontsize": 8, "pdf.fonttype": 42, "svg.hashsalt": "paper"})   # the salt keeps the names inside the SVG files the same from run to run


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
    for part in (columns, formulas, recurrences, hints, stronger, long_tables, full_length, limit, record, record_others, replication, families, whole_population, proxy, many_tests):
        part()
    finish("numbers")
