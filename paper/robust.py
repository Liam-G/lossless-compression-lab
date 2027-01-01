"""What a comparison looks like when tables of one source count as one (use 18 of PROTOCOL.md). Everything here is computed after the runs.

A comparison is two sizes for every table, new and old. family(table) names the source of a table.
"""
import math

import numpy as np
from scipy.stats import wilcoxon

DRAWS, SEED = 10000, 1
TESTS = []                                                # (label, p) of every test that a paper prints, for Holm's correction


def second_population(table):
    """The 59 tables of use 6: two groups share a source, every other table stands alone."""
    name = table.rsplit("-", 1)[0]
    return "NASA software metrics" if name in ("jm1", "kc1", "pc1", "pc3", "pc4") else "mfeat" if name.startswith("mfeat-") else name


def package(table):
    """The first population: the R package that a table comes from."""
    return table.replace("__", "/").split("/")[0]


def note(label, p):
    TESTS.append((label, float(p)))
    return p


def holm(tests=None):
    """[(label, p, adjusted p)], the smallest p first; a test entered twice counts once."""
    seen = {}
    for label, p in tests if tests is not None else TESTS:
        seen.setdefault(label, p)
    order = sorted(seen.items(), key=lambda x: x[1])
    out, worst = [], 0.0
    for i, (label, p) in enumerate(order):
        worst = max(worst, min(1.0, (len(order) - i) * p))
        out.append((label, p, worst))
    return out


def pct(x):
    return 100 * (math.exp(x) - 1)


def stats(new, old, family, weights=None):
    """new, old: {table: bytes}. Changes are new against old, in percent."""
    tables = sorted(set(new) & set(old))
    a, b = np.array([new[t] for t in tables], float), np.array([old[t] for t in tables], float)
    logs = np.log(a / b)
    names = sorted({family(t) for t in tables})
    member = np.array([names.index(family(t)) for t in tables])
    groups = [np.flatnonzero(member == g) for g in range(len(names))]
    rng = np.random.default_rng(SEED)
    means, totals = [], []
    for _ in range(DRAWS):
        at = np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])
        means.append(logs[at].mean())
        totals.append(a[at].sum() / b[at].sum())
    per_family = np.array([logs[g].mean() for g in groups])
    total = lambda keep: 100 * (a[keep].sum() / b[keep].sum() - 1)  # noqa: E731
    everything = np.ones(len(tables), bool)
    out_one = {names[g]: (total(member != g), pct(logs[member != g].mean())) for g in range(len(names))}
    moved = max(out_one, key=lambda n: abs(out_one[n][0] - total(everything)))
    by_bytes = np.argsort(a - b)                           # the tables that save most bytes first
    without = {}
    for k in (1, 3, 5):
        keep = everything.copy()
        keep[by_bytes[:k]] = False
        without[k] = total(keep)
    q = np.percentile(100 * (a / b - 1), [25, 50, 75])
    return {"tables": len(tables), "families": len(names), "total %": total(everything), "mean %": pct(logs.mean()),
            "interval of the mean, families": [pct(x) for x in np.percentile(means, [2.5, 97.5])],
            "90% interval of the mean, families": [pct(x) for x in np.percentile(means, [5, 95])],
            "interval of the total, families": [100 * (x - 1) for x in np.percentile(totals, [2.5, 97.5])],
            "quartiles %": [float(x) for x in q], "sd of the change, points": float(np.std(100 * (a / b - 1), ddof=1)),
            "worst %": float(100 * (a / b - 1).max()), "best %": float(100 * (a / b - 1).min()), "smaller in": int((logs < 0).sum()), "larger in": int((logs > 0).sum()),
            "p, families": float(wilcoxon(per_family).pvalue) if per_family.any() else 1.0,
            "families smaller": int((per_family < 0).sum()),
            "a family out, total %": [min(v[0] for v in out_one.values()), max(v[0] for v in out_one.values())],
            "a family out, mean %": [min(v[1] for v in out_one.values()), max(v[1] for v in out_one.values())],
            "family that moves the total most": moved, "total without it %": out_one[moved][0],
            "total without the tables that save most %": without, "most bytes saved by": [tables[i] for i in by_bytes[:5]]}


def level(s, margin=1.0):
    """Use 18: two things are called level only if the 90% interval of the ratio of geometric means lies inside 1 +- margin %."""
    lo, hi = s["90% interval of the mean, families"]
    return -margin < lo and hi < margin


def difference(x, family, tables):
    """x: one number per table (a difference of two gains, in points). Mean with 90% and 95% intervals from resampling families."""
    v = np.array([x[t] for t in tables], float)
    names = sorted({family(t) for t in tables})
    member = np.array([names.index(family(t)) for t in tables])
    groups = [np.flatnonzero(member == g) for g in range(len(names))]
    rng = np.random.default_rng(SEED)
    means = [v[np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])].mean() for _ in range(DRAWS)]
    return {"mean": float(v.mean()), "90%": [float(q) for q in np.percentile(means, [5, 95])], "95%": [float(q) for q in np.percentile(means, [2.5, 97.5])]}
