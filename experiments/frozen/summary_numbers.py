"""Summary of the number model on the second population, fixed before the tables were run.

    python3 -m experiments.frozen.summary_numbers RESULTS.jsonl [OUT.json]
"""
import json
import math
import random
import statistics
import sys

from scipy.stats import wilcoxon

PAIRS = [("paq8px + numbers", "paq8px"),                  # primary
         ("numbers", "cm3"), ("numbers", "paq8px"), ("cm3", "paq8px"), ("cells", "cm3"), ("values", "cells"), ("numbers", "values"),
         ("formulas", "cm3"), ("numbers + formulas", "numbers"), ("numbers", "formulas"), ("paq8px + numbers", "xz -9e")]


def compare(size, a, b):
    both = [t for t in size if a in size[t] and b in size[t]]
    if not both:
        return None
    logs = [math.log(size[t][a] / size[t][b]) for t in both]
    rng = random.Random(1)
    boot = sorted(statistics.fmean(rng.choices(logs, k=len(logs))) for _ in range(10000))
    pct = lambda x: round(100 * (math.exp(x) - 1), 2)     # noqa: E731
    A, B = sum(size[t][a] for t in both), sum(size[t][b] for t in both)
    return {"tables": len(both), "bytes": [A, B], "total %": round(100 * (A / B - 1), 2), "mean %": pct(statistics.fmean(logs)),
            "95% interval of the mean": [pct(boot[250]), pct(boot[9750])], "median %": pct(statistics.median(logs)),
            "smaller in": sum(x < 0 for x in logs), "larger in": sum(x > 0 for x in logs), "largest loss %": pct(max(logs)), "largest gain %": pct(min(logs)),
            "Wilcoxon p": float(wilcoxon(logs).pvalue) if any(logs) else 1.0}


def main():
    rows = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8")]
    size = {}
    for r in rows:
        size.setdefault(r["table"], {}).update({r["arm"]: r["size"]} if "size" in r else {})
    out = {"tables": len(size), "input bytes": sum({r["table"]: r["bytes"] for r in rows}.values()), "errors": [[r["table"], r["arm"], r["error"]] for r in rows if "error" in r],
           "comparisons": {f"{a} / {b}": compare(size, a, b) for a, b in PAIRS}}
    text = json.dumps(out, indent=1, ensure_ascii=False)
    print(text)
    if len(sys.argv) > 2:
        open(sys.argv[2], "w", encoding="utf-8").write(text + "\n")


if __name__ == "__main__":
    main()
