# Lossless Compression Lab

A research notebook (November 2026). The mission: take the **Hutter Prize record archive** (an already compressed,
almost random 97 MB file) and **re-encode it shorter**, starting from a formula that describes a number
as a ratio of two repeated-digit numbers. When that hit the limits that Shannon and Kolmogorov predict, the work
turned to **preprocessing** (reversible transforms that make data more compressible for an ordinary compressor)
and finally to modelling the Wikipedia text itself with our own context-mixing compressor. Every idea was implemented, run on real data and on planted
controls, decoded byte for byte, and compared with the standard tools on the same bytes.

**[Read the report →](report/README.md)**

## The central idea: make data bigger to make it more compressible

The heart of this research is **not** to find the shortest mathematical description of a file directly. It is to
**temporarily increase the size of the data in order to make it more compressible**: a reversible transform
rewrites the bytes in a longer but more structured form, and an ordinary entropy coder then compresses that
form better than the original.

```mermaid
flowchart LR
    A["<b>100 bits</b><br/>original data,<br/>apparently incompressible"] -->|"reversible<br/>mathematical<br/>transformation"| B["<b>150 bits</b><br/>longer, but more<br/>structured"]
    B -->|"entropy<br/>coding"| C["<b>80 bits</b><br/>final compressed<br/>representation"]
```

*The 100 → 150 → 80 example is hypothetical (a 20% reduction), to show the shape of the idea.*

The goal is to maximise the **compressibility** of the representation, not to minimise its length: to expose
hidden patterns, correlations and statistical regularities that a compressor's model cannot see in the original
order. This is known as **reversible preprocessing** or **transform-based compression**, an established
research area (the Burrows–Wheeler transform, PNG's row filters and column stores are classic examples). The open
question this project explores is whether **alternative mathematical representations** (numbers, factors,
matrices, automata, formulas) can reveal structure that conventional compressors fail to detect, **particularly
in already compressed data**.

It does not violate Shannon's theory: the transform $T$ keeps all the information, it only makes it easier for one
particular model to exploit. Everything needed to undo it counts in the final size:

$$
\underbrace{L(T^{-1})}_{\text{how to undo it}} \;+\; \underbrace{|C(T(x))|}_{\text{the longer form, compressed}} \;<\; \underbrace{|C(x)|}_{\text{the original, compressed}}
$$

and data that is truly incompressible (random, or the output of a near-optimal compressor) cannot be compressed
further by any transform.

**What the measurements say** (every stream decoded back byte for byte):

| Data | Transform | Size of the longer form | Compressed: change against the same compressor on the original |
|---|---|---:|---|
| **gzip file of Wikipedia text** (≈ 8 bits/byte) | expand it back to the text + a 1-byte recipe that rebuilds the gzip file exactly | **+171%** | **PPMd −38%** ([recompression](research/recompression/README.md)) |
| xz / bzip2 / zstd file of the same text | the same | +240% to +270% | PPMd −17% to −22%; xz on an xz file: ±0 |
| **The official `enwik8.zip`** (36.4 MB) | expand it to *enwik8* + a 148-byte recipe that rebuilds the zip exactly | **+174%** | **xz −32%, PPMd −43%** ([recompression](research/recompression/README.md#inside-real-files)) |
| A 51 MB tar of Mozilla binaries (contains JAR files) | expand all 2,310 deflate streams + recipes | +13% | xz −11%, PPMd −11% |
| Forest-cover table | fields re-laid by position | +0.2% | xz −30%, **our strongest compressor CM3 −26%** |
| Forest-cover and weather, [schema found automatically](research/lattice-prediction/README.md#automatic-schema) | one lane per field (and position) | < +0.1% | xz **−41% to −54%**, PPMd −18% to −43% |
| Weather records (1990, 2020) | each field to its own stream | +0.01% | xz −45% to −49%, PPMd −18% to −20%, CM3 0 to +1% (−5% to −7% with stronger CM3 settings) |
| The same three tables | *no transform:* CM3 is told the field and the row above | 0 | CM3 **−16% to −19%** (weather), **−43%** (forest-cover; best layout −37%) ([column contexts](research/context-mixer/README.md#columns-in-the-model-instead-of-a-table-transform)) |
| Wikipedia text | capital-letter flags, then BWT | +3.4% | xz −3.2% |
| Wikipedia text | bytes written in base 2, 3 or 4 | +300% to +700% | xz +3% to +12%, zstd +14% to +27% |
| Random bytes and xz output | 2,064 reversible transforms, the 89 most promising measured | — | the best is the one that changes nothing: +2 bytes |
| The record archive (89 MB) | division chain (pipeline A); reverse automaton (pipeline B) | longer | +107 bytes; 0 bytes saved |

### Does the idea hold up? A critical reading of the results

1. **The enlargement is allowed, not the cause.** In every win above, the gain comes from what the longer form
   *exposes*: the original text inside a gzip file, a table's columns, the row above a pixel. Size added without
   exposing anything (base 2/3/4: 4–8× longer) always lost. The right target is the one in the formula,
   $L(T^{-1}) + |C(T(x))|$; the length of $T(x)$ itself does not matter.
2. **On already-compressed data it works under one condition.** Expanding a gzip, bzip2, xz or zstd file and
   recompressing it with PPMd saves 17–42%, because "compressed" only means "random for the model that made
   it". The new compressor must model the content better than the original one did: xz on an xz file gains
   nothing, and xz on a bzip2 file of Dickens loses 1%.
3. **That condition is why the mission is so hard.** The record archive was made by the strongest Wikipedia model
   there is. Expanding it gives back enwik9, and our best model (CM3) is 21% larger than cmix on enwik8: this
   route makes the archive about 21% *larger*. Re-encoding its bytes directly (pipelines A and B, formulas,
   automata) found nothing, as the counting argument predicts for the output of a near-optimal model. The only
   real saving, 73 kB, came from the parts the record compressor did *not* model: its own executable and stored
   weights.
4. **Not every chapter tests this idea.** The two pipelines (chapter 1), the automata (chapter 3), the
   preprocessing (chapter 4) and recompression test it directly. The formula and coincidence searches
   (chapter 2) test the opposite idea: find the *shortest* description. They fail for a related reason, the price
   of naming the choice.
5. **How good are the results?** On the mission: no gain beyond 0.075%. On ordinary data: real and large wins
   against the strongest compressor we have (tables −37% by layout and −43% by telling the model the columns, rendered books −42% to −50%), and the standard
   recompression win on files made by weaker compressors. On text: our compressor reaches 17.8 MB on enwik8,
   better than xz and PPMd, 21% behind cmix.

**How it could be made better.**
- *Extend recompression beyond ZIP.* [Done for ZIP and JAR](research/recompression/README.md#inside-real-files),
  nested ones included. PNG and PDF use deflate too, and encoders unlike classic zlib need their own predictor.
- *Move the winning layouts into the model.* A context mixer with "same column in the previous record" and
  "pixel above" contexts would capture the table and page gains without a transform. This is how paq8px-class
  compressors beat transforms.
- *Choose the transform per block by real code length*, paying $\log_2$ (number of choices) per block, so a file
  can mix layouts.

Chapters [0](report/0-mission-and-theory.md#4-preprocessing-making-data-more-compressible) (theory),
[1](report/1-record-archive.md) (the record archive) and [4](report/4-preprocessing.md) (preprocessing) give the
details.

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
    PRE --> RPRE["tables, grids, page images: −10% to −47%<br/>page images keep −45% even vs CM3<br/>field splits fade to 0 vs CM3"]
    PRE --> SPEC["Specialised models:<br/>glyphs beat DjVu 3/4; photos/video lose"]
    MOD --> CM["Context mixer CM3 on enwik8:<br/>17,752,803 B (beats paq8l)"]
    classDef fail fill:#fde2e1,stroke:#dc3c3d,color:#191919
    classDef win fill:#dbe9fb,stroke:#1b64be,color:#191919
    classDef tiny fill:#fff3d6,stroke:#c98a00,color:#191919
    class RA,RB,RF fail
    class RP tiny
    class RPRE,SPEC,CM win
```

## The short answer

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/scoreboard-real-dark.svg"><img alt="Diverging bar chart: for every real input, our best archive relative to the best standard tool. Wins: distances between real places, a rendered manual, weather and forest-cover tables, Wikipedia text, Silesia numerical data. Losses: photos and video, software updates, binaries, enwik8 with the grammar compressor, a formula listing." src="report/figures/scoreboard-real-light.svg"></picture>

*Our best archive for each **real** input, relative to the best standard tool on the same bytes (left of
"same" = smaller = better). Standard tools: gzip, bzip2, xz, Zstandard, Brotli, PPMd, plus JPEG XL / WebP /
PNG for photos, H.264 lossless / FFV1 for video, DjVu / JBIG for rendered pages. Every archive decoded byte-exact.*

| Chapter | Question | Answer |
|---|---|---|
| [0 · Mission and theory](report/0-mission-and-theory.md) | What does Shannon/Kolmogorov theory say about re-encoding an almost random file, and about preprocessing? | A near-optimal compressor's output has no structure left for a short program; a reversible transform cannot lower Kolmogorov complexity, only expose structure to a weaker compressor. |
| [1 · The record archive](report/1-record-archive.md) | Can the Hutter-record archive (≈ 8 bits/byte) be re-encoded shorter, as a chain of small divisions (number → factors → list of calculations → encoding → compression) or as matrices plus a cellular automaton (bits → U·V ⊕ E → reverse automaton → compression)? | **No.** Both pipelines are exact and both end at the original size (219 million division steps: +107 B; full-rank bit grid, reverse automaton: 0 B saved). 72 chain settings and all 65,536 automaton rules lose too. Only the executable and model weights inside it shrank: 73 kB (0.075%). |
| [2 · Formulas](report/2-formulas.md) | Can a formula, digit sequence or seed regenerate a whole file or its best block? | **No.** Planted controls are found; on real data the best formula saved 0–0.004%. A search finds as many bits by luck as it costs to name what it found. |
| [3 · Automata and factors](report/3-dynamics.md) | Does running a reversible automaton backwards expose low rank? | **Only in data built that way:** 2.6–15× smaller on planted fields, 25% to 65× *larger* on real inputs. |
| [4 · Preprocessing](report/4-preprocessing.md) | Can a reversible transform make data more compressible? | **Yes for tables and rasters** (weather records, forest-cover table, numerical grids); not for prose. Field splits mostly fade against our context mixer, which does better still when told the columns; page images re-laid as 8×8 tiles keep −42% to −50% even against it. |
| [5 · Specialised models](report/5-specialised.md) | Do models for one kind of data beat the usual tools? | **Sometimes:** glyph coding beats DjVu on 3 of 4 manuals; photo, video and fax models lose to JPEG XL, H.264, JBIG and DjVu. |
| [6 · Text](report/6-text.md) | How small can our own compressor make enwik8? | **17,752,803 bytes** with our context mixer CM3: better than xz, PPMd, GLZA and paq8l; 12% behind paq8px and 21% behind cmix. |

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
