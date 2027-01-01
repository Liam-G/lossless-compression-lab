"""Summary of use 19 (tables from outside every collection used so far), fixed before any of them was opened.

    python3 -m experiments.frozen.summary_external RESULTS.jsonl [OUT.json]

A record is named "table @ place". Places: first, middle, last (256 KiB each), shuffled (the lines of the first in another order), 2 MiB, 16 MiB.
The primary comparison is paq8px with the number model against paq8px on the place "first".
"""
import json
import math
import sys

from scipy.stats import wilcoxon

from .summary_numbers import compare

PAIRS = [("paq8px + numbers", "paq8px"), ("numbers", "cm3"), ("paq8px + numbers", "xz -9e"), ("paq8px", "xz -9e"), ("cm3", "paq8px")]
UNREAD = ("higgs", "miniboone", "air-quality")            # numbers written in a way the model does not read (exponents, decimal commas): named before the run


def load(path):
    size, length, errors = {}, {}, []
    for x in open(path, encoding="utf-8"):
        r = json.loads(x)
        table, place = r["table"].split(" @ ")
        length[place, table] = r["bytes"]
        if "size" in r:
            size.setdefault(place, {}).setdefault(table, {})[r["arm"]] = r["size"]
        else:
            errors.append([r["table"], r["arm"], r.get("error")])
    return size, length, errors


def gain(v, a="paq8px + numbers", b="paq8px"):
    return math.log(v[a] / v[b])


def summary(size, length, errors):
    out = {"errors": errors, "places": {}}
    for place, s in size.items():
        read = {t: v for t, v in s.items() if t not in UNREAD}
        out["places"][place] = {"tables": len(s), "input bytes": sum(n for (p, _), n in length.items() if p == place),
                                "all": {f"{a} / {b}": compare(s, a, b) for a, b in PAIRS},
                                "without the tables whose numbers the model does not read": {f"{a} / {b}": compare(read, a, b) for a, b in PAIRS[:2]},
                                "per table %": {t: {f"{a} / {b}": round(100 * (v[a] / v[b] - 1), 2) for a, b in PAIRS[:2] if a in v and b in v} for t, v in sorted(s.items())}}
    first = size.get("first", {})
    for other, a, b in (("shuffled", "paq8px + numbers", "paq8px"), ("shuffled", "numbers", "cm3"), ("middle", "paq8px + numbers", "paq8px"), ("last", "paq8px + numbers", "paq8px"),
                        ("2 MiB", "paq8px + numbers", "paq8px"), ("2 MiB", "numbers", "cm3"), ("16 MiB", "numbers", "cm3")):
        s = size.get(other, {})
        both = [t for t in s if t in first and a in s[t] and b in s[t] and a in first[t] and b in first[t]]
        if not both:
            continue
        d = [gain(s[t], a, b) - gain(first[t], a, b) for t in both]          # above 0: the model gains less there than on the first 256 KiB
        out.setdefault("against the first 256 KiB", {})[f"{other}: {a} / {b}"] = {
            "tables": len(both), "gains less in": sum(x > 0 for x in d), "gains more in": sum(x < 0 for x in d),
            "mean difference, points": round(sum(100 * (s[t][a] / s[t][b] - first[t][a] / first[t][b]) for t in both) / len(both), 2),
            "Wilcoxon p": float(wilcoxon(d).pvalue) if any(d) and len(d) > 1 else 1.0}
    # how far the gain of one table moves with the place in the file
    spread = {}
    for t in first:
        g = [100 * (size[p][t]["paq8px + numbers"] / size[p][t]["paq8px"] - 1) for p in ("first", "middle", "last")
             if t in size.get(p, {}) and "paq8px + numbers" in size[p][t] and "paq8px" in size[p][t]]
        if len(g) == 3:
            spread[t] = [round(x, 2) for x in g]
    out["gain at the three places %"] = spread
    return out


def main():
    out = summary(*load(sys.argv[1]))
    text = json.dumps(out, indent=1, ensure_ascii=False)
    print(text)
    if len(sys.argv) > 2:
        open(sys.argv[2], "w", encoding="utf-8").write(text + "\n")


if __name__ == "__main__":
    main()
