"""Summary of one evaluation file, fixed before the held-out tables were searched.

Size: xz -9e, with or without the automatic layout, whichever is smaller. "ten" allows only differences and powers of ten.

    python3 summary.py RESULTS.jsonl [CM3.jsonl]
"""
import json
import statistics
import sys


def size(a):
    return min(a["xz -9e"], a["layout, xz -9e"])


def main():
    rows = [json.loads(x) for x in open(sys.argv[1])]
    good = [r for r in rows if "error" not in r]
    kept = [r for r in good if any(q["kind"] == "factor" for q in r["factors info"]["trees"])]

    def total(group, arm):
        return round(100 * (sum(size(r[arm]) for r in group) / sum(size(r["original"]) for r in group) - 1), 2)
    sm = [r for r in good if r["smeared"]["trees"]]
    out = {"tables": len(good), "errors": [r["table"] for r in rows if "error" in r], "total_percent": {a: total(good, a) for a in ("ten", "factors")},
           "factor_kept_in": len(kept), "factor_columns": sum(q["kind"] == "factor" for r in kept for q in r["factors info"]["trees"])}
    if kept:
        gain = [100 * (size(r["factors"]) / size(r["ten"]) - 1) for r in kept]
        out["on_those_tables_percent"] = {a: total(kept, a) for a in ("ten", "factors")}
        out["factors_over_ten_percent"] = {"median": round(statistics.median(gain), 2), "best": round(min(gain), 2), "worst": round(max(gain), 2)}
        out["trees"] = [[r["table"], q["column"], q["decimals"], q["tree"], round(100 * (size(r["factors"]) / size(r["ten"]) - 1), 2)]
                        for r in sorted(kept, key=lambda r: size(r["factors"]) / size(r["ten"])) for q in r["factors info"]["trees"] if q["kind"] == "factor"]
    out["smeared"] = {"tables_with_a_factor": len(sm), "factors_over_ten_percent": [
        round(100 * (size(r["smeared"]["factors"]) / size(r["smeared"]["ten"]) - 1), 2) for r in sm]}
    if len(sys.argv) > 2:
        c = [json.loads(x) for x in open(sys.argv[2])]
        out["cm3"] = {a: {"total_percent": round(100 * (sum(r[a] for r in c) / sum(r["original"] for r in c) - 1), 2),
                          "smaller_than_ten_in": sum(r["factors"] < r["ten"] for r in c)} for a in ("ten", "factors")}
        out["cm3"]["tables"] = len(c)
        out["cm3"]["each"] = {r["table"]: [r["original"], r["ten"], r["factors"]] for r in c}
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
