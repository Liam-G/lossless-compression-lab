"""Every number, table and figure of the second paper (numbers.tex), from the records in ../results/numbers.

    python3 paper/analysis_numbers.py            writes paper/generated/line-*
    python3 paper/analysis_numbers.py --check    fails if the tables and numbers there differ from what the records give
"""
import json
import math
import re

import numpy as np

from scipy.stats import wilcoxon

import analysis as A                       # the helpers of the first paper
from analysis import BLUE, INK, MUTED, ORANGE, num, number, plt, rows, table
from experiments import numbers as N
from experiments.frozen import summary_numbers as SN

GREY = "#c8c8c8"


def change(v, digits=1):
    return f"${round(v, digits) + 0.0:+.{digits}f}$"


def small_p(p):
    if p >= 0.001:
        return f"{p:.2f}" if p >= 0.01 else f"{p:.3f}"
    e = math.floor(math.log10(p))
    m = round(p / 10 ** e)
    if m == 10:                                           # 9.6e-10 is 1e-9, not 10e-10
        m, e = 1, e + 1
    return f"{m}\\times10^{{{e}}}"


# ---------------------------------------------------------------- the second population

def population():
    raw = rows("numbers/openml.jsonl")
    size = {}
    for r in raw:
        size.setdefault(r["table"], {}).update({r["arm"]: r["size"]} if "size" in r else {})
    errors = [r for r in raw if "error" in r]
    # use 7 of the protocol: the primary arm made again with the published code, and the same patch without the origins
    later = {}
    for r in rows("numbers/openml-after.jsonl"):
        later.setdefault(r["table"], {})[r["arm"]] = r["size"]
    again = {t: v["paq8px + numbers"] for t, v in later.items() if "paq8px + numbers" in v}
    number(remaden=len(again), remadesame=sum(again[t] == size[t]["paq8px + numbers"] for t in again))
    for t, v in later.items():
        if len(v) == 2:
            size[t].update({"paq8px + values": v["paq8px + values"], "paq8px + numbers, again": v["paq8px + numbers"]})
    of = lambda a, b: SN.compare(size, a, b)  # noqa: E731
    interval = lambda c: "$[{:+.1f}, {:+.1f}]$".format(*c["95% interval of the mean"])  # noqa: E731
    line = lambda label, c: c and (f"{label} & {change(c['total %'])} & {change(c['mean %'])} & {interval(c)} & {c['smaller in']}/{c['tables']} & {change(c['largest loss %'])} & "  # noqa: E731
                             f"${small_p(c['Wilcoxon p'])}$")
    table("line-openml", "lrrrrrr", "New program against old & Total & Mean & 95\\% CI & Smaller & Worst & $p$", [x for x in [
        line("\\textbf{paq8px + numbers / paq8px}", of("paq8px + numbers", "paq8px")),
        line("\\quad values$^\\ddagger$", of("paq8px + values", "paq8px")),
        line("\\quad origins$^\\ddagger$", of("paq8px + numbers, again", "paq8px + values")), "\\midrule",
        line("CM3 + numbers / CM3", of("numbers", "cm3")),
        line("\\quad cells in quotes", of("cells", "cm3")),
        line("\\quad values", of("values", "cells")),
        line("\\quad origins", of("numbers", "values")), "\\midrule",
        line("CM3 / paq8px", of("cm3", "paq8px")),
        line("CM3 + numbers / paq8px", of("numbers", "paq8px")), "\\midrule",
        line("formulas / CM3", of("formulas", "cm3")),
        line("formulas, on top of numbers", of("numbers + formulas", "numbers"))] if x])
    for key, a, b in (("main", "paq8px + numbers", "paq8px"), ("own", "numbers", "cm3"), ("cells", "cells", "cm3"), ("values", "values", "cells"), ("origins", "numbers", "values"),
                      ("base", "cm3", "paq8px"), ("cross", "numbers", "paq8px"), ("formulas", "formulas", "cm3"), ("both", "numbers + formulas", "numbers"),
                      ("against", "numbers", "formulas"), ("xz", "paq8px + numbers", "xz -9e"), ("paqvalues", "paq8px + values", "paq8px"),
                      ("paqorigins", "paq8px + numbers, again", "paq8px + values")):
        c = of(a, b)
        if c is None:                                     # an arm of the later run that is not there yet
            continue
        number(**{f"{key}total": change(c["total %"]) + "\\%", f"{key}mean": change(c["mean %"]) + "\\%", f"{key}median": change(c["median %"]) + "\\%", f"{key}wins": c["smaller in"],
                  f"{key}losses": c["larger in"], f"{key}worst": change(c["largest loss %"]) + "\\%", f"{key}best": change(c["largest gain %"]) + "\\%", f"{key}least": change(c["largest loss %"]) + "\\%", f"{key}p": small_p(c["Wilcoxon p"]),
                  f"{key}ci": interval(c), f"{key}totalplain": f"{abs(c['total %']):.1f}\\%", f"{key}worstplain": f"{abs(c['largest loss %']):.1f}\\%", f"{key}n": c["tables"], f"{key}new": num(c["bytes"][0]), f"{key}old": num(c["bytes"][1])})
    # post hoc: without one family of five tables (software metrics of NASA projects), and the best of CM3 against the best of paq8px
    family = [t for t in size if t.split("-")[0] in ("pc1", "pc3", "pc4", "kc1", "jm1")]
    rest = {t: v for t, v in size.items() if t not in family}
    c, d = SN.compare(rest, "paq8px + numbers", "paq8px"), SN.compare(size, "numbers + formulas", "paq8px + numbers")
    number(familyn=len(family), resttotal=change(c["total %"]) + "\\%", restn=c["tables"], restwins=c["smaller in"], bestown=num(d["bytes"][0]), bestownwins=d["smaller in"],
           bestpaqwins=d["larger in"])
    number(openml=len(size), openmlmb=f"{sum({r['table']: r['bytes'] for r in raw}.values()) / 1e6:.1f}", openmlerrors=len(errors))
    t = {a: sum(r.get("seconds", 0) for r in raw if r["arm"] == a) for a in ("paq8px", "paq8px + numbers", "cm3", "numbers")}
    number(paqslower=f"{100 * (t['paq8px + numbers'] / t['paq8px'] - 1):.0f}\\%", ownslower=f"{100 * (t['numbers'] / t['cm3'] - 1):.0f}\\%",
           paqseconds=f"{t['paq8px'] / len(size):.0f}", ownseconds=f"{t['cm3'] / len(size):.0f}")
    mb = sum({r["table"]: r["bytes"] for r in raw}.values()) / 1e6
    # seconds per megabyte of table, coding and decoding together: the mixer alone, and what the model adds to it
    number(paqpermb=f"{t['paq8px'] / mb:.0f}", modelpaq=f"{(t['paq8px + numbers'] - t['paq8px']) / mb:.0f}", modelown=f"{(t['numbers'] - t['cm3']) / mb:.0f}",
           ownpermb=f"{t['cm3'] / mb:.0f}")
    # how strong the starting point is, and where the gain of the origins comes from
    c = of("paq8px", "xz -9e")
    saved = sorted(((v["values"] - v["numbers"], n) for n, v in size.items()), reverse=True)
    number(xzbytes=num(c["bytes"][1]), paqxz=change(c["total %"]) + "\\%", originstopshare=f"{100 * saved[0][0] / sum(x for x, _ in saved):.0f}\\%",
           originstop=clean(saved[0][1]).replace("_", "\\_"))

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
    return size


# ---------------------------------------------------------------- the tables that are longer than 2 MiB, cut there

def two_mib(short):
    """Use 7, part C. `short` holds the sizes of the same tables at 256 KiB."""
    raw = rows("numbers/openml-2mib.jsonl")
    size = {}
    for r in raw:
        size.setdefault(r["table"], {}).update({r["arm"]: r["size"]} if "size" in r else {})
    pairs = (("paq", "paq8px + numbers", "paq8px", "paq8px + numbers / paq8px"), ("own", "numbers", "cm3", "CM3 + numbers / CM3"),
             ("col", "paq8px + numbers", "columnar", "paq8px + numbers / columnar"), ("colxz", "columnar", "xz -9e", "columnar / xz"))
    size = {t: v for t, v in size.items() if all(a in v for _, a, b, _ in pairs[:2] for a in (a, b))}
    small = {t: short[t] for t in size}
    if not size:
        return
    if (A.RES / "numbers/openml-columnar-2mib.jsonl").exists():      # use 8, second part: the columnar file on the same bytes
        later = rows("numbers/openml-columnar-2mib.jsonl")
        assert not any("error" in r for r in later), "a table did not come back"
        for r in later:
            if r["table"] in size:
                assert r["bytes"] == {x["table"]: x["bytes"] for x in raw}[r["table"]], "not the same bytes"
                size[r["table"]]["columnar"] = r["size"]
    interval = lambda c: "$[{:+.1f}, {:+.1f}]$".format(*c["95% interval of the mean"])  # noqa: E731
    body = []
    for key, a, b, label in pairs:
        if SN.compare(size, a, b) is None:                # the columnar file at 2 MiB is not there yet
            continue
        body += ["\\midrule", f"\\multicolumn{{8}}{{@{{}}l}}{{\\emph{{{label}}}}}"]
        for where, cut, s in (("small", "256\\,KiB", small), ("big", "2\\,MiB", size)):
            c = SN.compare(s, a, b)
            body.append(f"\\quad {cut} & {num(c['bytes'][1])} & {num(c['bytes'][0])} & {change(c['total %'])} & {change(c['mean %'])} & {interval(c)} & "
                        f"{c['smaller in']}/{c['tables']} & ${small_p(c['Wilcoxon p'])}$")
            number(**{f"{where}{key}total": change(c["total %"]) + "\\%", f"{where}{key}mean": change(c["mean %"]) + "\\%", f"{where}{key}wins": c["smaller in"], f"{where}{key}p": small_p(c["Wilcoxon p"]),
                      f"{where}{key}ci": interval(c), f"{where}{key}worst": change(c["largest loss %"]) + "\\%", f"{where}{key}best": change(c["largest gain %"]) + "\\%",
                      f"{where}{key}old": num(c["bytes"][1]), f"{where}{key}new": num(c["bytes"][0])})
        # does the gain of a table change with its length?  log ratio at 2 MiB minus log ratio at 256 KiB
        d = [math.log(size[t][a] / size[t][b]) - math.log(small[t][a] / small[t][b]) for t in size]
        number(**{f"{key}more": sum(x < 0 for x in d), f"{key}less": sum(x > 0 for x in d), f"{key}lengthp": small_p(float(wilcoxon(d).pvalue))})
    table("line-long", "@{}lrrrrrrr@{}", "Cut & Old bytes & New bytes & Total & Mean & 95\\% CI & Smaller & $p$", body[1:])
    sec = {a: sum(r.get("seconds", 0) for r in raw if r["arm"] == a and r["table"] in size) for a in ("paq8px", "paq8px + numbers", "cm3", "numbers")}
    number(bign=len(size), bigmb=f"{sum({r['table']: r['bytes'] for r in raw if r['table'] in size}.values()) / 1e6:.1f}", bigerrors=sum("error" in r for r in raw),
           bigpaqslower=f"{100 * (sec['paq8px + numbers'] / sec['paq8px'] - 1):.0f}\\%", bigownslower=f"{sec['numbers'] / sec['cm3']:.1f}")

    # figure: every table at both lengths
    A.style()
    fig, ax = plt.subplots(figsize=(3.3, 3.1))
    x = [100 * (small[t]["paq8px + numbers"] / small[t]["paq8px"] - 1) for t in size]
    y = [100 * (size[t]["paq8px + numbers"] / size[t]["paq8px"] - 1) for t in size]
    low = min(x + y) * 1.12
    ax.plot([low, 0], [low, 0], color=MUTED, lw=0.7, ls=(0, (4, 3)))
    ax.scatter(x, y, s=16, color=BLUE, zorder=3, lw=0)
    ax.set_xlim(low, 0.8)
    ax.set_ylim(low, 0.8)
    ax.set_aspect("equal")
    ax.set_xlabel("change at 256 KiB (%)")
    ax.set_ylabel("change at 2 MiB (%)")
    ax.annotate("larger gain\nat 2 MiB", (low * 0.28, low * 0.86), fontsize=7, color=MUTED, ha="center")
    ax.annotate("smaller gain\nat 2 MiB", (low * 0.72, low * 0.2), fontsize=7, color=MUTED, ha="center")
    A.save(fig, "line-long")


# ---------------------------------------------------------------- the same tables as a columnar file with a codec for numbers

def columnar(size):
    """Use 8. `size` holds the sizes of the other arms for the same bytes."""
    if not (A.RES / "numbers/openml-columnar.jsonl").exists():
        return
    raw = rows("numbers/openml-columnar.jsonl")
    for r in raw:
        if "size" in r:
            size[r["table"]]["columnar"] = r["size"]
    interval = lambda c: "$[{:+.1f}, {:+.1f}]$".format(*c["95% interval of the mean"])  # noqa: E731
    body = []
    for key, a, b, label in (("colxz", "columnar", "xz -9e", "columnar / xz"), ("colpaq", "paq8px", "columnar", "paq8px / columnar"),
                             ("colmain", "paq8px + numbers", "columnar", "\\textbf{paq8px + numbers / columnar}"),
                             ("colown", "numbers", "columnar", "CM3 + numbers / columnar")):
        c = SN.compare(size, a, b)
        body.append(f"{label} & {change(c['total %'])} & {change(c['mean %'])} & {interval(c)} & {c['smaller in']}/{c['tables']} & "
                    f"{change(c['largest loss %'])} & ${small_p(c['Wilcoxon p'])}$")
        number(**{f"{key}total": change(c["total %"]) + "\\%", f"{key}mean": change(c["mean %"]) + "\\%", f"{key}wins": c["smaller in"], f"{key}losses": c["larger in"],
                  f"{key}p": small_p(c["Wilcoxon p"]), f"{key}ci": interval(c), f"{key}worst": change(c["largest loss %"]) + "\\%", f"{key}best": change(c["largest gain %"]) + "\\%",
                  f"{key}totalplain": f"{abs(c['total %']):.1f}\\%", f"{key}worstplain": f"{abs(c['largest loss %']):.1f}\\%"})
    table("line-columnar", "@{}lrrrrrr@{}", "New against old & Total & Mean & 95\\% CI & Smaller & Worst & $p$", body)
    c = SN.compare(size, "columnar", "paq8px + numbers")   # the same comparison seen from the other side
    number(colmaingrowth=f"{c['total %']:.0f}\\%")
    done = [r for r in raw if "size" in r]
    # post hoc: the numbers alone, as pcodec codes them, against the whole archive of paq8px with the model, text included
    codec = sum(r.get("bytes of pcodec", 0) for r in done)
    assert codec > sum(size[r["table"]]["paq8px + numbers"] for r in done)
    number(colcodecbytes=num(codec), colcodecmore=sum(r.get("bytes of pcodec", 0) > size[r["table"]]["paq8px + numbers"] for r in done))
    # a sentence of the limitations: the table with the most columns is where the columnar file does worst against xz
    assert max(done, key=lambda r: r.get("columns", 0))["table"] == max(done, key=lambda r: r["size"] / size[r["table"]]["xz -9e"])["table"]
    fields = sum(r.get("columns", 0) for r in done)
    number(coln=len(done), colerrors=len(raw) - len(done), colbytes=num(sum(r["size"] for r in done)), colfields=num(fields),
           colnumeric=f"{100 * sum(r.get('whole', 0) + r.get('floating', 0) for r in done) / fields:.0f}\\%",
           colwhole=num(sum(r.get("whole", 0) for r in done)), colfloating=num(sum(r.get("floating", 0) for r in done)),
           colcodec=f"{100 * sum(r.get('bytes of pcodec', 0) for r in done) / sum(r['size'] for r in done):.0f}\\%")


def clean(name):
    return re.sub(r"-\d+$", "", name)[:24]                # without its number at OpenML


# ---------------------------------------------------------------- the tables that the design was made on

def development():
    r = rows("numbers/development.jsonl")
    size = {}
    for x in r:
        size.setdefault((x["cut"], x["level"]), {}).setdefault(x["table"], {})[x["arm"]] = x["size"]
    body = []
    same = size[75000, "-6"]
    gain = lambda v: v["paq8px + numbers"] / v["paq8px"]  # noqa: E731
    # the first line is all tables; each pair below it is one set of eight tables, so that its two lines can be compared
    for key, (cut, level), label, only in (("dev", (75000, "-6"), "75\\,kB, level 6", None),
                                           ("longshort", (75000, "-6"), "75\\,kB, level 6", (262144, "-6")), ("long", (262144, "-6"), "256\\,KiB, level 6", None),
                                           ("lstmsix", (75000, "-6"), "75\\,kB, level 6", (75000, "-8L")), ("lstm", (75000, "-8L"), "75\\,kB, level 8 and LSTM", None)):
        c = SN.compare({t: v for t, v in size[cut, level].items() if only is None or t in size[only]}, "paq8px + numbers", "paq8px")
        if only:
            body.append("\\midrule")
        body.append(f"{label} & {c['tables']} & {num(c['bytes'][1])} & {num(c['bytes'][0])} & {change(c['total %'])} & {change(c['mean %'])} & {c['smaller in']}/{c['tables']}")
        number(**{f"{key}total": change(c["total %"]) + "\\%", f"{key}mean": change(c["mean %"]) + "\\%", f"{key}wins": c["smaller in"], f"{key}n": c["tables"]})
    long = size[262144, "-6"]
    number(longmore=sum(gain(long[t]) < gain(same[t]) for t in long), longless=sum(gain(long[t]) > gain(same[t]) for t in long))
    both = [t for t in size[75000, "-8L"]]
    number(lstmalone=change(100 * (sum(size[75000, "-8L"][t]["paq8px"] for t in both) / sum(same[t]["paq8px"] for t in both) - 1)) + "\\%",
           sixsame=change(100 * (sum(same[t]["paq8px + numbers"] for t in both) / sum(same[t]["paq8px"] for t in both) - 1)) + "\\%")
    table("line-development", "lrrrrrr", "Tables cut at & $n$ & paq8px & + numbers & Total & Mean & Smaller", body)


def plain_text():
    r = rows("numbers/plain-text.jsonl")
    a, b = ({x["file"]: x["size"] for x in r if x["arm"] == arm} for arm in ("paq8px", "paq8px + numbers"))
    number(plainn=len(a), plainold=num(sum(a.values())), plainnew=num(sum(b.values())), plainlarger=sum(b[f] > a[f] for f in a) or "none", plaindecoded=sum(x["decoded"] for x in r))


def long_table():
    """Two tables at 24 MiB (use 9); the arms of CM3 without the number model are the records of the first paper."""
    new, body, lines = {}, [], []
    for r in rows("numbers/long.jsonl"):
        assert r["decoded"] and (r["table"], r["arm"]) not in new, "an archive that was not decoded, or made twice"
        new[r["table"], r["arm"]] = r
    for key, name, label, record in (("power", "household_power_consumption.txt", "Household electricity", "hints/power-24mib.jsonl"),
                                     ("forest", "covertype-prefix", "Forest cover", "hints/covertype-24mib.jsonl")):
        old = {r["arm"]: r for r in rows(record)}
        got = {arm: r for (t, arm), r in new.items() if t == name}
        assert all(r["sha256"] == old["as it is"]["sha256"] for r in got.values()), "not the same bytes"
        size = {"plain": old["as it is"]["archive"], "hinted": old["two hints"]["archive"], **{k: got[arm]["archive"] for k, arm in (
            ("numbers", "numbers"), ("both", "numbers, two hints"), ("paq", "paq8px"), ("paqnumbers", "paq8px + numbers")) if arm in got}}
        against = {"hinted": "plain", "numbers": "plain", "both": "plain", "paqnumbers": "paq"}
        gain = {k: change(100 * (size[k] / size[b] - 1)) + "\\%" for k, b in against.items() if k in size and b in size}
        lines.append((label, size, gain))
        number(**{f"{key}{k}": num(v) for k, v in size.items()}, **{f"{key}{k}gain": v for k, v in gain.items()}, **{f"{key}bytes": num(old["as it is"]["bytes"])})
        if "both" in size:                                # how much of each saving is left on top of the other
            number(**{f"{key}bothbest": change(100 * (size["both"] / min(size["hinted"], size["numbers"]) - 1)) + "\\%"})
    head = {"plain": "CM3", "hinted": "two hints", "numbers": "numbers", "both": "both", "paq": "paq8px", "paqnumbers": "+ numbers"}
    order = [k for k in head if all(k in size for _, size, _ in lines)]         # the arm with hints and numbers together, once both tables have it
    for label, size, gain in lines:
        body += [f"{label} & " + " & ".join(num(size[k]) for k in order), " & " + " & ".join(gain.get(k, "") for k in order)]
    table("line-24mib", "@{}l" + "r" * len(order) + "@{}", "Table & " + " & ".join(head[k] for k in order), body)
    old, got = {r["arm"]: r for r in rows("hints/power-24mib.jsonl")}, new["household_power_consumption.txt", "numbers"]
    number(powermodel=f"{(sum(got['seconds']) - sum(old['as it is']['seconds'])) / (got['bytes'] / 1e6):.0f}",
           powerpermb=f"{sum(old['as it is']['seconds']) / (got['bytes'] / 1e6):.0f}")
    # after use 9: the first 2 MiB of forest cover in CM3 with predictors left out, to see where its large gain comes from
    cut = {r["arm"]: r["size"] for r in rows("numbers/forest-ablation.jsonl")}
    assert len(cut) == 16 and not any("error" in r for r in rows("numbers/forest-ablation.jsonl"))
    saving = cut["no number model"] - cut["all predictors"]
    grow = lambda arm: f"{100 * (cut[arm] / cut['all predictors'] - 1):.1f}\\%"  # noqa: E731
    number(forestcutgain=change(100 * (cut["all predictors"] / cut["no number model"] - 1)) + "\\%", forestcutkept=f"{100 * (cut['no number model'] - cut['only the cell above']) / saving:.0f}\\%",
           forestcutnearest=grow("without the nearest row"), forestcutrelations=grow("without regressions and nearest row"), forestcutregressions=grow("without both regressions"))
    if ("covertype-prefix", "paq8px") in new:
        sec = lambda t, a: sum(new[t, a]["seconds"])      # noqa: E731
        pairs = [(t, sec(t, "paq8px"), sec(t, "paq8px + numbers")) for t in ("household_power_consumption.txt", "covertype-prefix")]
        number(longpaqhours=f"{sum(x for _, x, _ in pairs) / 2 / 3600:.0f}")       # the runs overlapped with many others: a cost, not a speed


# ---------------------------------------------------------------- a third set of tables: the held-out tables of the first paper (use 12)

def third():
    size, length = {}, {}
    for r in rows("formulas/paq8px-held-out.jsonl"):
        assert "error" not in r and length.setdefault(r["table"], r["bytes"]) == r["bytes"]
        size.setdefault(r["table"], {})[r["arm"]] = r["size"]
    assert all(len(v) == 6 for v in size.values())
    interval = lambda c: "$[{:+.1f}, {:+.1f}]$".format(*c["95% interval of the mean"])  # noqa: E731
    for key, a, b in (("third", "paq8px + numbers", "paq8px"), ("thirdranks", "paq8px + numbers, formulas", "paq8px + numbers"), ("thirdover", "paq8px + numbers", "paq8px, formulas")):
        c = SN.compare(size, a, b)
        number(**{f"{key}total": change(c["total %"]) + "\\%", f"{key}mean": change(c["mean %"]) + "\\%", f"{key}wins": c["smaller in"], f"{key}losses": c["larger in"], f"{key}ci": interval(c),
                  f"{key}p": small_p(c["Wilcoxon p"]), f"{key}least": change(c["largest loss %"]) + "\\%", f"{key}old": num(c["bytes"][1]), f"{key}new": num(c["bytes"][0])})
    number(thirdn=len(size), thirdmib=f"{sum(length.values()) / 2 ** 20:.1f}")


# ---------------------------------------------------------------- every program on the second population, for scale (uses 6, 8 and 13)

def landscape(size):
    tools = {}
    for r in rows("numbers/openml-tools.jsonl"):
        assert "error" not in r, "a failed archive"
        tools.setdefault(r["arm"], {})[r["table"]] = r["size"]
    tools["columnar"] = {r["table"]: r["size"] for r in rows("numbers/openml-columnar.jsonl")}
    for arm in ("xz -9e", "cm3", "numbers", "paq8px", "paq8px + numbers"):
        tools[arm] = {t: v[arm] for t, v in size.items()}
    length = {r["table"]: r["bytes"] for r in rows("numbers/openml.jsonl")}
    slow = rows("numbers/openml-cmix-256k.jsonl")                                      # use 14, second part
    assert all("error" not in r and r["bytes"] == length[r["table"]] for r in slow), "a failed archive of cmix, or other bytes"
    tools["cmix"] = {r["table"]: r["size"] for r in slow}
    inside = rows("numbers/openml-cmix-numbers-256k.jsonl")                            # use 15
    assert all("error" not in r and r["bytes"] == length[r["table"]] for r in inside), "a failed archive of cmix with the model, or other bytes"
    tools["cmix + numbers"] = {r["table"]: r["size"] for r in inside}
    assert all(set(v) == set(size) for v in tools.values()), "not every table"
    names = (("zstd -19 --long=27", "zstd", "zstd, level 19, long window"), ("xz -9e", "xz", "xz, level 9 extreme"), ("brotli -q 11", "brotli", "brotli, quality 11"),
             ("bzip2 -9", "bzip", "bzip2, level 9"), ("PPMd (7z, order 16)", "ppmd", "PPMd, order 16 (7-Zip)"), ("columnar", "columnar", "columnar file with pcodec (\\cref{tab:columnar})"), None,
             ("cm3", "cm", "CM3, told the columns"), ("numbers", "cmnumbers", "CM3 with the number model"), None,
             ("cmix", "mix", "cmix 21"), ("cmix + numbers", "mixnumbers", "cmix 21 with the number model"), None,
             ("paq8px", "paq", "paq8px, level 6"), ("paq8px + numbers", "paqnumbers", "\\textbf{paq8px with the number model}"))
    total = {a: sum(v.values()) for a, v in tools.items()}
    raw = sum({r["table"]: r["bytes"] for r in rows("numbers/openml.jsonl")}.values())
    body = []
    for x in names:
        if x is None:
            body.append("\\midrule")
            continue
        arm, key, label = x
        best = sum(tools[arm][t] == min(v[t] for v in tools.values()) for t in size)
        body.append(f"{label} & {num(total[arm])} & {8 * total[arm] / raw:.3f} & {change(100 * (total[arm] / total['xz -9e'] - 1)) if arm != 'xz -9e' else ''} & {best or ''}")
        number(**{f"scale{key}": num(total[arm]), f"scale{key}bits": f"{8 * total[arm] / raw:.3f}"})
    table("line-scale", "@{}lrrrr@{}", "Program & Bytes & Bits per byte & Against xz (\\%) & Smallest in", body)
    general = [a for a, k, _ in filter(None, names[:5])]
    assert all(total[a] > total["paq8px"] for a in general) and min(general, key=total.get) == "PPMd (7z, order 16)"      # the expectations of use 13
    number(scaleraw=num(raw), scaleprograms=len(tools))
    both = {t: {a: tools[a][t] for a in ("cmix", "cmix + numbers", "paq8px", "paq8px + numbers")} for t in size}
    for key, a, b in (("bigmixmodel", "paq8px + numbers", "cmix"), ("bigmix", "cmix", "paq8px"), ("bigmixin", "cmix + numbers", "cmix"),
                      ("bigmixinpaq", "cmix + numbers", "paq8px + numbers")):
        c = SN.compare(both, a, b)
        number(**{f"{key}total": change(c["total %"]) + "\\%", f"{key}mean": change(c["mean %"]) + "\\%", f"{key}wins": c["smaller in"], f"{key}losses": c["larger in"],
                  f"{key}p": small_p(c["Wilcoxon p"]), f"{key}worst": change(c["largest loss %"]) + "\\%", f"{key}plain": f"{abs(c['total %']):.1f}\\%"})
    number(bigmixinless=sum(v["cmix + numbers"] / v["cmix"] > v["paq8px + numbers"] / v["paq8px"] for v in both.values()),
           bigmixinhours=f"{sum(r['seconds'] for r in inside) / 3600:.1f}")
    number(bigmixhours=f"{sum(r['seconds'] for r in slow) / 3600:.1f}", bigmixminutes=f"{sum(r['seconds'] for r in slow) / len(slow) / 60:.0f}")


# ---------------------------------------------------------------- predictors left out (use 10)

PARTS = (("no number model", "none", "No number model"), ("without the origins", "noorigins", "Without the origins"), ("all predictors", "all", "\\textbf{All predictors}"), None,
         ("without the cell above", "above", "Without the cell above"), ("without the trend", "trend", "Without the trend"), ("without the mean", "mean", "Without the mean"),
         ("without the slow regression", "slow", "Without the slow regression"), ("without the fast regression", "fast", "Without the fast regression"),
         ("without the nearest row", "nearest", "Without the nearest row"), ("without the last of the group", "last", "Without the last of the group"),
         ("without the mean of the group", "groupmean", "Without the mean of the group"), None,
         ("without both groups", "groups", "Without both groups"), ("without both regressions", "regressions", "Without both regressions"),
         ("without regressions and nearest row", "relations", "Without regressions and nearest row"), ("only the two regressions", "onlyfit", "Only the two regressions"),
         ("only the cell above", "onlyabove", "Only the cell above"))


def ablation(size):
    """CM3 on the 59 tables with parts of the number model left out; `size` holds the records of use 6 for the check."""
    raw = rows("numbers/openml-ablation.jsonl")
    got = {}
    for r in raw:
        assert "error" not in r and (r["table"], r["arm"]) not in got, "a failed or repeated archive"
        got[r["table"], r["arm"]] = r["size"]
    arms = [p[0] for p in PARTS if p]
    assert set(t for t, _ in got) == set(size) and len(got) == len(size) * len(arms), "not every table with every arm"
    s = {t: {a: got[t, a] for a in arms} for t in size}
    for a, b in (("no number model", "cm3"), ("without the origins", "values"), ("all predictors", "numbers")):   # the check that the protocol asks for
        assert all(s[t][a] == size[t][b] for t in s), f"{a}: not the sizes on record"
    body, total = [], {}
    for part in PARTS:
        if part is None:
            body.append("\\midrule")
            continue
        arm, key, label = part
        total[key] = sum(v[arm] for v in s.values())
        if arm == "all predictors":
            body.append(f"{label} & {num(total[key])} & & & & &")
            continue
        c = SN.compare(s, arm, "all predictors")
        body.append(f"{label} & {num(total[key])} & {change(c['total %'], 2)} & {change(c['mean %'], 2)} & $[{c['95% interval of the mean'][0]:+.2f}, {c['95% interval of the mean'][1]:+.2f}]$ & "
                    f"{c['larger in']}/{c['tables']} & ${small_p(c['Wilcoxon p'])}$")
        number(**{f"cut{key}total": change(c["total %"], 2) + "\\%", f"cut{key}mean": change(c["mean %"], 2) + "\\%", f"cut{key}larger": c["larger in"], f"cut{key}smaller": c["smaller in"],
                  f"cut{key}worst": change(c["largest loss %"]) + "\\%", f"cut{key}p": small_p(c["Wilcoxon p"]), f"cut{key}plain": f"{abs(c['total %']):.2f}\\%"})
    table("line-ablation", "@{}lrrrrrr@{}", "Number model & Bytes & Total & Mean & 95\\% CI & Larger & $p$", body)
    single = [key for arm, key, _ in filter(None, PARTS) if arm.startswith("without the ") and key != "noorigins"]
    most = max(single, key=lambda k: total[k])
    saving = total["none"] - total["all"]
    number(cutn=len(s), cutarms=len(arms), cutsingle=len(single), cutmost=dict((k, a) for a, k, _ in filter(None, PARTS))[most].replace("without ", ""),
           cutmosttotal=change(100 * (total[most] / total["all"] - 1), 2) + "\\%",
           cutkept=f"{100 * (total['none'] - total['onlyabove']) / saving:.0f}\\%", cutkeptfit=f"{100 * (total['none'] - total['onlyfit']) / saving:.0f}\\%",
           cutkeptorigins=f"{100 * (total['none'] - total['noorigins']) / saving:.0f}\\%")
    return total


# ---------------------------------------------------------------- the LSTM of paq8px on the second population (use 11)

def lstm():
    raw, s, length = rows("numbers/openml-lstm.jsonl"), {}, {}
    name = {("paq8px", "-6"): "paq8px", ("paq8px + numbers", "-6"): "paq8px + numbers", ("paq8px", "-8L"): "LSTM", ("paq8px + numbers", "-8L"): "LSTM + numbers"}
    for r in raw:
        arm = name[r["arm"], r["level"]]
        assert "error" not in r and arm not in s.setdefault(r["table"], {}) and length.setdefault(r["table"], r["bytes"]) == r["bytes"], "a failed or repeated archive"
        s[r["table"]][arm] = r["size"]
    assert all(len(v) == 4 for v in s.values()), "not every table with four archives"
    interval = lambda c: "$[{:+.1f}, {:+.1f}]$".format(*c["95% interval of the mean"])  # noqa: E731
    body = []
    for key, a, b, label in (("six", "paq8px + numbers", "paq8px", "Model at level 6"),
                             ("net", "LSTM + numbers", "LSTM", "\\textbf{Model with the LSTM}"),
                             ("netalone", "LSTM", "paq8px", "LSTM without the model"),
                             ("netontop", "LSTM + numbers", "paq8px + numbers", "LSTM with the model"),
                             ("modelnet", "paq8px + numbers", "LSTM", "Model / LSTM")):
        c = SN.compare(s, a, b)
        body.append(f"{label} & {num(c['bytes'][1])} & {num(c['bytes'][0])} & {change(c['total %'])} & {change(c['mean %'])} & {interval(c)} & {c['smaller in']}/{c['tables']} & ${small_p(c['Wilcoxon p'])}$")
        number(**{f"{key}total": change(c["total %"]) + "\\%", f"{key}mean": change(c["mean %"]) + "\\%", f"{key}wins": c["smaller in"], f"{key}losses": c["larger in"], f"{key}ci": interval(c),
                  f"{key}p": small_p(c["Wilcoxon p"]), f"{key}worst": change(c["largest loss %"]) + "\\%", f"{key}new": num(c["bytes"][0]), f"{key}old": num(c["bytes"][1])})
    body.insert(2, "\\midrule")
    table("line-lstm", "@{}lrrrrrrr@{}", "Effect of & Old bytes & New bytes & Total & Mean & 95\\% CI & Smaller & $p$", body)
    # does the model gain less in a table once the network is there?  log ratio with the LSTM minus log ratio at level 6
    d = [math.log(v["LSTM + numbers"] / v["LSTM"]) - math.log(v["paq8px + numbers"] / v["paq8px"]) for v in s.values()]
    mb = sum(length.values()) / 1e6
    sec = {a: sum(r["seconds"] for r in raw if r["arm"] == a and r["level"] == "-8L") for a in ("paq8px", "paq8px + numbers")}
    number(netn=len(s), netkb=f"{mb * 1000 / len(s):.0f}", netmore=sum(x < 0 for x in d), netless=sum(x > 0 for x in d), netshiftp=small_p(float(wilcoxon(d).pvalue)), netpermb=f"{round(sec['paq8px'] / mb, -2):.0f}")

    A.style()
    fig, ax = plt.subplots(figsize=(3.3, 3.1))
    x = [100 * (v["paq8px + numbers"] / v["paq8px"] - 1) for v in s.values()]
    y = [100 * (v["LSTM + numbers"] / v["LSTM"] - 1) for v in s.values()]
    low = min(x + y) * 1.08
    ax.plot([low, 0], [low, 0], color=MUTED, lw=0.7, ls=(0, (4, 3)))
    ax.scatter(x, y, s=13, color=BLUE, zorder=3, lw=0)
    ax.set_xlim(low, 0.8)
    ax.set_ylim(low, 0.8)
    ax.set_aspect("equal")
    ax.set_xlabel("change at level 6 (%)")
    ax.set_ylabel("change at level 8 with the LSTM (%)")
    A.save(fig, "line-lstm")


def cmix():
    """cmix 21 on the bytes of lstm(): the strongest general compressor we could run, without a number model."""
    s, length, raw = {}, {}, rows("numbers/openml-cmix.jsonl")
    name = {("paq8px", "-6"): "paq8px", ("paq8px + numbers", "-6"): "paq8px + numbers", ("paq8px", "-8L"): "LSTM", ("paq8px + numbers", "-8L"): "LSTM + numbers"}
    for r in rows("numbers/openml-lstm.jsonl"):
        s.setdefault(r["table"], {})[name[r["arm"], r["level"]]] = r["size"]
        length[r["table"]] = r["bytes"]
    for r in raw + rows("numbers/openml-cmix-numbers.jsonl"):                          # use 15: the number model inside cmix
        assert "error" not in r and r["arm"] not in s[r["table"]] and length[r["table"]] == r["bytes"], "a failed or repeated archive, or other bytes"
        s[r["table"]][r["arm"]] = r["size"]
    assert all(len(v) == 6 for v in s.values()), "not every table with two archives of cmix"
    interval = lambda c: "$[{:+.1f}, {:+.1f}]$".format(*c["95% interval of the mean"])  # noqa: E731
    body = []
    for part in (("mixsix", "cmix", "paq8px", "cmix / level 6"),
                             ("mixnet", "cmix", "LSTM", "cmix / LSTM"), None,
                             ("mixmodel", "paq8px + numbers", "cmix", "\\textbf{Model / cmix}"),
                             ("mixboth", "LSTM + numbers", "cmix", "Model, LSTM / cmix"), None,
                             ("mixin", "cmix + numbers", "cmix", "\\textbf{In cmix / cmix}"),
                             ("mixinnet", "cmix + numbers", "LSTM + numbers", "In cmix / model, LSTM")):
        if part is None:
            body.append("\\midrule")
            continue
        key, a, b, label = part
        c = SN.compare(s, a, b)
        body.append(f"{label} & {num(c['bytes'][1])} & {num(c['bytes'][0])} & {change(c['total %'])} & {change(c['mean %'])} & {interval(c)} & {c['smaller in']}/{c['tables']} & ${small_p(c['Wilcoxon p'])}$")
        number(**{f"{key}total": change(c["total %"]) + "\\%", f"{key}mean": change(c["mean %"]) + "\\%", f"{key}wins": c["smaller in"], f"{key}losses": c["larger in"], f"{key}ci": interval(c),
                  f"{key}p": small_p(c["Wilcoxon p"]), f"{key}worst": change(c["largest loss %"]) + "\\%", f"{key}plain": f"{abs(c['total %']):.1f}\\%"})
    table("line-cmix", "@{}lrrrrrrr@{}", "Comparison & Old bytes & New bytes & Total & Mean & 95\\% CI & Smaller & $p$", body)
    smallest = [min(v, key=v.get) for v in s.values()]
    number(mixbytes=num(sum(v["cmix"] for v in s.values())), mixminutes=f"{sum(r['seconds'] for r in raw) / len(raw) / 60:.0f}", mixhours=f"{sum(r['seconds'] for r in raw) / 3600:.0f}",
           mixsmallest=smallest.count("cmix"), mixinsmallest=smallest.count("cmix + numbers"), mixinbytes=num(sum(v["cmix + numbers"] for v in s.values())),
           mixinless=sum(v["cmix + numbers"] / v["cmix"] > v["LSTM + numbers"] / v["LSTM"] for v in s.values()))


def relational(size):
    """Virtual on the first 256 KiB (use 16): its plain Parquet file against the one with functions between columns. Typed columns, not text."""
    raw = rows("numbers/openml-virtual.jsonl")
    ok = [r for r in raw if "error" not in r]
    assert len(raw) == len(size) and all(r["table"] in size for r in raw)
    total = lambda k: sum(r[k] for r in ok)  # noqa: E731
    diff = [r.get("largest difference", 0.0) for r in ok if not r["same values"]]
    assert all(d > 0 for d in diff), "a table that differs in something else than numbers"
    columnar = {r["table"]: r["size"] for r in rows("numbers/openml-columnar.jsonl")}
    ours = sum(columnar[r["table"]] for r in ok)
    assert total("virtual columns") < total("plain") < total("virtual") and total("virtual columns zstd") > ours        # expectations (i) to (iii) of use 16
    number(virtualn=len(ok), virtualfailed=len(raw) - len(ok), virtualfound=sum(r["functions"] > 0 for r in ok), virtualfunctions=sum(r["functions"] for r in ok),
           virtualcolumns=change(100 * (total("virtual columns") / total("plain") - 1)) + "\\%",
           virtualzstd=change(100 * (total("virtual columns zstd") / total("plain zstd") - 1)) + "\\%",
           virtualwritten=f"{100 * (total('virtual') / total('plain') - 1):.1f}\\%", virtualsame=sum(r["same values"] for r in ok),
           virtualrounding=sum(d < 1e-8 for d in diff), virtualwrong=sum(d >= 1e-8 for d in diff),
           virtualbytes=num(total("virtual columns zstd")), virtualplainbytes=num(total("plain zstd")), virtualours=num(ours),
           virtualmodel=num(sum(size[r["table"]]["paq8px + numbers"] for r in ok)))


def squish():
    """Squish on forest cover at tolerance 0 (use 17): it keeps the rows and not their order, so it stands beside the archives of use 9 with a caveat."""
    got = {r["arm"]: r for r in rows("numbers/forest-squish.jsonl")}
    assert len(got) == 3 and not any("error" in r for r in got.values())
    whole = [r for r in got.values() if r["rows missing"] == 0 and r["rows back"] == r["rows"]]
    assert got["whole numbers"] in whole and not any(r["same order"] for r in got.values())        # expectation (i) of use 17
    best = min(whole, key=lambda r: r["size"])
    ours = {r["arm"]: r["archive"] for r in rows("numbers/long.jsonl") if r["table"] == "covertype-prefix"}
    ours["CM3"] = {r["arm"]: r["archive"] for r in rows("hints/covertype-24mib.jsonl")}["as it is"]
    assert best["size"] > max(ours.values())               # expectation (iii), and more: larger than every archive of use 9
    order = math.ceil(best["order bits"] / 8)
    times = lambda arm: f"{best['size'] / ours[arm]:.1f}"  # noqa: E731
    assert times("CM3") == "1.7", "the first paper (main.tex, missing baselines) says 1.7 times CM3 told the columns"
    number(squishbytes=num(best["size"]), squishrows=num(best["rows"]), squishorder=num(order), squishwithorder=num(best["size"] + order),
           squishwhole={3: "all three"}.get(len(whole), str(len(whole))), squishsorted=num(got["shipped"]["size"]), squishintegers=num(got["whole numbers"]["size"]),
           squishtimespaq=times("paq8px"), squishtimesmodel=times("paq8px + numbers"), squishtimesboth=times("numbers, two hints"), squishtimesown=times("CM3"),
           squishseconds=f"{best['seconds']:.0f}")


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
    for part in (principle, digits, known, development, plain_text, long_table, third):
        part()
    size = population()
    columnar(size)
    two_mib(size)
    ablation(size)
    landscape(size)
    relational(size)
    lstm()
    cmix()
    squish()
    A.finish("line-numbers")
