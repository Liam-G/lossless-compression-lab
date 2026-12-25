"""Rewrite every project page (research/*, experiments/*, studies/*) into one short, fixed layout.

    # Title
    > Verdict (computed from the receipts and the baseline panel) · chapter link
    ## Question
    ## How it works          (diagram + format notes)
    ## Results               (one compact table: input, kind, ours, best standard tool, difference)
    <details> all profiles, timings and entropy tables (the generated block kept by project_readmes.py)
    ## Small-scale results   (the original fixture results, if any)
    ## Run it
    <details> provenance (where the code came from)

The script is idempotent: it reads the sections of the current page (old or new layout) and rebuilds it.
    python3 report/project_pages.py [--check]
"""

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research/large-scale"))
sys.path.insert(0, str(ROOT / "report"))
from report import experiment_pages  # noqa: E402
from build_scoreboard import INPUTS, NICE, STANDARD  # noqa: E402
import sanitize
import schemas  # noqa: E402

START = "<!-- BEGIN generated project measurements -->"
END = "<!-- END generated project measurements -->"
CHAPTER = {1: "1-record-archive.md", 2: "2-formulas.md", 3: "3-dynamics.md", 4: "4-preprocessing.md",
           5: "5-specialised.md", 6: "6-text.md"}
KIND = {"real": "real", "derived": "derived from real", "self": "self-generated", "planted": "planted",
        "control": "control"}
# Which chapter tells each project's story (by folder name).
HOME = {
    "01": 2, "02": 2, "03": 2, "04": 2, "05": 2, "06": 3, "07": 3, "08": 3, "09": 3, "10": 2, "11": 2, "12": 5,
    "13": 4, "14": 5, "15": 5, "16": 5, "formula-factor-grammar": 2, "automaton-factor-residual": 3,
    "reference-formula-intervals": 5, "factor-trees": 2, "repdigit-trees": 2, "shared-factor-forest": 2,
    "carry-trees": 2, "prime-index-trees": 2, "integer-formulas": 2, "generator-sums": 2,
    "repdigit-census": 2, "portable-arithmetic": 1, "repdigit-intervals": 2, "quartic-trees": 2,
    "hierarchical-gf2": 3, "tensor-orbits": 3, "checkerboard-orbits": 3, "modular-kronecker": 3,
    "four-dimensional-factors": 3, "learned-cellular-rules": 3, "lattice-prediction": 4,
    "distance-geometry": 5, "shape-context": 5, "glyph-residuals": 5, "text-views": 4, "wiki-structures": 6,
    "arithmetic-references": 1, "reversible-wavelets": 5, "motion-residuals": 5, "context-mixer": 6,
    "statico": 6,
}


def sections(text):
    """Split a page into title, and {heading: body} for '## ' headings (### stay inside)."""
    lines = text.split("\n")
    title = lines[0]
    out, cur, buf = {}, None, []
    for line in lines[1:]:
        if line.startswith("## "):
            if cur is not None:
                out[cur] = "\n".join(buf).strip("\n")
            cur, buf = line[3:].strip(), []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        out[cur] = "\n".join(buf).strip("\n")
    return title, out


def sub(body, heading):
    """Split '### heading' out of a section body -> (rest, sub_body)."""
    m = re.search(rf"^### {re.escape(heading)}\n(.*?)(?=^### |\Z)", body, flags=re.S | re.M)
    if not m:
        return body, ""
    return (body[:m.start()] + body[m.end():]).strip("\n"), m.group(1).strip("\n")


def jsonl(path):
    return [json.loads(x) for x in path.open()] if path.exists() else []


def tables():
    receipts = jsonl(ROOT / "research/large-scale/results/archives.jsonl")
    panel = jsonl(ROOT / "report/data/baseline-panel.jsonl")
    std = {}
    for r in receipts:
        if r["codec"] in STANDARD:
            d = std.setdefault(r["dataset"], {})
            d[NICE[r["codec"]]] = min(r["archive_plus_reference_bytes"], d.get(NICE[r["codec"]], 1 << 62))
    for r in panel:
        if r["verified"]:
            d = std.setdefault(r["dataset"], {})
            d[NICE[r["tool"]]] = min(r["archive_bytes"], d.get(NICE[r["tool"]], 1 << 62))
    return receipts, std


def result_rows(folder, groups, receipts, std):
    rows = {}
    for r in receipts:
        if groups.get(r["codec"].partition("-")[0]) != folder:
            continue
        d, size = r["dataset"], r["archive_plus_reference_bytes"]
        if d not in rows or size < rows[d][0]:
            rows[d] = (size, r["codec"], r["input_bytes"])
    n_of = {r["dataset"]: r["input_bytes"] for r in receipts}
    piped, pair, helps = {}, {}, {}

    def offer(d, size, raw, profile, tool):
        """Keep one 'transform, then tool' result per input (the smallest that beats its tool alone, else the smallest),
        and credit it only if it beats the tool alone."""
        if d not in pair or (size >= raw, size) < (pair[d][0] >= pair[d][1], pair[d][0]):
            pair[d] = (size, raw, profile, tool)
        if size < raw and (d not in piped or size < piped[d][0]):
            piped[d] = (size, f"{profile} → {tool}")

    for r in jsonl(ROOT / "research/large-scale/results/preprocessing.jsonl"):
        if groups.get(r["profile"].partition("-")[0]) != folder or not r.get("verified", True):
            continue
        for backend, b in r["backends"].items():
            offer(r["dataset"], b["prepared"]["bytes"], b["raw"]["bytes"], r["profile"], backend.replace("-", " -"))
            mark = helps.setdefault(r["dataset"], {})
            mark[backend] = mark.get(backend, False) or b["prepared"]["bytes"] < 0.999 * b["raw"]["bytes"]
    panel_raw = {(r["dataset"], r["tool"]): r["archive_bytes"]
                 for r in jsonl(ROOT / "report/data/baseline-panel.jsonl") if r["verified"]}
    for r in jsonl(ROOT / "report/data/paired-panel.jsonl"):
        if groups.get(r["profile"].partition("-")[0]) != folder or not r["verified"]:
            continue
        base = panel_raw.get((r["dataset"], r["tool"]))
        if base:
            offer(r["dataset"], r["archive_bytes"], base, r["profile"], NICE[r["tool"]])
    out = []
    for d in set(rows) | set(piped):
        size, codec, n = rows.get(d, (None, None, n_of.get(d)))
        psize, pcodec = piped.get(d, (None, None))
        same = pair.get(d)
        kind = INPUTS.get(d, ("other", d, 0))[0]
        label = INPUTS.get(d, (None, d, 0))[1]
        best = min(std.get(d, {}).items(), key=lambda kv: kv[1]) if std.get(d) else (None, None)
        top = min(x for x in (size, psize) if x)
        out.append(dict(dataset=d, label=label, kind=kind, n=n, standalone=size, standalone_codec=codec,
                        piped=psize, piped_codec=pcodec, pair=same, helps=helps.get(d, {}), ours=top, codec=codec if top == size else pcodec,
                        best=best[0], best_bytes=best[1]))
    order = {"real": 0, "derived": 1, "self": 2, "planted": 3, "control": 4, "other": 5}
    out.sort(key=lambda r: (order[r["kind"]], r["dataset"]))
    return out


def diff(r):
    if not r["best_bytes"]:
        return "—"
    p = (r["ours"] / r["best_bytes"] - 1) * 100
    if r["ours"] / r["best_bytes"] < 0.01:
        return f"**{r['best_bytes'] / r['ours']:,.0f}× smaller**"
    if r["ours"] / r["best_bytes"] >= 2:
        return f"{r['ours'] / r['best_bytes']:.1f}× larger"
    if abs(p) < 0.1:
        return f"{p:+.4f}%".replace("-", "−")
    return f"**{p:+.1f}%**".replace("-", "−") if p < 0 else f"{p:+.1f}%"


def verdict(rows):
    def best(kinds):
        c = [r for r in rows if r["kind"] in kinds and r["best_bytes"]]
        c = [r for r in c if r["dataset"] != "manual-valgrind"] or c    # its dot pattern flatters every comparison with DjVu
        return min(c, key=lambda r: r["ours"] / r["best_bytes"]) if c else None

    real, planted = best({"real", "derived"}), best({"planted"})
    say = lambda r: f"{r['label']}, {diff(r).replace('**', '')} vs {r['best']}"  # noqa: E731
    if real and real["ours"] < real["best_bytes"] * 0.995:
        head = "wins on real data" if real["kind"] == "real" else "wins on data derived from real data"
        text = f"**Verdict: {head}.** Best: {say(real)}."
    elif real and real["ours"] <= real["best_bytes"] * 1.005:
        text = f"**Verdict: no meaningful gain on real data.** Best real input: {say(real)}."
    elif real:
        head = "detector only" if planted and planted["ours"] < planted["best_bytes"] else "loses on real data"
        text = f"**Verdict: {head}.** Best real input: {say(real)}."
    elif rows and rows[0]["kind"] == "self":
        text = "**Verdict: self-generated data only.** The input is the output of our own program."
    else:
        text = "**Verdict: planted data only.**"
    if planted:
        text += f" Planted control: {say(planted)}."
    return text


# Results that live outside the 20 MiB benchmark (smaller standard files or the full enwik8 runs).
EXTRA = {
    "checkerboard-orbits": "The Valgrind pages have a dot pattern that DjVu packs badly; on the three other manuals the tiles are 3.1× to 3.8× "
                           "larger than DjVu ([dots](../context-mixer/README.md#the-dot-pattern)).",
    "glyph-residuals": "**Correction, December 1, 2026:** the −52.4% on Valgrind is mostly a dot pattern in grey boxes, which DjVu packs badly. "
                       "With the dots erased the same pages give −4.2% and 40 Ghostscript pages −6.9% (rendered in grey: −6.5% and +3.3%); a synthetic noisy scan gives +25% "
                       "([measurements](../context-mixer/README.md#the-dot-pattern)).",
    "shape-context": "On the complete Canterbury fax file `ptt5` (513,216 B): **28,037 B**, better than CCITT "
                     "Group 4 (32,344) and xz -9e (39,868) but worse than JBIG (25,917) and lossless DjVu (22,490); "
                     "cmix, published: 21,883. Our context mixer told the pixels: "
                     "[22,001](../context-mixer/README.md#pixels-in-the-model-instead-of-tiles).",
    "context-mixer": "On the full enwik8 (100 MB): **17,752,803 B** with column contexts (17,811,463 without), better "
                     "than paq8l -8 (17,916,450, published) and xz (24,703,772); see [chapter 6](../../report/6-text.md).",
    "statico": "On the full enwik8: 26,346,968 B; with GLZA-style rule choice 23,774,125 B "
               "([grammar probes](../grammar-probes/README.md)).",
    "repdigit-census": "Counting every number below 2²⁸ under a decodable price: 974 of 268 million get any "
                         "shorter description and none by 16 bits ([counts](counts)).",
}


def same_tool(pair):
    """'raw → transformed (change)' for one standard tool, or a dash if the transform was never piped into one."""
    if not pair:
        return "—"
    size, raw, profile, tool = pair
    p = (size / raw - 1) * 100
    change = f"**{-p:.1f}% smaller**" if size < raw else f"{p:.1f}% larger"
    if abs(p) < 0.05:
        change = f"{abs(size - raw):,} bytes {'smaller' if size < raw else 'larger'}" if size != raw else "same size"
    if size >= 2 * raw:
        change = f"{size / raw:.1f}× larger"
    return f"{raw:,} → {size:,} ({change}; {tool}, `{profile}`)"


def results_table(rows):
    lines = ["| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for r in rows:
        best = f"{r['best_bytes']:,} ({r['best']})" if r["best_bytes"] else "—"
        alone = f"{r['standalone']:,} (`{r['standalone_codec']}`)" if r["standalone"] else "—"
        piped = same_tool(r.get("pair"))
        lines.append(f"| {r['label']} | {KIND.get(r['kind'], r['kind'])} | {r['n']:,} | {alone} | {piped} | "
                     f"{best} | {diff(r)} |")
    return "\n".join(lines)


LADDER_TOOLS = [("gzip-9", "gzip"), ("bzip2-9", "bzip2"), ("xz-9e", "xz"), ("ppmd-o10", "PPMd"), ("cm3-cost", "CM3")]


def ladder_family(profile):
    return profile.split("-")[0]


def entropy_table(folder, groups):
    rows = jsonl(ROOT / "report/data/ladder.jsonl")
    mine = [r for r in rows if r["profile"] not in ("raw",) and not r["profile"].startswith("view-")
            and groups.get(ladder_family(r["profile"])) == folder]
    if not mine:
        return ("*Not applicable or not yet measured: this method writes its own archive rather than a reshaped "
                "stream for another compressor, or the entropy run has not reached it yet.*")
    raw = {r["dataset"]: r for r in rows if r["profile"] == "raw"}
    head = ("| Input | Stream | H₀ | H₁ | H₂ | adaptive order-2 | " + " | ".join(n for _, n in LADDER_TOOLS) + " |")
    out = [head, "|" + "---|" * 2 + "---:|" * (4 + len(LADDER_TOOLS))]
    for r in sorted(mine, key=lambda r: (r["dataset"], r["profile"])):
        for label, row in (("original", raw.get(r["dataset"])), (f"`{r['profile']}`", r)):
            if row is None:
                continue
            h, kt, sz = row["h"], row["kt"], row["sizes"]
            cells = [f"{x:.3f}" for x in h[:3]] + [f"{kt[2]:.3f}"]
            cells += [f"{sz[t]:,}" if sz.get(t) else "—" for t, _ in LADDER_TOOLS]
            name = INPUTS.get(r["dataset"], (None, r["dataset"]))[1]
            out.append(f"| {name} | {label} | " + " | ".join(cells) + " |")
    out += ["", "*Entropies in bits per **original** byte (H: plug-in, optimistic; adaptive: what a decoder that learns "
            "as it goes really pays). Sizes in bytes: gzip -9, bzip2 -9, xz -9e, PPMd order 10 (round-trip checked) "
            "and CM3 (our context mixer, cost only). A transform makes data more compressible for a tool when the "
            "second row is smaller than the first. Measured November 2026 with "
            "[`entropy_ladder.py`](../../research/large-scale/entropy_ladder.py).*"]
    return "\n".join(out)


GENERATED = {"Question", "Question and prior work", "Provenance", "How it works", "Variants and format", "Run it",
             "Run the experiment", "Small-scale results", "Inputs and measurement", "Results", "Large-file benchmark",
             "Results on 20 MiB inputs", "The formula", "Worked example", "Example with real data",
             "Entropy before and after", "Why it won or lost (theory)"}


def build(folder, groups, receipts, std):
    path = folder / "README.md"
    text = path.read_text()
    title, s = sections(text)
    key = folder.name[:2] if folder.parent.name == "experiments" else folder.name
    chapter = HOME[key]
    # --- pull pieces from either layout ---
    question = s.get("Question") or s.get("Question and prior work", "")
    question, provenance = sub(question, "Source files and compatibility")
    provenance = s.get("Provenance", provenance)
    provenance = re.sub(r"^<details><summary>.*?</summary>\n\n|\n\n</details>$", "", provenance.strip(), flags=re.S)
    how = s.get("How it works")
    if how is None:
        variants, diagram = sub(s.get("Variants and format", ""), "Method diagram")
        how = (diagram + "\n\n" + variants).strip()
    plain = json.loads((ROOT / "report/data/plain.json").read_text()).get(key)
    if plain:
        tech = re.search(r"<details><summary>Technical details</summary>\n\n(.*?)\n\n</details>", how, flags=re.S)
        diagram = re.search(r"```mermaid\n.*?```|<picture>.*?</picture>", how, flags=re.S)
        diagram = diagram.group(0) if diagram else ""
        old, diagram = diagram, schemas.show(schemas.PAGE[key], "../../report/figures") if key in schemas.PAGE else diagram
        if tech:
            technical = tech.group(1)
        else:
            rest = how.replace(old, "").strip()
            technical = (question.strip() + "\n\n" + rest).strip()
        question = plain[0]
        how = "\n\n".join(x for x in (diagram, plain[1], "<details><summary>Technical details</summary>\n\n"
                                          + technical + "\n\n</details>") if x)
    run = s.get("Run it") or s.get("Run the experiment", "")
    small = s.get("Small-scale results")
    if small is None:
        small = (s.get("Inputs and measurement", "") + "\n\n" + s.get("Results", "")).strip()
    bench = s.get("Large-file benchmark", "") or s.get("Results on 20 MiB inputs", "")
    block = bench[bench.find(START):bench.find(END) + len(END)] if START in bench else ""
    rows = result_rows(folder, groups, receipts, std)
    rel = "../../report/" if folder.parent.name in ("research", "experiments", "studies") else "../report/"
    extra = f"\n>\n> {EXTRA[key]}" if key in EXTRA else ""
    nav = (f"> {verdict(rows)}{extra}\n>\n> Part of [chapter {chapter}]({rel}{CHAPTER[chapter]}) of the "
           f"[report]({rel}README.md). Terms: [glossary]({rel}glossary.md).")
    ex = json.loads((ROOT / "report/data/explain.json").read_text()).get(key, {})
    parts = [title, "", nav, "", "## Question", "", question.strip(), "", "## How it works", "", how.strip(), ""]
    if ex.get("formula"):
        parts += ["## The formula", "", ex["formula"], ""]
    if ex.get("toy"):
        parts += ["## Worked example", "", ex["toy"], ""]
    exfile = ROOT / "report/data/examples" / f"{key}.md"
    if exfile.exists():
        parts += ["## Example with real data", "", exfile.read_text().strip(), ""]
    entropy = entropy_table(folder, groups)
    parts += [
             *(["## Entropy before and after", "", entropy, ""] if not entropy.startswith("*Not applicable") else []),
             "## Results on 20 MiB inputs", "",
             "Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* "
             "compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without "
             "any compressor at its end) with the same tool and settings; shown is the smallest result where the "
             "transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, "
             "xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. "
             "*Difference* compares it with our archive, or with the transform followed by a tool where that beats the "
             "same tool alone; negative = ours is smaller.", "", results_table(rows), ""]
    if block:
        figs = re.findall(r"^!\[[^\]]*\]\(figures/[^)]+\.svg\)$", block, flags=re.M)
        if figs:
            parts += ["### Charts", "", "*Left chart: every measured profile on every input, as a percentage of the raw "
                      "size (lower is better; standard tools below the line). Other charts: entropy before and after "
                      "the transform and the change in size with gzip, Zstandard and xz.*", ""]
            for f in figs:
                parts += [f, ""]
        parts += ["<details><summary>All profiles, timings and entropy tables</summary>", "", block, "",
                  "</details>", ""]
    if ex.get("why"):
        parts += ["## Why it won or lost (theory)", "", ex["why"], ""]
    if small:
        parts += ["## Small-scale results", "", small.strip(), ""]
    for name, body in s.items():                        # hand-written sections stay, in their order
        if name not in GENERATED:
            parts += [f"## {name}", "", body.strip(), ""]
    parts += ["## Run it", "", run.strip(), ""]
    new = "\n".join(parts).rstrip() + "\n"
    new = sanitize.clean(new)
    new = new.replace("[Method diagram](#method-diagram) · [Charts and benchmark tables](#large-file-benchmark)\n", "")
    return path, text, new


LAB_PORTS = {  # projects recovered from the lab notebooks; their pages are written by hand
    "division-chain": 1, "matrix-cellular": 1, "data-portraits": 1, "recompression": 4, "formula-columns": 4, "formula-search": 4, "shared-factors": 4, "recurrences": 4, "hints": 4,
    "coincidence-hunt": 2, "rules-vs-noise": 2, "block-programs": 2, "transform-controls": 4,
    "stride-scan": 4, "reshape-tournament": 4, "article-order": 4, "grammar-probes": 6, "bwt-lab": 6,
    "puzzle-moves": 4,
}
TITLES = {1: "1 · The record archive", 2: "2 · Formulas, numbers and coincidences", 3: "3 · Automata and matrix factors",
          4: "4 · Preprocessing: making data more compressible", 5: "5 · Specialised models", 6: "6 · Text compressors"}


# Why a losing method has no "transform, then standard tool" pair (folder -> reason).
NO_PAIR = {
    "statico": "its range coder is the method; there is no other output to hand to a tool",
    "shape-context": "it range-codes every input bit; its only other output is the input",
    "prime-index-trees": "everything it writes is range-coded",
    "factor-trees": "its factor descriptions are range-coded inside the archive",
    "14-sparse-residuals": "its best profile range-codes some blocks itself",
    "arithmetic-references": "it codes a file against a reference file the tool alone never sees",
    "12-relative-patches": "it codes a file against a reference file the tool alone never sees",
    "reference-formula-intervals": "it codes a file against a reference file the tool alone never sees",
    "portable-arithmetic": "a self-extracting zip around an already-compressed archive; not adapted",
    "formula-factor-grammar": "planted inputs only",
    "06-reversible-automata": "planted inputs only",
    "repdigit-census": "self-generated inputs only",
}


def preprocessor_table():
    """Every method whose verdict is not a win: the same standard tool on the raw input and on the method's output."""
    groups = experiment_pages()
    receipts, std = tables()
    lines = ["## Losing methods used as a preprocessor", "",
             "Could a method that loses on its own still help an everyday compressor? Each row compresses the raw "
             "input with a standard tool (gzip -6, zstd -3 and xz -6 always; gzip -9, bzip2, xz -9e, zstd -19, brotli and "
             "PPMd for some inputs), and then this method's output (its archive with any compressor at its end removed) "
             "with the same tool and settings. Shown is the smallest result where the method helps (bold), or else the "
             "smallest result; *Helps* says whether any measured profile of the method made gzip -6, zstd -3 or xz -6 "
             "at least 0.1% smaller on that input. Both paths were decoded and compared byte for byte. Real inputs only; "
             "[all pairs](large-scale/results/preprocessing.md).", "",
             "| Project | Input | Same tool: raw → method first | Helps gzip / zstd / xz | Best standard tool on raw |",
             "|---|---|---:|:---:|---:|"]
    missing = []
    for folder in sorted(set(groups.values())):
        page = folder / "README.md"
        head = re.search(r"^> \*\*Verdict: ([^*]*)\*\*", page.read_text(), flags=re.M) if page.exists() else None
        if not head or head.group(1).startswith("wins"):
            continue
        title = page.read_text().split("\n", 1)[0].lstrip("# ").strip()
        rel = folder.relative_to(ROOT / "research") if folder.parent.name == "research" else Path("..") / folder.relative_to(ROOT)
        rows = [r for r in result_rows(folder, groups, receipts, std) if r["kind"] in ("real", "derived") and r["pair"]]
        if not rows:
            missing.append(f"[{title}]({rel}/README.md)" + (f" ({NO_PAIR[folder.name]})" if folder.name in NO_PAIR else ""))
            continue
        for r in rows:
            best = f"{r['best_bytes']:,} ({r['best']})" if r["best_bytes"] else "—"
            marks = " / ".join({True: "yes", False: "no"}.get(r["helps"].get(k), "—") for k in ("gzip-6", "zstd-3", "xz-6"))
            lines.append(f"| [{title}]({rel}/README.md) | {r['label']} | {same_tool(r['pair'])} | {marks} | {best} |")
    if missing:
        lines += ["", "Not measured this way: " + "; ".join(missing) + "."]
    lines += ["", "The hand-written pages [matrices and cellular automata](matrix-cellular/README.md) and "
              "[division chain](division-chain/README.md) make the same comparison on their own samples."]
    return lines + [""]


def index_text():
    """research/README.md: every project, grouped by report chapter, with its verdict line."""
    groups = experiment_pages()
    entries = {c: [] for c in TITLES}
    folders = sorted(set(groups.values())) + [ROOT / "research" / n for n in LAB_PORTS]
    for folder in folders:
        page = folder / "README.md"
        if not page.exists():
            continue
        text = page.read_text()
        title = text.split("\n", 1)[0].lstrip("# ").strip()
        m = re.search(r"^> \*\*Verdict[^*]*\*\*(.*?)(?=\n>\s*\n|\n\n)", text, flags=re.M | re.S)
        head = re.search(r"^> \*\*(Verdict[^*]*)\*\*", text, flags=re.M)
        verdict = (head.group(1).replace("Verdict: ", "").rstrip(".") if head else "")
        key = folder.name[:2] if folder.parent.name == "experiments" else folder.name
        chapter = LAB_PORTS.get(folder.name) or HOME.get(key)
        rel = folder.relative_to(ROOT / "research") if folder.parent.name == "research" else Path("..") / folder.relative_to(ROOT)
        detail = re.sub(r"\s*\n>\s*", " ", m.group(1)).strip().replace("|", "\\|") if m else ""
        entries[chapter].append(f"| [{title}]({rel}/README.md) | {verdict} | {detail} |")
    out = ["# Research projects", "",
           "Every method in this repository, grouped by the [report](../report/README.md) chapter that discusses it. "
           "Each folder holds the code, a one-page description (verdict, question, method, results, how to run) "
           "and its measurements. Numbered experiments live in [`experiments/`](../experiments) and combined "
           "studies in [`studies/`](../studies).", ""]
    for c, title in TITLES.items():
        out += [f"## {title}", "", "| Project | Verdict | Evidence |", "|---|---|---|", *sorted(entries[c]), ""]
    out += preprocessor_table()
    out += ["## Build", "", "```sh", "make -C research -j4        # native code used by the benchmark",
            "make -C research lab         # tools of the recovered lab experiments",
            "python3 research/test.py     # tests", "```", "",
            "Measurements and how to repeat them: [benchmark runner](large-scale/README.md) · "
            "[methods](../report/methods.md).", ""]
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    groups = experiment_pages()
    receipts, std = tables()
    changed = []
    for folder in sorted(set(groups.values())):
        path, old, new = build(folder, groups, receipts, std)
        if new != old:
            changed.append(path)
            if not a.check:
                path.write_text(new)
    index = ROOT / "research/README.md"
    if index.read_text() != index_text():
        changed.append(index)
        if not a.check:
            index.write_text(index_text())
    print(("outdated: " if a.check else "rewrote: ") + str(len(changed)) + " pages")
    if a.check and changed:
        sys.exit(1)


if __name__ == "__main__":
    main()
