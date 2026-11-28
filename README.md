# Lossless Compression Lab

A research notebook (November 2026). The mission: take the **Hutter Prize record archive** (an already compressed,
almost random 97 MB file) and **re-encode it shorter**, starting from a formula that describes a number
as a ratio of two repeated-digit numbers. When that hit the limits that Shannon and Kolmogorov predict, the work
turned to **preprocessing** (reversible transforms that make data more compressible for an ordinary compressor)
and finally to modelling the Wikipedia text itself with our own context-mixing compressor. Every idea was implemented, run on real data and on planted
controls, decoded byte for byte, and compared with the standard tools on the same bytes.

**[Read the report →](report/README.md)**

## Map of the research

```mermaid
flowchart TB
    M(["Mission: re-encode the Hutter-record archive<br/>(97 MB, ≈ 8 bits/byte) into fewer bytes"])
    M --> A["Pipeline A<br/>number → divisions N+δ = D·N′<br/>→ list of steps → encoding → xz/PPMd"]
    M --> B["Pipeline B<br/>bits → U·V ⊕ E over GF(2)<br/>→ reverse automaton → xz/PPMd"]
    M --> F["Formulas on the whole number<br/>or the best block: repdigit ratios,<br/>powers, sums, seeds, digits of √2…"]
    M --> P["Recognise what is inside:<br/>executable + model weights"]
    A --> RA["+107 B on 89 MB<br/>(chain = number in base 44,100)"]
    B --> RB["full rank; 0 B saved"]
    F --> RF["0 to −0.004%;<br/>planted controls found"]
    P --> RP["−73,220 B (−0.075%)"]
    RA & RB & RF --> T["Theory: a search over G candidates<br/>finds log₂G bits and costs log₂G bits;<br/>K(x) ≤ K(T(x)) + K(T⁻¹)"]
    T --> PRE["Preprocessing: make data more<br/>compressible for a given compressor"]
    T --> MOD["Better prediction of the text itself"]
    PRE --> RPRE["tables, grids, scans: −10% to −47%<br/>page images keep −45% even vs CM3<br/>field splits fade to 0 vs CM3"]
    PRE --> SPEC["Specialised models:<br/>glyphs beat DjVu 3/4; photos/video lose"]
    MOD --> CM["Context mixer CM3 on enwik8:<br/>17,811,463 B (beats paq8l)"]
    classDef fail fill:#fde2e1,stroke:#dc3c3d,color:#191919
    classDef win fill:#dbe9fb,stroke:#1b64be,color:#191919
    classDef tiny fill:#fff3d6,stroke:#c98a00,color:#191919
    class RA,RB,RF fail
    class RP tiny
    class RPRE,SPEC,CM win
```

## The short answer

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/scoreboard-real-dark.svg"><img alt="Diverging bar chart: for every real input, our best archive relative to the best standard tool. Wins: distances between real places, a scanned manual, weather and forest-cover tables, Wikipedia text, Silesia numerical data. Losses: photos and video, software updates, binaries, enwik8 with the grammar compressor, a formula listing." src="report/figures/scoreboard-real-light.svg"></picture>

*Our best archive for each **real** input, relative to the best standard tool on the same bytes (left of
"same" = smaller = better). Standard tools: gzip, bzip2, xz, Zstandard, Brotli, PPMd, plus JPEG XL / WebP /
PNG for photos, H.264 lossless / FFV1 for video, DjVu / JBIG for scanned pages. Every archive decoded byte-exact.*

| Chapter | Question | Answer |
|---|---|---|
| [0 · Mission and theory](report/0-mission-and-theory.md) | What does Shannon/Kolmogorov theory say about re-encoding an almost random file, and about preprocessing? | A near-optimal compressor's output has no structure left for a short program; a reversible transform cannot lower Kolmogorov complexity, only expose structure to a weaker compressor. |
| [1 · The record archive](report/1-record-archive.md) | Can the Hutter-record archive (≈ 8 bits/byte) be re-encoded shorter, as a chain of small divisions (number → factors → list of calculations → encoding → compression) or as matrices plus a cellular automaton (bits → U·V ⊕ E → reverse automaton → compression)? | **No.** Both pipelines are exact and both end at the original size (219 million division steps: +107 B; full-rank bit grid, reverse automaton: 0 B saved). 72 chain settings and all 65,536 automaton rules lose too. Only the executable and model weights inside it shrank: 73 kB (0.075%). |
| [2 · Formulas](report/2-formulas.md) | Can a formula, digit sequence or seed regenerate a whole file or its best block? | **No.** Planted controls are found; on real data the best formula saved 0–0.004%. A search finds as many bits by luck as it costs to name what it found. |
| [3 · Automata and factors](report/3-dynamics.md) | Does running a reversible automaton backwards expose low rank? | **Only in data built that way:** 2.6–15× smaller on planted fields, 25% to 65× *larger* on real inputs. |
| [4 · Preprocessing](report/4-preprocessing.md) | Can a reversible transform make data more compressible? | **Yes for tables and rasters** (weather records, forest-cover table, numerical grids); not for prose. Field splits fade to zero against our context mixer; page images re-laid as 8×8 tiles keep −42% to −50% even against it. |
| [5 · Specialised models](report/5-specialised.md) | Do models for one kind of data beat the usual tools? | **Sometimes:** glyph coding beats DjVu on 3 of 4 manuals; photo, video and fax models lose to JPEG XL, H.264, JBIG and DjVu. |
| [6 · Text](report/6-text.md) | How small can our own compressor make enwik8? | **17,811,463 bytes** with our context mixer CM3: better than xz, PPMd, GLZA and paq8l; 12% behind paq8px and 22% behind cmix. |

What survives: **predictive modelling** (chapter 6) and **format-aware preprocessing** (chapters 4–5). What does not:
**describing real or already-compressed data with formulas, coincidences or automata** (chapters 1–3). Planted controls show those
detectors work; the data simply does not contain what they look for.

**Why searching cannot win on real data, in one picture.** Each search below tries many candidates (division
steps, automaton rules, number generators) and keeps the best. The decoder must be told which one was kept,
about $\log_2(\text{number of candidates})$ bits. Planted data, built by the rule being searched for, lands above
the diagonal; every real input lands 2–9 bits below it ([chapter 0](report/0-mission-and-theory.md#2-kolmogorov-complexity-the-shortest-program)).

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/price-of-choice-dark.svg"><img alt="Scatter plot on log scales: bits needed to name the chosen candidate against bits it saves, for the division chain, the automaton rule tournament and the coincidence hunt. Planted inputs sit above the diagonal; text, xz output, the archive's number Q and random bytes sit 2 to 9 bits below it." src="report/figures/price-of-choice-light.svg" width="520"></picture>

## Repository map

| Folder | Contents |
|---|---|
| [`report/`](report/README.md) | The written report: chapters, [methods](report/methods.md), [glossary](report/glossary.md), [every idea tried](report/ideas.md), figures and the scripts that draw them. |
| [`research/`](research/README.md) | One folder per method: source code, a short page (question, method, result, how to run), and its measurements. |
| [`research/large-scale/`](research/large-scale/README.md) | The benchmark runner (≥ 20 MiB inputs, separate decoder, byte comparison), all receipts and result tables. |
| [`experiments/`](experiments) | The sixteen original thesis experiments as small, tested codecs ([suite runner](suite.py)). |
| [`studies/`](studies) | Three experiments that combine several of the sixteen. |
| [`fixtures/`](fixtures/README.md) | Small frozen inputs for the test suites. |

## Run it

Linux, Python 3.10+, NumPy, a C/C++20 compiler, GMP, and the zstd/xz/bzip2/brotli/7z command-line tools.

```sh
python3 suite.py test                         # 16 codecs: round trips, empty and tiny inputs (about 1 minute)
make -C research -j4 && make -C research lab  # native code
python3 research/test.py                      # research codecs
```

Reproduce the measurements (each writes into a fresh folder under `runs/`):

```sh
python3 research/large-scale/datasets.py ../corpus runs/large/raw          # prepare the 20+ MiB inputs
python3 research/large-scale/rerun_all.py runs/rerun                        # replay every receipt, compare archives
python3 research/large-scale/baseline_panel.py runs/large/raw runs/panel.jsonl  # standard tools on every input
python3 research/large-scale/paired_panel.py runs/large/raw runs/paired.jsonl # our transforms → the same panel
CORPUS=../corpus bash research/lab-reruns.sh runs/lab                       # coincidence hunt, CM history, ...
CORPUS=../corpus bash research/lab-reruns-2.sh runs/lab                     # shape search, stride scans
python3 report/build_scoreboard.py && python3 report/make_figures.py        # tables and charts
python3 report/project_pages.py && python3 report/check_links.py            # project pages, link check
```

`CORPUS` must contain `enwik8/enwik8`, `silesia/*` and `canterbury/*` (public downloads; see
[inputs](research/large-scale/README.md#inputs) for every file's source and SHA-256). The record-archive inputs
of [chapter 1](report/1-record-archive.md) (Q, Neif) are derived from published Hutter Prize archives, which are
not redistributed here; the page says how each is built.

## Status of the numbers

Every number in the report is labelled **re-verified** (rerun for this report on November 28–29, 2026, with a
byte-for-byte round trip), **carried over** (verified earlier in the project; original log kept), or
**published** (third-party, with a link). See [methods](report/methods.md#labels-on-every-number).
All 769 published benchmark archives (every input except enwik9) were rebuilt from scratch and are byte-identical
to the published ones ([rerun summary](report/data/rerun-summary.md)).
