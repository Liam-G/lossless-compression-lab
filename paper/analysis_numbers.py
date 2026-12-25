"""Every number, table and figure of the second paper (numbers.tex), from the records in ../results/numbers.

    python3 paper/analysis_numbers.py            writes paper/generated/line-*
    python3 paper/analysis_numbers.py --check    fails if the tables and numbers there differ from what the records give
"""
import json
import math
import re

import numpy as np

import analysis as A                       # the helpers of the first paper
from analysis import BLUE, INK, MUTED, ORANGE, num, number, plt, rows, table
from experiments import numbers as N
from experiments.frozen import summary_numbers as SN

GREY = "#c8c8c8"


def change(v, digits=1):
    return f"${round(v, digits) + 0.0:+.{digits}f}$"


def small(p):
    if p >= 0.001:
        return f"{p:.2f}" if p >= 0.01 else f"{p:.3f}"
    e = math.floor(math.log10(p))
    return f"{p / 10 ** e:.0f}\\times10^{{{e}}}"


# ---------------------------------------------------------------- the second population

def population():
    raw = rows("numbers/openml.jsonl")
    size = {}
    for r in raw:
        size.setdefault(r["table"], {}).update({r["arm"]: r["size"]} if "size" in r else {})
    errors = [r for r in raw if "error" in r]
    of = lambda a, b: SN.compare(size, a, b)  # noqa: E731
    interval = lambda c: "$[{:+.1f}, {:+.1f}]$".format(*c["95% interval of the mean"])  # noqa: E731
    line = lambda label, c: (f"{label} & {change(c['total %'])} & {change(c['mean %'])} & {interval(c)} & {c['smaller in']}/{c['tables']} & {change(c['largest loss %'])} & "  # noqa: E731
                             f"${small(c['Wilcoxon p'])}$")
    table("line-openml", "lrrrrrr", "New program against old & Total & Mean & 95\\% CI & Smaller & Worst & $p$", [
        line("\\textbf{paq8px + numbers / paq8px}", of("paq8px + numbers", "paq8px")), "\\midrule",
        line("CM3 + numbers / CM3", of("numbers", "cm3")),
        line("\\quad cells in quotes", of("cells", "cm3")),
        line("\\quad values", of("values", "cells")),
        line("\\quad origins", of("numbers", "values")), "\\midrule",
        line("CM3 / paq8px", of("cm3", "paq8px")),
        line("CM3 + numbers / paq8px", of("numbers", "paq8px")), "\\midrule",
        line("formulas / CM3", of("formulas", "cm3")),
        line("formulas, on top of numbers", of("numbers + formulas", "numbers"))])
    for key, a, b in (("main", "paq8px + numbers", "paq8px"), ("own", "numbers", "cm3"), ("cells", "cells", "cm3"), ("values", "values", "cells"), ("origins", "numbers", "values"),
                      ("base", "cm3", "paq8px"), ("cross", "numbers", "paq8px"), ("formulas", "formulas", "cm3"), ("both", "numbers + formulas", "numbers"),
                      ("against", "numbers", "formulas"), ("xz", "paq8px + numbers", "xz -9e")):
        c = of(a, b)
        number(**{f"{key}total": change(c["total %"]) + "\\%", f"{key}mean": change(c["mean %"]) + "\\%", f"{key}median": change(c["median %"]) + "\\%", f"{key}wins": c["smaller in"],
                  f"{key}losses": c["larger in"], f"{key}worst": change(c["largest loss %"]) + "\\%", f"{key}best": change(c["largest gain %"]) + "\\%", f"{key}least": change(c["largest loss %"]) + "\\%", f"{key}p": small(c["Wilcoxon p"]),
                  f"{key}ci": interval(c), f"{key}totalplain": f"{abs(c['total %']):.1f}\\%", f"{key}worstplain": f"{abs(c['largest loss %']):.1f}\\%", f"{key}n": c["tables"], f"{key}new": num(c["bytes"][0]), f"{key}old": num(c["bytes"][1])})
    # post hoc: without one family of five tables (software metrics of NASA projects), and the best of CM3 against the best of paq8px
    family = [t for t in size if t.split("-")[0] in ("pc1", "pc3", "pc4", "kc1", "jm1")]
    rest = {t: v for t, v in size.items() if t not in family}
    c, d = SN.compare(rest, "paq8px + numbers", "paq8px"), SN.compare(size, "numbers + formulas", "paq8px + numbers")
    number(familyn=len(family), resttotal=change(c["total %"]) + "\\%", restn=c["tables"], restwins=c["smaller in"], bestown=num(d["bytes"][0]), bestownwins=d["smaller in"],
           bestpaqwins=d["larger in"])
    chosen = json.loads((A.ROOT / "experiments/openml.json").read_text())
    number(openml=len(size), openmlmb=f"{sum({r['table']: r['bytes'] for r in raw}.values()) / 1e6:.1f}", openmlerrors=len(errors))
    t = {a: sum(r.get("seconds", 0) for r in raw if r["arm"] == a) for a in ("paq8px", "paq8px + numbers", "cm3", "numbers")}
    number(paqslower=f"{100 * (t['paq8px + numbers'] / t['paq8px'] - 1):.0f}\\%", ownslower=f"{100 * (t['numbers'] / t['cm3'] - 1):.0f}\\%")

    # figure: one row per table, in two columns
    ok = [n for n in size if "paq8px" in size[n] and "paq8px + numbers" in size[n]]
    gain = sorted(((100 * (size[n]["paq8px + numbers"] / size[n]["paq8px"] - 1), n) for n in ok))
    half = (len(gain) + 1) // 2
    A.style()
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 0.125 * half + 0.7), gridspec_kw={"wspace": 0.95})
    low = min(g for g, _ in gain)
    for ax, part in zip(axes, (gain[:half], gain[half:])):
        for y, (g, n) in enumerate(part):
            ax.plot([0, g], [-y, -y], color=BLUE if g < 0 else ORANGE, lw=3.2, solid_capstyle="butt")
            ax.annotate(f"{g:+.1f}".replace("-", "\u2212"), (min(g, 0), -y), (-2, 0), textcoords="offset points", ha="right", va="center", fontsize=5.5, color=MUTED)
        ax.set_yticks([-y for y in range(len(part))], [clean(n) for _, n in part], fontsize=6)
        ax.set_ylim(-half + 0.3, 0.7)
        ax.set_xlim(low * 1.18, max(1.5, max(g for g, _ in gain) * 1.1))
        ax.axvline(0, color=MUTED, lw=0.7)
        ax.spines["left"].set_visible(False)
        ax.set_xlabel("change of the archive (%)", fontsize=7.5)
        ax.tick_params(axis="x", labelsize=7)
    A.save(fig, "line-openml")
    return chosen


def clean(name):
    return re.sub(r"-\d+$", "", name)[:24]                # without its number at OpenML


# ---------------------------------------------------------------- the tables that the design was made on

def development():
    r = rows("numbers/development.jsonl")
    size = {}
    for x in r:
        size.setdefault((x["cut"], x["level"]), {}).setdefault(x["table"], {})[x["arm"]] = x["size"]
    body = []
    for key, (cut, level), label in (("dev", (75000, "-6"), "75\\,kB, level 6"), ("long", (262144, "-6"), "256\\,KiB, level 6"), ("lstm", (75000, "-8L"), "75\\,kB, level 8 and LSTM")):
        c = SN.compare(size[cut, level], "paq8px + numbers", "paq8px")
        body.append(f"{label} & {c['tables']} & {num(c['bytes'][1])} & {num(c['bytes'][0])} & {change(c['total %'])} & {change(c['mean %'])} & {c['smaller in']}/{c['tables']}")
        number(**{f"{key}total": change(c["total %"]) + "\\%", f"{key}mean": change(c["mean %"]) + "\\%", f"{key}wins": c["smaller in"], f"{key}n": c["tables"]})
    same = size[75000, "-6"]
    both = [t for t in size[75000, "-8L"]]
    number(lstmalone=change(100 * (sum(size[75000, "-8L"][t]["paq8px"] for t in both) / sum(same[t]["paq8px"] for t in both) - 1)) + "\\%",
           sixsame=change(100 * (sum(same[t]["paq8px + numbers"] for t in both) / sum(same[t]["paq8px"] for t in both) - 1)) + "\\%")
    table("line-development", "lrrrrrr", "Tables cut at & $n$ & paq8px & + numbers & Total & Mean & Smaller", body)


def plain_text():
    r = rows("numbers/plain-text.jsonl")
    a, b = ({x["file"]: x["size"] for x in r if x["arm"] == arm} for arm in ("paq8px", "paq8px + numbers"))
    number(plainn=len(a), plainold=num(sum(a.values())), plainnew=num(sum(b.values())), plainlarger=sum(b[f] > a[f] for f in a) or "none", plaindecoded=sum(x["decoded"] for x in r))


def long_table():
    """One table at 24 MiB; the arms without the number model are the records of the first paper."""
    old = {r["arm"]: r for r in rows("hints/power-24mib.jsonl")}
    new = {r["arm"]: r for r in rows("numbers/long.jsonl")}
    assert new["numbers"]["sha256"] == old["as it is"]["sha256"] and new["numbers"]["decoded"]
    number(powerplain=num(old["as it is"]["archive"]), powernumbers=num(new["numbers"]["archive"]), powergain=change(100 * (new["numbers"]["archive"] / old["as it is"]["archive"] - 1)) + "\\%",
           powerhinted=num(old["two hints"]["archive"]))


# ---------------------------------------------------------------- columns whose entropy is known

LABEL = {"uniform, six digits": "uniform on $[0,1)$, six digits", "normal, two decimals": "normal, two decimals", "random walk, two decimals": "random walk, two decimals",
         "y = 0.73 x + noise": "$x$ and $0.73\\,x$ + normal noise", "32-bit float": "uniform 32-bit float", "logarithm of a price": "$\\ln$ of a price in cents",
         "the same as a 32-bit float": "\\quad the same as a 32-bit float", "square root": "$\\sqrt n$, $n<5000$", "count / 365": "$k/365$, $k<3650$", "n, count / n": "$n$ and $k/n$, $n<1000$"}


def known():
    r = rows("numbers/columns.jsonl")
    got, need = {}, {}
    for x in r:
        name, bits = re.fullmatch(r"(.*) \[([\d.]+)\]", x["table"]).groups()
        got.setdefault(name, {})[x["arm"]] = 8 * x["size"] / 8000
        need[name] = float(bits)
    arms = ["xz -9e", "paq8px", "cm3", "paq8px + numbers", "numbers"]
    body = []
    for i, name in enumerate(LABEL):
        if i == 4:
            body.append("\\midrule")
        body.append(f"{LABEL[name]} & {need[name]:.2f} & " + " & ".join(f"{got[name][a]:.2f}" for a in arms))
    table("line-known", "lrrrrrr", "& & & & & \\multicolumn{2}{c}{with numbers} \\\\\n\\cmidrule(l){6-7}\nColumn & Entropy & xz & paq8px & CM3 & paq8px & CM3", body)
    over = lambda a, names: [100 * (got[n][a] / need[n] - 1) for n in names]  # noqa: E731
    long = list(LABEL)[4:]
    number(knownworst=f"{max(over('numbers', LABEL)):.1f}\\%", knownmean=f"{np.mean(over('numbers', LABEL)):.1f}\\%", knownpaqworst=f"{max(over('paq8px + numbers', LABEL)):.1f}\\%",
           knownpaqmean=f"{np.mean(over('paq8px + numbers', LABEL)):.1f}\\%", longbefore=f"{np.mean([got[n]['paq8px'] / need[n] for n in long]):.1f}",
           floatbefore=f"{got['32-bit float']['paq8px']:.1f}", floatafter=f"{got['32-bit float']['paq8px + numbers']:.1f}")


# ---------------------------------------------------------------- figure: what every digit costs

def digits():
    d = json.loads((A.RES / "numbers/digits.json").read_text())
    names = {"32-bit float": "32-bit float", "count / 365": "count / 365", "logarithm of a price": "logarithm of a price"}
    A.style()
    fig, axes = plt.subplots(len(names), 1, figsize=(5.6, 4.5), gridspec_kw={"hspace": 0.95})
    for ax, (name, label) in zip(axes, names.items()):
        x = d[name]
        n = len(x["example"])
        for arm, color, w in (("cm3", GREY, 0.8), ("numbers", BLUE, 0.44)):
            v = x[arm][:n + 1]
            ax.bar(range(len(v)), v, width=w, color=color, label={"cm3": "CM3, {:.1f} bits", "numbers": "with the number model, {:.1f} bits"}[arm].format(sum(x[arm])))
        ax.set_xticks(range(n + 1), list(x["example"]) + ["\u21b5"], fontsize=8.5)
        ax.set_xlim(-0.7, 19.5)
        ax.set_ylim(0, 3.9)
        ax.set_yticks([0, 1, 2, 3])
        ax.tick_params(axis="x", length=0, colors=INK)
        ax.tick_params(axis="y", labelsize=7, colors=MUTED)
        ax.set_title(f"{label}: entropy {x['needed']:.1f} bits", loc="left", fontsize=8.5, color=INK, pad=11)
        ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 0.93), ncol=2, frameon=False, fontsize=7, handlelength=1, columnspacing=1.2, borderpad=0.1)
    axes[1].set_ylabel("bits per character")
    A.save(fig, "line-digits")
    x = d["32-bit float"]
    number(digitfloatbefore=f"{sum(x['cm3']):.1f}", digitfloatafter=f"{sum(x['numbers']):.1f}", digitfloatvalues=f"{sum(x['values']):.1f}")


# ---------------------------------------------------------------- figure: from a density to the next character

def principle():
    r"""A drawing, not a measurement: a density made of two guesses, 19 and 23.4, and the characters it implies after "2" and after "2" "3"."""
    def density(v):
        return 0.55 * np.exp(-np.abs(v - 19) / 0.9) / 1.8 + 0.45 * np.exp(-np.abs(v - 23.4) / 0.6) / 1.2
    A.style()
    fig, axes = plt.subplots(2, 1, figsize=(5.8, 3.5), gridspec_kw={"hspace": 0.75})
    for ax, (lo, step, prefix) in zip(axes, ((10, 1, "1 or 2"), (23, 0.1, "23."))):
        cells = [lo + i * step for i in range(20 if step == 1 else 10)]
        v = np.linspace(cells[0], cells[-1] + step, 2001)
        ax.plot(v, density(v), color=INK, lw=0.9)
        for i, a in enumerate(cells):
            u = v[(v >= a - 1e-9) & (v <= a + step + 1e-9)]
            ax.fill_between(u, density(u), color=(BLUE if a >= 20 or step < 1 else ORANGE), alpha=0.55 if i % 2 else 0.3, lw=0)
        top = density(v).max()
        ax.set_ylim(0, top * 1.45)
        ax.set_xlim(v[0], v[-1])
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        mass = np.array([np.trapezoid(density(np.linspace(a, a + step, 200)), np.linspace(a, a + step, 200)) for a in cells])
        if step == 1:
            for g, x0, c in ((mass[:10], 15, ORANGE), (mass[10:], 25, BLUE)):
                ax.annotate(f'"{1 if x0 == 15 else 2}": {100 * g.sum() / mass.sum():.0f}%', (x0, top * 1.2), ha="center", color=c, fontsize=8.5)
            ax.set_xticks(range(10, 31, 2))
            ax.set_title("nothing read yet: the first character", loc="left", fontsize=8.5, pad=4)
        else:
            for a, m in zip(cells, mass):
                ax.annotate(f'"{round((a - 23) * 10)}"\n{100 * m / mass.sum():.0f}%', (a + step / 2, top * 1.1), ha="center", color=BLUE, fontsize=7.5)
            ax.set_xticks([23 + i / 10 for i in range(11)])
            ax.set_title('"23." has been read: the first decimal', loc="left", fontsize=8.5, pad=4)
    axes[1].set_xlabel("value of the cell")
    A.save(fig, "line-principle")


if __name__ == "__main__":
    for part in (principle, digits, known, development, plain_text, long_table, population):
        part()
    A.finish("line-numbers")
