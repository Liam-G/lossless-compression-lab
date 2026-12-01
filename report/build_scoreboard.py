"""Build report/data/scoreboard.json: for every benchmark input, our best archive against the best standard tool.

Sources
  research/large-scale/results/archives.jsonl   every verified receipt (ours and standard codecs)
  report/data/baseline-panel.jsonl              gzip/bzip2/xz/zstd-19/brotli/PPMd on the same inputs
  report/data/rerun-status.jsonl                outcome of re-running each receipt for this report

    python3 report/build_scoreboard.py
"""

import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "report/data"

STANDARD = {"zstd3", "zstd19", "xz9e", "djvu", "djvu-wide", "djvu-multi", "group4", "png1", "jbig", "jxl",
            "png", "webp", "ffv1", "h264lossless"}
NICE = {"zstd3": "zstd -3", "zstd19": "zstd -19", "xz9e": "xz -9e", "djvu": "DjVu", "djvu-wide": "DjVu",
        "djvu-multi": "DjVu", "group4": "CCITT G4", "png1": "PNG", "jbig": "JBIG", "jxl": "JPEG XL",
        "png": "PNG", "webp": "WebP", "ffv1": "FFV1", "h264lossless": "H.264 lossless", "gzip-9": "gzip -9",
        "bzip2-9": "bzip2 -9", "xz-9e": "xz -9e", "zstd-19-long": "zstd -19", "brotli-11": "brotli -11",
        "ppmd-o10": "PPMd"}

# dataset -> (kind, short description, chapter)
INPUTS = {
    "wiki-dev": ("real", "Wikipedia text, 24 MiB", 6),
    "wiki-transfer": ("real", "Wikipedia text, another 24 MiB", 6),
    "enwik8": ("real", "Wikipedia text, enwik8 (100 MB)", 6),
    "numerical": ("real", "Silesia numerical files (mr + x-ray + sao)", 4),
    "nci": ("real", "Silesia nci (chemical database)", 4),
    "mozilla": ("real", "Silesia mozilla (Firefox binaries)", 4),
    "samba": ("real", "Silesia samba (source tarball)", 4),
    "webster": ("real", "Silesia webster (dictionary)", 4),
    "noaa-1990-prefix": ("real", "NOAA weather records 1990", 4),
    "noaa-2020-prefix": ("real", "NOAA weather records 2020", 4),
    "covertype-prefix": ("real", "UCI forest-cover table", 4),
    "manual-graphs": ("real", "Rendered manual: Graphviz guides", 5),
    "manual-library": ("real", "Rendered manual: Graphviz library", 5),
    "manual-transfer": ("real", "Rendered manual: NASM", 5),
    "manual-valgrind": ("real", "Rendered manual: Valgrind (dots in grey boxes)", 5),
    "luma-jake": ("real", "Video clip 1 (grayscale frames)", 5),
    "luma-kath": ("real", "Video clip 2 (grayscale frames)", 5),
    "luma-rei": ("real", "Video clip 3 (grayscale frames)", 5),
    "wall0.ppm": ("real", "Photo 1 (RGB)", 5),
    "wall1.ppm": ("real", "Photo 2 (RGB)", 5),
    "wall2.ppm": ("real", "Photo 3 (RGB)", 5),
    "numpy-update": ("real", "NumPy release given the previous one", 5),
    "mesa-update": ("real", "Mesa release given the previous one", 5),
    "place-distances": ("derived", "Distances between 4,600 real places", 5),
    "arc-distances": ("derived", "Great-circle angles between the same places", 5),
    "affine-pairs": ("derived", "Our archived formula instructions", 2),
    "formula-text": ("derived", "Our formula listing as text", 2),
    "cofattore-Q.base256": ("derived", "Q: the record archive as an integer", 1),
    "neif-archive9": ("derived", "Neif: a later enwik9 archive", 1),
    "repdigit-costs": ("self", "Census tables printed by our enumerator", 2),
    "repdigit-witnesses": ("self", "Witness records printed by our enumerator", 2),
    "nonunit-witnesses": ("self", "New witness records printed by our enumerator", 2),
    "evolved-volume": ("planted", "3-D field from a hidden automaton + low rank", 3),
    "noisy-spacetime": ("planted", "4-D noisy field from a hidden automaton", 3),
    "modular-panels": ("planted", "Byte orbit hiding a Kronecker product", 3),
    "learned-field": ("planted", "Field from a hidden cellular rule", 3),
    "shared-orbit-1000": ("planted", "Matrices 1,000 automaton steps from simple", 3),
    "evolved-stamps": ("planted", "Stamps evolved by an automaton", 4),
    "hidden-products": ("planted", "Products hiding a repdigit factor", 2),
    "three-seeds": ("planted", "Sums of three generators", 2),
    "walk-distances": ("planted", "Distances along a random planar walk", 5),
    "uniform": ("control", "Uniform random bytes", 0),
    "random-triangle": ("control", "Random triangle of distances", 0),
    "shuffled-witnesses": ("control", "Witness records with values shuffled", 2),
    "nci-row-shuffled": ("control", "nci with characters shuffled inside rows", 4),
    "graphs-shuffled-lines": ("control", "Graphviz pages with scanlines shuffled", 4),
}


def jsonl(path):
    return [json.loads(line) for line in path.open()] if path.exists() else []


def pct(a, b):
    p = (a / b - 1) * 100
    s = f"{p:+.1f}%" if abs(p) >= 0.1 else f"{p:+.3f}%"
    s = s.replace("-", "−")
    return f"**{s}**" if p < 0 else s


CM_STEPS = [  # (log name, 'Version: what changed')
    ("cmlab-v1", "CM v1: orders 1–6, word, match, 2 mixers"),
    ("cm2lab-v2", "CM2 v2: + longer orders, word pairs, markup"),
    ("cm2lab-v3", "CM2 v3: bit-history states, indirect context"),
    ("cm2lab-v4", "CM2 v4: number and line-format contexts"),
    ("cm2lab-v5", "CM2 v5: mixer chosen by order-2 node"),
    ("cm2lab-v6", "CM2 v6: indirect contexts on byte and word history"),
    ("cm2lab-v7", "CM2 v7: confidence input to the mixer removed"),
    ("cm2lab-v8", "CM2 v8: more indirect contexts, faster decay"),
    ("cm2lab-v9", "CM2 v9: tuned knobs (coordinate descent)"),
    ("cm2lab-v10", "CM2 v10: word-skip and 12-byte contexts"),
    ("cm3-v5", "CM3 v5: cache-line tables + LSTM 192"),
    ("cm3-v7", "CM3 v7: LSTM learning-rate decay"),
    ("cm3-v8", "CM3 v8: best of 32 earlier matches"),
    ("cm3-v9", "CM3 v9: 2nd mixing layer, 2nd match, stems"),
]


def fill(path, marker, body):
    """Replace the text between <!-- BEGIN marker --> and <!-- END marker --> (inserting the pair at a
    <!-- marker --> placeholder the first time)."""
    text = path.read_text()
    begin, end = f"<!-- BEGIN {marker} -->", f"<!-- END {marker} -->"
    if begin not in text:
        text = text.replace(f"<!-- {marker} -->", begin + "\n" + end)
    a, _, rest = text.partition(begin)
    _, _, b = rest.partition(end)
    path.write_text(a + begin + "\n" + body.strip() + "\n" + end + b)


def chapter_tables(rows):
    """Tables inside the report chapters, generated from scoreboard.json so they never drift."""
    report = ROOT / "report"
    lines = ["| Input | Kind | Best standard tool on the raw bytes | Our best (archive or transform → tool) | Difference |",
             "|---|---|---:|---:|---:|"]
    for r in rows:
        if r["chapter"] != 4 or not r["best_standard_bytes"]:
            continue
        lines.append(f"| {r['label']} | {r['kind']} | {r['best_standard_bytes']:,} ({r['best_standard']}) | "
                     f"{r['ours_bytes']:,} (`{r['ours_codec']}`) | {pct(r['ours_bytes'], r['best_standard_bytes'])} |")
    lines.append("")
    lines.append("*Generated by [`build_scoreboard.py`](build_scoreboard.py) from the receipts and the baseline panel. "
                 "A transform is credited only when it beats the same tool on the raw bytes.*")
    fill(report / "4-preprocessing.md", "CH3-TABLE", "\n".join(lines))


LADDER_TOOLS = [("gzip-9", "gzip -9"), ("bzip2-9", "bzip2 -9"), ("xz-9e", "xz -9e"), ("ppmd-o10", "PPMd"),
                ("cm3-cost", "CM3 (ours)")]


def ladder_rows():
    return jsonl(DATA / "ladder.jsonl")


def entropy_cells(r):
    h, kt = r["h"], r["kt"]
    return [f"{h[0]:.3f}", f"{h[1]:.3f}", f"{h[2]:.3f}", f"{kt[2]:.3f}"]


def size_cells(r, base=None):
    out = []
    for t, _ in LADDER_TOOLS:
        v = r["sizes"].get(t)
        if not v:
            out.append("—")
        elif base and base["sizes"].get(t):
            out.append(f"{v:,} ({pct(v, base['sizes'][t])})")
        else:
            out.append(f"{v:,}")
    return out


def ladder_tables():
    rows = ladder_rows()
    if not rows:
        return
    report = ROOT / "report"
    raw = {r["dataset"]: r for r in rows if r["profile"] == "raw"}
    head = ("| Stream | H₀ | H₁ | H₂ | adaptive order 2 | " + " | ".join(n for _, n in LADDER_TOOLS) + " |\n"
            "|---|---:|---:|---:|---:|" + "---:|" * len(LADDER_TOOLS))
    note = ("\n\n*Entropies in bits per original byte (plug-in H, and the adaptive order-2 code length a decoder that "
            "learns as it goes really pays); sizes in bytes, CM3 as an exact coding cost. Generated from "
            "[`entropy_ladder.py`](../research/large-scale/entropy_ladder.py) output.*")
    # chapter 0: enwik8 first 10 MB and its text views
    if "e10m" in raw:
        lines = [head, "| first 10 MB of enwik8 | " + " | ".join(entropy_cells(raw["e10m"]) + size_cells(raw["e10m"])) + " |"]
        for r in rows:
            if r["dataset"] == "e10m" and r["profile"].startswith("view-"):
                lines.append(f"| after {r['profile'][5:]} | " + " | ".join(entropy_cells(r) + size_cells(r, raw["e10m"])) + " |")
        fill(report / "0-mission-and-theory.md", "H-E10M", "\n".join(lines) + note)
    # chapter 1: the high-entropy targets
    names = {"fx2-archive9": "record archive (archive9)", "cofattore-Q.base256": "Q = archive9 ÷ 3,072",
             "neif-archive9": "Neif archive"}
    lines = [head.replace("| Stream |", "| Stream | Bytes |").replace("|---|", "|---|---:|", 1)]
    for d, label in names.items():
        if d in raw:
            lines.append(f"| {label} | {raw[d]['original_bytes']:,} | "
                         + " | ".join(entropy_cells(raw[d]) + size_cells(raw[d])) + " |")
    smallest = []
    for d, label in names.items():
        if d in raw:
            tool, size = min(raw[d]["sizes"].items(), key=lambda kv: kv[1])
            if size < raw[d]["original_bytes"]:
                smallest.append(f"{tool} makes the {label} {raw[d]['original_bytes'] - size:,} bytes smaller "
                                f"({100 * (raw[d]['original_bytes'] - size) / raw[d]['original_bytes']:.4f}%)")
    extra = (" The only size below the input: " + "; ".join(smallest) + "; see 1.5 for what in the archive is "
             "not compressed text.") if smallest else ""
    if len(lines) > 1:
        fill(report / "1-record-archive.md", "H-ARCHIVE", "\n".join(lines) + note[:-1] + extra + "*")
    # chapter 4: every transform, gain per back end
    lines = ["| Input | Transform | H₀ before → after | adaptive order 2 before → after | "
             + " | ".join(n for _, n in LADDER_TOOLS) + " |", "|---|---|---:|---:|" + "---:|" * len(LADDER_TOOLS)]
    for r in sorted(rows, key=lambda r: (r["dataset"], r["profile"])):
        if r["profile"] == "raw" or r["dataset"] not in raw:
            continue
        b = raw[r["dataset"]]
        label = INPUTS.get(r["dataset"], (None, r["dataset"]))[1] if r["dataset"] != "e10m" else "first 10 MB of enwik8"
        cells = [f"{b['h'][0]:.2f} → {r['h'][0]:.2f}", f"{b['kt'][2]:.2f} → {r['kt'][2]:.2f}"]
        for t, _ in LADDER_TOOLS:
            cells.append(pct(r["sizes"][t], b["sizes"][t]) if r["sizes"].get(t) and b["sizes"].get(t) else "—")
        lines.append(f"| {label} | `{r['profile']}` | " + " | ".join(cells) + " |")
    fill(report / "4-preprocessing.md", "LADDER-TABLE", "\n".join(lines) +
         "\n\n*Each cell: change in compressed size when the tool gets the transformed stream instead of the original "
         "(negative = more compressible). Entropies in bits per original byte.*")


SAMPLE_NAMES = {"text": "Wikipedia text (enwik8)", "xz-output": "xz output of enwik8 (already compressed)",
                "random": "random bytes (seeded)", "record-archive-q": "record archive Q",
                "planted": "planted: number built from 4 recurring factors",
                "planted-low-rank": "planted: rank-4 bit grid, 0.5% noise",
                "planted-automaton": "planted: sparse blocks run forward by the automaton"}


def pipeline_tables():
    report = ROOT / "report"
    order = ["text", "xz-output", "random", "record-archive-q", "planted", "planted-low-rank", "planted-automaton"]
    folder = DATA / "division-chain"
    rows = [(n, json.loads((folder / f"{n}.json").read_text())) for n in order if (folder / f"{n}.json").exists()]
    if rows:
        lines = ["| 64 KiB sample | Steps | Bits removed / step | Bits needed / step | Best tool on the original | "
                 "Best tool on the chain (encoding) | Chain vs original |", "|---|---:|---:|---:|---:|---:|---:|"]
        for n, d in rows:
            best_o = min((v, k) for k, v in d["original"].items() if k != "raw")
            best_c = min((v, k, e) for e, s in d["encodings"].items() for k, v in s.items() if k != "raw")
            lines.append(f"| {SAMPLE_NAMES.get(n, n)} | {d['steps']:,} | {d['bits_removed_per_step']:.1f} | "
                         f"{d['bits_needed_per_step']:.1f} | {best_o[0]:,} ({best_o[1]}) | {best_c[0]:,} ({best_c[1]}, "
                         f"{best_c[2].split(' (')[0]}) | {pct(best_c[0], best_o[0])} |")
        lines.append("\nThe number of steps depends only on the size of the number, not on what the bytes mean: every 64 KiB "
                     "input needs about 13,380 steps, and each step costs about 6 bits more than it removes. Only the "
                     "planted number, built from recurring factors, has steps that remove more than they cost.")
        lines.append("\n*Every chain was decoded back to the sample and compared byte for byte. Bits needed per step = "
                     "log₂ 20,001 for δ + the empirical entropy of each prime's exponent (an optimistic bound).*")
        fill(report / "1-record-archive.md", "PIPE1-TABLE", "\n".join(lines))
    folder = DATA / "matrix-cellular"
    rows = [(n, json.loads((folder / f"{n}.json").read_text())) for n in order if (folder / f"{n}.json").exists()]
    if rows:
        lines = ["| 64 KiB sample | GF(2) rank (max 512) | Ones in E (best k) | Best tool on the original | "
                 "Best tool on U, V, E | Block entropy before → after automaton | Best tool on blocks → on seeds + steps |",
                 "|---|---:|---:|---:|---:|---:|---:|"]
        for n, d in rows:
            best_o = min((v, k) for k, v in d["original"].items() if k != "raw")
            bf = min(d["factors"], key=lambda f: min(v for k, v in f["serialised"].items() if k != "raw"))
            bfs = min((v, k) for k, v in bf["serialised"].items() if k != "raw")
            ca = d["cellular"][0]
            ob = min(v for k, v in ca["original_blocks"].items() if k != "raw")
            sb = min(v for k, v in ca["seeds_plus_steps"].items() if k != "raw")
            lines.append(f"| {SAMPLE_NAMES.get(n, n)} | {d['gf2_rank']} / {d['grid'][0]} | {bf['e_ones_share']:.1%} "
                         f"(k = {bf['k']}) | {best_o[0]:,} ({best_o[1]}) | {bfs[0]:,} ({bfs[1]}) | "
                         f"{ca['mean_block_entropy_before']:.3f} → {ca['mean_block_entropy_after']:.3f} | "
                         f"{ob:,} → {sb:,} ({pct(sb, ob)}) |")
        lines.append("\nThe automaton always lowers the bit entropy of the blocks (0.99 → 0.91 on every real input), "
                     "yet the files grow: the step count costs a byte per block and the sparser states are no easier "
                     "for xz, zstd or PPMd. Only the planted inputs, made by a low-rank product or by the automaton "
                     "itself, shrink.")
        lines.append("\n*Every factorisation and every automaton run was inverted and compared bit for bit. Block "
                     "entropy = mean binary entropy of the 64 bits of each 8×8 block.*")
        fill(report / "1-record-archive.md", "PIPE2-TABLE", "\n".join(lines))


def error_category(err):
    """A short public label instead of the raw error text (which can contain local paths)."""
    if not err:
        return ""
    for key, label in (("CalledProcessError", "codec exited with an error"),
                       ("FileNotFoundError", "input or tool missing"),
                       ("TimeoutExpired", "timed out"), ("MemoryError", "out of memory"),
                       ("mismatch", "decoded output differs")):
        if key in err:
            return label
    return "failed"


def scrub_status():
    """Copied rerun log: replace raw error strings by a category, drop anything path-like."""
    path = DATA / "rerun-status.jsonl"
    if path.exists():
        rows = jsonl(path)
        for r in rows:
            r["error"] = error_category(r.get("error", ""))
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def rerun_summary():
    """report/data/rerun-summary.md from rerun-status.jsonl."""
    rows = jsonl(DATA / "rerun-status.jsonl")
    receipts = jsonl(ROOT / "research/large-scale/results/archives.jsonl")
    skipped = sum(r["dataset"] == "enwik9" for r in receipts)
    pending = len(receipts) - skipped - len(rows)
    count = {}
    for r in rows:
        count[r["verdict"]] = count.get(r["verdict"], 0) + 1
    out = ["# Rerun of every published benchmark receipt", "",
           "For this report every receipt in [`archives.jsonl`](../../research/large-scale/results/archives.jsonl) "
           "was run again from scratch with [`rerun_all.py`](../../research/large-scale/rerun_all.py): encode, decode "
           "in a separate process, compare every byte, then compare the new archive with the published one.", "",
           "| Outcome | Receipts |", "|---|---:|"]
    names = {"identical": "Identical archive (same size and SHA-256)",
             "same-size": "Same size, different bytes", "different": "Different size",
             "failed": "Failed (encoder, decoder or comparison)"}
    for k in ("identical", "same-size", "different", "failed"):
        out.append(f"| {names[k]} | {count.get(k, 0)} |")
    out.append(f"| Not rerun (enwik9 inputs; this report tests on enwik8) | {skipped} |")
    if pending:
        out.append(f"| Still running when this page was generated | {pending} |")
    odd = [r for r in rows if r["verdict"] != "identical"]
    if odd:
        out += ["", "## Receipts that did not reproduce identically", "",
                "| Input | Codec | Published bytes | New bytes | Outcome | Note |", "|---|---|---:|---:|---|---|"]
        for r in odd:
            new = f"{r['new_bytes']:,}" if r["new_bytes"] else "—"
            out.append(f"| {r['dataset']} | `{r['codec']}` | {r['published_bytes']:,} | {new} | {r['verdict']} | "
                       f"{r.get('error', '')[:120]} |")
    out.append("")
    (DATA / "rerun-summary.md").write_text("\n".join(out))


def main():
    receipts = jsonl(ROOT / "research/large-scale/results/archives.jsonl")
    panel = jsonl(DATA / "baseline-panel.jsonl")
    scrub_status()
    rerun = {(r["dataset"], r["codec"]): r["verdict"] for r in jsonl(DATA / "rerun-status.jsonl")}
    std = collections.defaultdict(dict)
    ours = collections.defaultdict(list)
    for r in receipts:
        size = r["archive_plus_reference_bytes"]
        if r["codec"] in STANDARD:
            name = NICE[r["codec"]]
            std[r["dataset"]][name] = min(size, std[r["dataset"]].get(name, size))
        else:
            ours[r["dataset"]].append((size, r["codec"], rerun.get((r["dataset"], r["codec"]), "carried over")))
    # Our reversible transform followed by an unchanged standard back end (fully serialized, round-trip checked).
    for r in jsonl(ROOT / "research/large-scale/results/preprocessing.jsonl"):
        if not r.get("verified", True):
            continue
        for backend, b in r["backends"].items():
            # Credit the transform only when it beats the same back end on the raw bytes.
            if b["prepared"]["bytes"] < b["raw"]["bytes"]:
                ours[r["dataset"]].append((b["prepared"]["bytes"], f"{r['profile']} + {backend}", "carried over"))
    # The same transforms re-run for this report, followed by every panel tool (credited only when the transform
    # beats that same tool on the raw bytes).
    raw_by_tool = {(r["dataset"], r["tool"]): r["archive_bytes"] for r in panel if r["verified"]}
    for r in jsonl(DATA / "paired-panel.jsonl"):
        base = raw_by_tool.get((r["dataset"], r["tool"]))
        if r["verified"] and base and r["archive_bytes"] < base:
            ours[r["dataset"]].append((r["archive_bytes"], f"{r['profile']} → {NICE[r['tool']]}", "re-verified"))
    for r in panel:
        if r["verified"]:
            name = NICE[r["tool"]]
            std[r["dataset"]][name] = min(r["archive_bytes"], std[r["dataset"]].get(name, r["archive_bytes"]))
    rows = []
    for d, (kind, label, chapter) in INPUTS.items():
        if d not in ours:
            continue
        n = next(r["input_bytes"] for r in receipts if r["dataset"] == d)
        size, codec, status = min(ours[d])
        best_std = min(std[d].items(), key=lambda kv: kv[1]) if std[d] else (None, None)
        rows.append(dict(dataset=d, kind=kind, label=label, chapter=chapter, input_bytes=n,
                         ours_codec=codec, ours_bytes=size, ours_status=status,
                         best_standard=best_std[0], best_standard_bytes=best_std[1], standard=std[d],
                         panel_complete=all(t in std[d] for t in ("gzip -9", "bzip2 -9", "brotli -11", "PPMd"))))
    (DATA / "scoreboard.json").write_text(json.dumps(rows, indent=1))
    chapter_tables(rows)
    for r in rows:
        b = r["best_standard_bytes"]
        ratio = f"{r['ours_bytes'] / b:6.3f}" if b else "   -  "
        print(f"{r['kind']:8} {r['dataset']:22} ours {r['ours_bytes']:>12,} ({r['ours_codec']}) "
              f"best std {b or 0:>12,} ({r['best_standard']}) ratio {ratio} panel={r['panel_complete']}")


def cm_history_table():
    """Chapter 6: every context-mixer version on the same first 10 MB of enwik8."""
    folder = ROOT / "research/context-mixer/history/results"
    rows = []
    for key, label in CM_STEPS:
        log = folder / f"{key}.log"
        m = re.search(r"(\d+) bytes\s+([0-9.]+) bits/byte\s+\[(\d+)s\]", log.read_text()) if log.exists() else None
        if m:
            rows.append((key, label, int(m.group(1)), float(m.group(2)), int(m.group(3))))
    if not rows:
        return
    panel = {r["tool"]: r["archive_bytes"] for r in jsonl(DATA / "baseline-panel.jsonl")
             if r["dataset"] == "e10m" and r["verified"]}
    lines = ["| Version | What changed | Coding cost for 10 MB (bytes) | bits/char | vs previous | Results |",
             "|---|---|---:|---:|---:|---|"]
    prev = None
    for key, label, size, bpc, sec in rows:
        name, _, what = label.partition(": ")
        step = "" if prev is None else f"{100 * (size - prev) / prev:+.2f}%"
        lines.append(f"| {name} | {what or '—'} | {size:,} | {bpc:.3f} | {step} | "
                     f"[log](../research/context-mixer/history/results/{key}.log) |")
        prev = size
    for tool, nice in (("xz-9e", "xz -9e"), ("ppmd-o10", "PPMd order 10")):
        if tool in panel:
            lines.append(f"| *{nice}* | reference (real archive) | {panel[tool]:,} | {8 * panel[tool] / 1e7:.3f} | | |")
    first, last = rows[0][2], rows[-1][2]
    lines += ["", f"Same input (first 10,000,000 bytes of enwik8), same table budget per family (CM3: `BITS=20`). "
              "Sizes are exact coding costs ($\\sum -\\log_2 p$ over every bit), which an arithmetic coder reaches "
              "about 0.02% lower (the cost clamps probabilities); run times were not comparable (other jobs shared the machine) and are left out. "
              f"From the first mixer to CM3 v9 the size falls {100 * (first - last) / first:.1f}% "
              f"({first:,} → {last:,}); CM3 v9 is {100 * (panel.get('ppmd-o10', last) - last) / panel.get('ppmd-o10', last):.1f}% "
              f"smaller than PPMd.",
              "", "<picture><source media=\"(prefers-color-scheme: dark)\" srcset=\"figures/cm-history-dark.svg\">"
              "<img alt=\"Size of the first 10 MB of enwik8 for every context-mixer version\" src=\"figures/cm-history-light.svg\"></picture>"]
    fill(ROOT / "report/6-text.md", "CM-HISTORY-10MB", "\n".join(lines))


KIND_LABEL = {"text": "text", "xz-output": "xz output", "random": "random", "record-archive-q": "archive Q",
              "planted": "planted", "planted-2k": "planted"}


def price_points():
    """(family, input label, bits to name the choice, bits the best choice saves) for every search experiment."""
    pts = []
    # division chain, per step: bits removed by dividing vs bits to describe delta and D (honest adaptive code)
    for f in sorted((ROOT / "research/division-chain/results").glob("sweep-*.json")):
        d = json.loads(f.read_text())
        runs = [r for r in d["runs"] if r["bound"] == 251 and r["radius"] == 10000 and r["rule"] == "efficiency"]
        if runs:
            r = runs[0]
            pts.append(("division chain, per step", KIND_LABEL.get(d["input"], d["input"]),
                        r["needed_per_step"], r["removed_per_step"]))
    # rule tournament, per 8x8 block: best of 65,536 rules x 128 steps
    for f in sorted((ROOT / "research/matrix-cellular/results").glob("tournament-*.json")):
        d = json.loads(f.read_text())
        s = d["summary"]
        pts.append(("automaton rule tournament, per block", KIND_LABEL.get(d["input"], d["input"]),
                    s["choice_bits_per_block"], s["mean_raw_gain_bits"]))
    # coincidence hunt on 300 characters of Wikipedia: longest exact run from the start vs naming cost
    log = ROOT / "research/coincidence-hunt/results/anarchism.log"
    if log.exists():
        fam = None
        for line in log.read_text().splitlines():
            m = re.match(r"=== ([\w+ ]+):", line)
            if m:
                fam = m.group(1)
            m = re.search(r"naming one costs ([0-9.]+) bits", line)
            if m:
                cost = float(m.group(1))
            m = re.search(r"longest exact run from the start: (\d+) bits", line)
            if m and fam:
                pts.append(("coincidence hunt on 300 characters (one point per generator family)", fam, cost, float(m.group(1))))
    return pts




def sweep_runs():
    out = {}
    for f in sorted((ROOT / "research/division-chain/results").glob("sweep-*.json")):
        d = json.loads(f.read_text())
        out[KIND_LABEL.get(d["input"], d["input"])] = d
    return out


def sweep_table():
    """Division chain sweep: best and worst setting per input, and per step rule."""
    runs = sweep_runs()
    if not runs:
        return
    lines = ["| Input (2 KiB) | Settings tried | Best setting (rule, primes ≤ B, radius R) | Chain ÷ input, best | Chain ÷ input, worst | Bits removed / needed per step (best) |",
             "|---|---:|---|---:|---:|---:|"]
    for label, d in runs.items():
        rs = d["runs"]
        b = min(rs, key=lambda r: r["ratio"])
        w = max(rs, key=lambda r: r["ratio"])
        lines.append(f"| {label} | {len(rs)} | {b['rule']}, B = {b['bound']}, R = {b['radius']:,} | **{b['ratio']:.3f}** | "
                     f"{w['ratio']:.3f} | {b['removed_per_step']:.1f} / {b['needed_per_step']:.1f} |")
    rules = ["distinct", "product", "efficiency"]
    lines += ["", "Best chain ÷ input for each way of choosing the step (any B, any R):", "",
              "| Input | " + " | ".join(rules) + " |", "|---|" + "---:|" * len(rules)]
    for label, d in runs.items():
        cells = []
        for rule in rules:
            rs = [r for r in d["runs"] if r["rule"] == rule]
            cells.append(f"{min(r['ratio'] for r in rs):.3f}" if rs else "—")
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines += ["", "*Chain size = honest adaptive code length of every δ and every exponent, plus the final number "
              "and the length. Below 1.000 means smaller than the input. Every chain was decoded and compared with "
              "the input. Random, text, xz output and archive Q: radius up to 10,000 (random also 100,000).*",
              "", "<picture><source media=\"(prefers-color-scheme: dark)\" srcset=\"../../report/figures/chain-sweep-dark.svg\">"
              "<img alt=\"Chain size divided by input size against the search radius R, one line per input. Random, "
              "text, xz output and archive Q stay between 1.2 and 1.5 for every radius; the planted number stays near 0.17.\" "
              "src=\"../../report/figures/chain-sweep-light.svg\"></picture>"]
    body = "\n".join(lines)
    fill(ROOT / "research/division-chain/README.md", "SWEEP", body)
    fill(ROOT / "report/1-record-archive.md", "CH1-SWEEP", body.replace("../../report/figures/", "figures/"))


def tournament_runs():
    out = {}
    for f in sorted((ROOT / "research/matrix-cellular/results").glob("tournament-*.json")):
        d = json.loads(f.read_text())
        out[KIND_LABEL.get(d["input"], d["input"])] = d
    return out


def tournament_table():
    runs = tournament_runs()
    if not runs:
        return
    lines = ["| Input | Blocks | Ones per block: before → best rule (median rule; pipeline B rule) | Saving of the best of 8.4 M tries (bits/block) | Price of naming it | Net bits, all blocks | Blocks that win | One rule for the file, held-out half |",
             "|---|---:|---|---:|---:|---:|---:|---:|"]
    for label, d in runs.items():
        s, h, bl = d["summary"], d["held_out"], d["blocks"]
        mean = lambda k: sum(b[k] for b in bl) / len(bl)
        lines.append(f"| {label} | {s['blocks']} | {mean('ones_before'):.1f} → **{mean('ones_after'):.1f}** "
                     f"({mean('median_rule_ones'):.1f}; {mean('pipeline_b_rule_ones'):.1f}) | {s['mean_raw_gain_bits']:.1f} | "
                     f"{s['choice_bits_per_block']:.0f} | **{s['net_saving_bits']:+.0f}** | {s['blocks_that_win']} | "
                     f"{h['test_net_saving_bits']:+.0f} |")
    planted = runs.get("planted")
    if planted:
        hit = sum(1 for b in planted["blocks"] if b["truth_rule_ones"] <= b["truth"]["seed_ones"])
        lines += ["", f"Planted blocks: the true rule takes {hit} of {len(planted['blocks'])} blocks back to a state "
                  "at least as sparse as the 6-one seed (it can only be sparser if the orbit passes a sparser state)."]
    lines += ["", "*Price of naming = 1 flag + 16 bits for the rule + 7 bits for the step count. Net = bits before − "
              "bits after over all blocks; a block that does not gain keeps its bits and pays the 1-bit flag. "
              "Held-out: the single rule that scores best on the even blocks, charged on the odd blocks "
              "(16 bits once).*",
              "", "<picture><source media=\"(prefers-color-scheme: dark)\" srcset=\"../../report/figures/tournament-dark.svg\">"
              "<img alt=\"Strip chart: bits saved per block by the best of 65,536 rules, for each input, with a line at "
              "the 24 bits it costs to name the rule and step. Planted blocks sit above the line; text, xz output, "
              "archive Q and random sit below it.\" src=\"../../report/figures/tournament-light.svg\"></picture>"]
    body = "\n".join(lines)
    fill(ROOT / "research/matrix-cellular/README.md", "TOURNAMENT", body)
    fill(ROOT / "report/1-record-archive.md", "CH1-TOURNAMENT", body.replace("../../report/figures/", "figures/"))



def pages_table():
    """Pipeline B on rendered pages: totals over the measured pages, relative to the page as is."""
    f = ROOT / "research/matrix-cellular/results/pages-manual-graphs.json"
    if not f.exists():
        return
    d = json.loads(f.read_text())
    tot = collections.OrderedDict()
    for page in d["pages"]:
        for r in page["results"]:
            a = tot.setdefault(r["stream"], {"ones": 0, "order0_bits": 0, "xz": 0, "jbig": 0})
            for k in a:
                a[k] += r[k]
    base = tot["page as is"]
    rel = lambda x, y: "—" if x == y else f"{100 * (x - y) / y:+.1f}%"
    lines = [f"| {len(d['pages'])} pages of a rendered manual (1728 × 2237 px each) | Black pixels | Order-0 cost (bytes) | xz -9e (bytes) | JBIG (bytes) |",
             "|---|---:|---:|---:|---:|"]
    for name, a in tot.items():
        lines.append(f"| {name} | {a['ones']:,} ({rel(a['ones'], base['ones'])}) | "
                     f"{a['order0_bits'] / 8:,.0f} ({rel(a['order0_bits'], base['order0_bits'])}) | "
                     f"{a['xz']:,} ({rel(a['xz'], base['xz'])}) | **{a['jbig']:,}** ({rel(a['jbig'], base['jbig'])}) |")
    lines += ["", "Order-0 cost = $\\log_2(n+1) + \\log_2\\binom{n}{m}$ for the $n$ pixels with $m$ black, plus "
              "the side information (U and V; which blocks moved and their step counts). xz compresses the stream and "
              "its side information together; for JBIG the side information is xz-compressed and added. Every "
              "transform was inverted and compared with the page. Code: "
              "[`pages.py`](../research/matrix-cellular/pages.py).",
              "", "<picture><source media=\"(prefers-color-scheme: dark)\" srcset=\"figures/page-transforms-dark.svg\">"
              "<img alt=\"Four crops of the same rendered page: as is, the rank-4 GF(2) residual (almost unchanged), "
              "the reverse automaton (fewer black pixels but letters broken into scattered dots) and scanline XOR "
              "(letter outlines only).\" src=\"figures/page-transforms-light.svg\"></picture>"]
    body = "\n".join(lines)
    fill(ROOT / "report/1-record-archive.md", "CH1-PAGES", body)
    fill(ROOT / "research/matrix-cellular/README.md", "PAGES",
         body.replace("](../research/matrix-cellular/", "](").replace("figures/page-transforms", "../../report/figures/page-transforms"))



LADDER_GROUPS = [
    ("Does work a context model already does: the gain fades toward CM3",
     [("noaa-1990-prefix", "lattice-rows-fields"), ("noaa-2020-prefix", "lattice-rows-fields"),
      ("e10m", "view-words"), ("e10m", "view-caps"), ("numerical", "lattice-joint"),
      ("affine-pairs", "pilot10-fixed"), ("nci", "lattice-rows-prefix")],
     "Splitting record fields, word codes, numeric deltas. With this CM3 profile the gain is about zero: it gets the "
     "information from the original order. With stronger settings the weather transform still gives −5% to −7% (see below)."),
    ("Changes the layout so that 2-D neighbours become neighbours in the byte stream: the gain stays",
     [("manual-graphs", "checker-bitmap-xor-tree"), ("manual-library", "checker-bitmap-xor-tree"),
      ("manual-transfer", "checker-bitmap-xor-tree"), ("manual-valgrind", "checker-bitmap-xor-tree"),
      ("covertype-prefix", "lattice-rows-field-positions")],
     "Page images: each occupied 8×8 tile is written as 8 consecutive bytes and empty 32×32 squares are skipped, "
     "so the pixel above is 1 byte back instead of 216. Ablation on the Graphviz guides (zstd, gzip, xz): the tile "
     "tree alone makes the files 30–37% smaller; XOR with the row above alone makes them 3% larger, 0.5% smaller "
     "and 11% larger; both together 32–39% smaller. The layout does the work "
     "([ablation](../research/large-scale/results/preprocessing.md))."),
    ("Helps weak compressors, hurts strong ones",
     [("e10m", "view-bwt"), ("e10m", "view-words+bwt")],
     "The Burrows–Wheeler transform sorts characters by what follows them: it does the context modelling gzip "
     "lacks, but scrambles the left-to-right order that the word and match models of PPMd and CM3 rely on."),
    ("Mixed",
     [("formula-text", "pilot11-dag"), ("luma-jake", "learned-coupled"), ("nci-row-shuffled", "lattice-rows-columns")],
     "The formula listing keeps a smaller gain with CM3 (−5.4%); the video transform helps gzip, PPMd and CM3 but "
     "hurts xz; nci with characters shuffled inside rows keeps 5–8% for every tool. Not explained by one rule."),
    ("No structure to expose: ≈ 0 for every tool",
     [("graphs-shuffled-lines", "checker-bitmap-direct-flat"), ("samba", "four-direct"),
      ("webster", "lattice-rows-select"), ("wiki-transfer", "lattice-rows-select")],
     "Controls and inputs where the transform finds nothing: it costs only its header."),
]


def ladder_groups():
    """Chapter 4: every ladder row in one of four groups, with gzip and CM3 changes from the data."""
    rows = ladder_rows()
    if not rows:
        return
    raw = {r["dataset"]: r for r in rows if r["profile"] == "raw"}
    by = {(r["dataset"], r["profile"]): r for r in rows}
    sb = {r["dataset"]: r for r in json.loads((DATA / "scoreboard.json").read_text())}

    def change(r, tool):
        a, b = r["sizes"].get(tool), raw[r["dataset"]]["sizes"].get(tool)
        return 100 * (a - b) / b if a and b else None

    lines = ["| Group | Input · transform | gzip -9 | xz -9e | CM3 (ours) |", "|---|---|---:|---:|---:|"]
    notes, seen = [], set()
    for title, members, why in LADDER_GROUPS:
        first = True
        for key in members:
            r = by.get(key)
            if not r or key[0] not in raw:
                continue
            seen.add(key)
            label = sb.get(key[0], {}).get("label", "first 10 MB of enwik8" if key[0] == "e10m" else key[0])
            cells = [change(r, t) for t in ("gzip-9", "xz-9e", "cm3-cost")]
            fmt = lambda v: "—" if v is None else f"{v:+.1f}%"
            lines.append(f"| {('**' + title + '**') if first else ''} | {label} · `{key[1]}` | "
                         + " | ".join(fmt(v) for v in cells) + " |")
            first = False
        notes.append(f"- **{title}.** {why}")
    missing = [k for k in by if k[1] != "raw" and k not in seen]
    assert not missing, f"ladder rows without a group: {missing}"
    body = "\n".join(lines) + "\n\n" + "\n".join(notes)
    fill(ROOT / "report/4-preprocessing.md", "LADDER-GROUPS", body)



def price_table():
    """Chapter 0: the price-of-choice points as a table next to the chart."""
    pts = price_points()
    if not pts:
        return
    lines = ["| Search | Input | Bits to name the choice | Bits the best choice saves | Net per choice |",
             "|---|---|---:|---:|---:|"]
    for fam, label, cost, gain in pts:
        lines.append(f"| {fam} | {label} | {cost:.1f} | {gain:.1f} | **{gain - cost:+.1f}** |")
    body = ("<picture><source media=\"(prefers-color-scheme: dark)\" srcset=\"figures/price-of-choice-dark.svg\">"
            "<img alt=\"Scatter plot, log scales: bits needed to name the choice against bits the best choice saves, "
            "for the division chain, the automaton rule tournament and the coincidence hunt. Planted inputs lie above "
            "the diagonal; every real input lies on or below it.\" src=\"figures/price-of-choice-light.svg\"></picture>"
            "\n\n" + "\n".join(lines) + "\n\n*Division chain: per step, radius 10,000, primes up to 251, cheapest "
            "step rule, honest adaptive code ([sweep](../research/division-chain/README.md#sweep)). Rule "
            "tournament: per 8×8 block, best of 65,536 rules × 128 steps; saving before naming the rule "
            "([tournament](../research/matrix-cellular/README.md#all-65536-rules)). Coincidence hunt: bits "
            "reproduced exactly from the start of 300 characters of Wikipedia ([chapter 2](2-formulas.md)).*")
    fill(ROOT / "report/0-mission-and-theory.md", "PRICE-OF-CHOICE", body)


if __name__ == "__main__":
    main()
    rerun_summary()
    ladder_tables()
    pipeline_tables()
    cm_history_table()
    price_table()
    sweep_table()
    tournament_table()
    pages_table()
    ladder_groups()
