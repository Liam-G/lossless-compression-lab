# Lossless Compression Lab

Can a file that is *already compressed* be made smaller still? This repository is a research notebook (November 2026)
that tried many ways: describing the file with formulas, rewriting it so that its structure shows, and predicting it
better. Every idea was implemented, run on real data and on controls, decoded byte for byte, and compared with the
standard tools on the same bytes. Failures are published next to the wins.

*Words you need:* **enwik8** = the first 100 MB of English Wikipedia, a standard test file. **Hutter Prize** = a contest to compress
Wikipedia; its record archive was the first target here. **PPMd** = the text compressor inside 7-Zip. **Context mixing (CM)** = many small
predictors whose guesses are combined; **CM3** is ours. **Control** = data built to check that a method can work, or that it does not
cheat. [Full glossary](report/glossary.md).

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-overview-dark.svg"><img alt="Three ways to make a file smaller. Find the formula: distances between places 77 percent smaller, a forest table 26 percent smaller with the sunlight formula, no gain on Wikipedia or the record archive. Make it longer first: enwik8.zip opened and packed with our compressor is 51 percent smaller, tables with their columns together 41 to 54 percent. Predict it better: 17.75 MB on Wikipedia, 53 percent smaller than xz on a table." src="report/figures/how-overview-light.svg"></picture>

**In one paragraph. The idea works.** A ZIP of Wikipedia that ordinary compressors cannot shrink is opened (36 → 100 MB, longer on purpose) and
comes back as 17.75 MB: **51% smaller**, and the ZIP is rebuilt bit for bit. Formulas work too, **where a formula really made the numbers**: a distance
table is regenerated from four columns (−77%), and three columns of a forest table from the geometry of sunlight (the whole table −26% on top of the best column layout). A program can also **find such formulas by itself**: on 191 real tables it had never seen it kept
formulas in 133, for a total of 10.1% less (a control without formulas: 2.7%); allowed to use the row above as well, 13.1% on 122 of them. What does *not* work is finding a
formula in data that no formula made, such as text or the output of a very strong compressor: naming what you found then
costs as much as it saves. That is why the 97 MB record archive, the first target, resisted everything.

## The best results

| Data | Best standard tool | Ours | Change | How it works |
|---|---:|---:|---:|---|
| `enwik8.zip`, the official download (36.4 MB) | 36,445,475 (as it is) | 17,753,097 | **−51%** | [opened up](research/recompression/README.md#inside-real-files), then our context mixer; 288 bytes rebuild the ZIP exactly (with PPMd, a standard tool: 21,413,529, −41%) |
| Forest-cover table (24 MiB) | 2,420,012 (xz) | 894,037 | **−63%** | formulas [found automatically](research/formula-search/README.md) in its first 2 MiB, given to our context mixer as [free hints](research/hints/README.md) beside the cells (this table was used to design the method). Our hand-written [sunlight formula](research/formula-columns/README.md), cells replaced by their errors: 921,268; without a formula: 1,126,892 |
| Weather records 2020 (24 MiB, never used for tuning) | 1,706,267 (PPMd) | 662,391 | **−61%** | our context mixer, [told the columns](research/context-mixer/README.md#columns-in-the-model-instead-of-a-table-transform) |
| Table of distances computed between 4,600 real places (21 MB) | 16,711,344 (xz) | 3,850,014 | **−77%** | [positions recovered from 4 columns](research/distance-geometry/README.md) |
| Wikipedia text, *enwik8* (100 MB) | 21,197,559 (PPMd, published) | 17,752,803 | **−16%** | [our context mixer](report/6-text.md); the research compressors paq8px (15.8 MB) and cmix (14.6 MB, published) are still ahead |
| The 97 MB Hutter Prize record archive | 96,994,187 (as it is) | 96,920,967 | −0.075% | [only its program and model weights shrank](report/1-record-archive.md) (carried over, decoder included; a portable rebuild saves 0.002%) |

*Best standard tool: the smallest of gzip, bzip2, xz, zstd, brotli and PPMd on the same bytes. Our context mixer is slow and belongs to a heavier class than these tools: against strong context mixers
(paq8px, cmix) we have only published numbers, for enwik8. PPMd appears twice for
the same text: 21.41 MB is order 8 measured here, 21.20 MB the published order 10.*

**What did not work:** the record archive itself (nothing beyond 0.075%), formulas, primes and automata on data no formula made (text, programs, archives), photos and
video (2% to 28% larger than the best tool even with our transforms handed to a standard compressor; 46% to 2.1× with our own coders), software updates (16% to 23% larger than xz).
**[Every idea, with its verdict →](report/ideas.md)**

## The central idea: make data bigger to make it more compressible

This is the heart of the research. The goal is **not** to find the shortest mathematical description of a file directly.
It is to **temporarily increase the size of the data in order to make it more compressible**: a reversible transform
rewrites the bytes in a longer but more structured form, and an ordinary compressor then packs that form better than the
original. Think of 100 bits that become 150 and then compress to 80. A real example, 64 KiB of a Dickens novel
(26,208 → 65,536 → 24,405 bytes):

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-enlarge-dark.svg"><img alt="Real bytes drawn as grey squares. A gzip file of 26,208 bytes looks like noise; opened up it is 65,536 bytes of visibly structured text; compressed again with xz it is 24,404 bytes plus a 1-byte recipe, 6.9 percent smaller, while xz directly on the gzip file gains nothing." src="report/figures/how-enlarge-light.svg"></picture>

Shannon's theory is not violated: the transform $T$ keeps all the information and only makes it easier to exploit. Everything
needed to undo it counts in the final size, and truly incompressible data cannot shrink this way:

$$
\underbrace{L(T^{-1})}_{\text{how to undo it}} \;+\; \underbrace{|C(T(x))|}_{\text{the longer form, compressed}} \;<\; \underbrace{|C(x)|}_{\text{the original, compressed}}
$$

What the experiments taught us about it:

1. **The extra size is allowed, but it is not the cause.** The gain comes from what the longer form *exposes*: the text inside
   a gzip file (2.7 times longer), but also table columns and pixel rows that are only *reordered*, with almost no extra size. Size that exposes nothing (writing bytes in base 2, 3 or 4) always lost.
2. **It works on already-compressed data if the new compressor understands the content better than the old one did.** xz gains
   nothing over xz; PPMd gains 17–22% over xz, bzip2 and zstd files.
3. **That is why the record archive resists.** It was made by the strongest Wikipedia model there is. On enwik8 our best model
   is 21% behind cmix, so opening the archive and packing it again would make it larger.
4. **Telling a strong model where things are can replace the transform**, and did better on tables and on page images.
5. **A method that loses on its own does not win as a front end either.** Every losing method's output was also
   handed to gzip, zstd and xz.
   - In 37 of 56 cases it helps none of them: in 17 every tool gets clearly larger; in 20 the change is under 2%,
     often because the method left most of the file as it was.
   - In 12 cases, mostly predictions (wavelets, motion residuals, tile trees), it helps all three. Even then it
     never beats the best tool on the raw file by more than 0.5%
     ([table](research/README.md#losing-methods-used-as-a-preprocessor)).

The method is known as reversible preprocessing (the Burrows–Wheeler transform, PNG filters and column stores are classic
examples). The open question here is whether *other* mathematical representations (numbers, factors, matrices, automata)
reveal structure that compressors miss. They do where the data was made that way (distances, hillshades); on text, programs and archives they did not.

## How each system works, in pictures

Each picture is drawn from real data by [a script](report/make_schemas.py).

**Opening compressed files.** The decoder does not store the old compressor's choices; it makes them again.
[Recompression](research/recompression/README.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-recompress-dark.svg"><img alt="Three lines of Dickens split into the letters and copies a deflate stream stores. Below: enwik8.zip is decoded to its text plus a 148-byte recipe; zlib's choices are replayed on the text, so only the block ends are stored." src="report/figures/how-recompress-light.svg"></picture>

**Re-laying a table.** [Tables and grids](research/lattice-prediction/README.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-lanes-dark.svg"><img alt="Six weather records with each field in its own colour, then the same bytes with all stations together, all dates together, and so on. As one long line the colours alternate before and are grouped after." src="report/figures/how-lanes-light.svg"></picture>

**Predicting bit by bit.** This is how our compressor CM3 works (CM = context mixing). [Chapter 6](report/6-text.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-mixer-dark.svg"><img alt="Predicting one bit of the letter t after 'coun': five small models give 35, 31, 32, 95 and 86 percent; the mixer weighs them and outputs 86.6 percent, so the bit costs 0.21 bits." src="report/figures/how-mixer-light.svg"></picture>

**Finding the formula.** Three columns of a table are computed from two others. [Formula columns](research/formula-columns/README.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-hillshade-dark.svg"><img alt="A hillside lit by the sun and the illumination formula. Six rows of the forest table: real brightness values, what the formula predicts, and the small ranks stored instead, mostly 0. Bars: the whole table shrinks with xz, with the columns together, and on pieces never seen before with CM3." src="report/figures/how-hillshade-light.svg"></picture>

**Letting the computer look for formulas.** On 191 tables it had never seen it made the set 10.1% smaller. [Formula search](research/formula-search/README.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-search-dark.svg"><img alt="Leaf measurements: the program found diameter = 1.128379 times the root of the area, compactness = perimeter squared over area and circularity = 12.56637 over compactness, so most cells become 0. Four steps: read every cell exactly, try formulas, shorten the numbers, keep only what pays. On 191 tables never seen before formulas were kept in 133 and the total is 10.1 percent smaller; controls without formulas: 2.7 percent smaller and 1.0 percent larger." src="report/figures/how-search-light.svg"></picture>

**Factors shared by a whole column.** One number for the whole column finds hidden units (grams that were ounces), but only in 9 of 191 tables. [Shared factors](research/shared-factors/README.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-units-dark.svg"><img alt="Birth weights in grams are split as 28.35 times q plus r; r is 0 for every baby, because they were weighed in ounces. The spectrum of the weights that occur has a peak at 28.35 grams. On 191 held-out tables such a hidden unit was found in 9, and in none of the same tables with noise added." src="report/figures/how-units-light.svg"></picture>

**Giving the guess instead of replacing the value.** The decoder can compute a formula's guess by itself, so the compressor may read it beside the real cell for free. On long tables this beats replacing cells by their errors: 24 MiB of forest cover −20.7% instead of −6.9%. [Hints](research/hints/README.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/hints-dark.svg"><img alt="Bars, change in size with our context mixer. Forest cover, 24 MiB: formulas found, old way, minus 6.9 percent; the same with the columns moved, minus 6.6; hand-written formula, old way, minus 18.2; columns moved only, minus 7.2; formulas found, as hints, minus 20.7; hints given to the wrong rows, minus 7.4. Household electricity, 24 MiB, not used to design hints: formula found, old way, plus 1.9 percent; the same with the column moved, plus 1.4; column moved only, minus 4.9; as hints, minus 6.5; hints given to the wrong rows, minus 4.9." src="report/figures/hints-light.svg"></picture>

**Telling it the columns.** [Column contexts](research/context-mixer/README.md#columns-in-the-model-instead-of-a-table-transform)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-columns-dark.svg"><img alt="The same weather records. To predict the next character the model looks at the field to the left and the same field one row above. Bars: telling the model the columns beats re-laying the bytes on three tables." src="report/figures/how-columns-light.svg"></picture>

<details><summary><b>More pictures:</b> page tiles, glyphs, distances, and the ideas that failed (divisions, matrices, automata)</summary>

**Page images as 8×8 tiles.** [Chapter 4](report/4-preprocessing.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-tiles-dark.svg"><img alt="A piece of a page read row by row, where the pixel above is 216 bytes back, and the same piece read in 8 by 8 tiles, where inside a tile the pixel above is 1 byte back." src="report/figures/how-tiles-light.svg"></picture>

**Telling it the pixels.** [Pixel contexts](research/context-mixer/README.md#pixels-in-the-model-instead-of-tiles)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-pixels-dark.svg"><img alt="The same page bytes cut at the right width (text readable) and at a wrong width (sheared); three pixel neighbourhoods around the pixel to predict; and an earlier letter predicting the rest of a half-decoded one." src="report/figures/how-pixels-light.svg"></picture>

**Pages as a dictionary of letters.** [Chapter 5](report/5-specialised.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-glyphs-dark.svg"><img alt="A strip of a page with repeated letters outlined, the dictionary of shapes with how often each occurs, and the list of positions. 4,127 shapes on the page, 251 different ones." src="report/figures/how-glyphs-light.svg"></picture>

**A distance table from four columns.** [Chapter 5](report/5-specialised.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-landmarks-dark.svg"><img alt="A globe of 4,600 places with four landmarks. The distances to the landmarks fix every position, every other distance is predicted from the positions, and 77 percent of the errors are minus one, zero or one." src="report/figures/how-landmarks-light.svg"></picture>

**Failed: a number as a chain of divisions (pipeline A).** [Chapter 1](report/1-record-archive.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-chain-dark.svg"><img alt="A 254-bit number shrinks by about 40 bits per division while the notes needed to undo the divisions grow by 44 bits per step, ending at 279 bits." src="report/figures/how-chain-light.svg"></picture>

**Failed: bits as a product of small matrices (pipeline B).** [Chapter 1](report/1-record-archive.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-factors-dark.svg"><img alt="A bit grid built from two small factors is rebuilt with no errors; the bits of 32 bytes of Wikipedia leave 47 errors, which take 172 of the 236 bits." src="report/figures/how-factors-light.svg"></picture>

**Failed: running an automaton backwards (pipeline B).** [Chapter 3](report/3-dynamics.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/how-automaton-dark.svg"><img alt="A grid with 4 ones spreads into a random-looking grid in 9 steps and is found again by running backwards. The same search on 8 bytes of Wikipedia only goes from 30 to 22 ones." src="report/figures/how-automaton-light.svg"></picture>

</details>

## All inputs at a glance

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/scoreboard-real-dark.svg"><img alt="Diverging bar chart: for every real input, our best archive relative to the best standard tool. Wins: distances between real places, a rendered manual (mostly because of a dot pattern), weather and forest-cover tables, Wikipedia text, Silesia numerical data. Losses: photos and video, software updates, binaries, enwik8 with the grammar compressor, a formula listing." src="report/figures/scoreboard-real-light.svg"></picture>

*Our best archive for each **real** input, relative to the best standard tool on the same bytes (left of
"same" = smaller = better). Standard tools: gzip, bzip2, xz, Zstandard, Brotli, PPMd, plus JPEG XL / WebP /
PNG for photos, H.264 lossless / FFV1 for video, DjVu / JBIG for rendered pages. Every archive decoded byte-exact.*

## The report, chapter by chapter

New here? Read [chapter 4](report/4-preprocessing.md) for what worked, [chapter 1](report/1-record-archive.md) for the original mission,
and [chapter 0](report/0-mission-and-theory.md) for the theory. Unknown words are in the [glossary](report/glossary.md).

| Chapter | Question | Answer |
|---|---|---|
| [0 · Mission and theory](report/0-mission-and-theory.md) | What does Shannon/Kolmogorov theory say about re-encoding an almost random file, and about preprocessing? | A near-optimal compressor's output has no structure left for a short program; a reversible transform cannot lower Kolmogorov complexity, only expose structure to a weaker compressor. |
| [1 · The record archive](report/1-record-archive.md) | Can the Hutter-record archive (≈ 8 bits/byte) be re-encoded shorter, as a chain of small divisions (number → factors → list of calculations → encoding → compression) or as matrices plus a cellular automaton (bits → U·V ⊕ E → reverse automaton → compression)? | **No.** Both pipelines are exact and both end at the original size (219 million division steps: +107 B; full-rank bit grid, reverse automaton: 0 B saved). 72 chain settings and all 65,536 automaton rules lose too. Only the executable and model weights inside it shrank: 73 kB (0.075%). |
| [2 · Formulas](report/2-formulas.md) | Can a formula, digit sequence or seed regenerate a whole file or its best block? | **No.** Planted controls are found; on real data the best formula saved 0–0.004%. A search finds as many bits by luck as it costs to name what it found. Formulas do win in tables that were computed ([distances](research/distance-geometry/README.md), [hillshades](research/formula-columns/README.md)). |
| [3 · Automata and factors](report/3-dynamics.md) | Does running a reversible automaton backwards expose low rank? | **Only in data built that way:** 2.6–15× smaller on planted fields, 25% to 65× *larger* on real inputs. |
| [4 · Preprocessing](report/4-preprocessing.md) | Can a reversible transform make data more compressible? | **Yes for tables and rasters** (weather records, forest-cover table, numerical grids); not for prose. Field splits mostly fade against our context mixer, which does better still when told the columns; page images re-laid as 8×8 tiles keep −42% to −50% even against it, but stay 3.1× to 3.8× larger than DjVu (+10% on one manual with a dot pattern). |
| [5 · Specialised models](report/5-specialised.md) | Do models for one kind of data beat the usual tools? | **Sometimes:** distance tables −77%; pages are about level with DjVu (letters −8.5% to +3.3%, the real fax scan −2% with pixel contexts); photo and video models lose (+2% to +28% even with a standard compressor after the transform). |
| [6 · Text](report/6-text.md) | How small can our own compressor make enwik8? | **17,752,803 bytes** with our context mixer CM3: better than xz, PPMd, GLZA and paq8l; 12% behind paq8px and 21% behind cmix. |

**Why searching cannot win on real data, in one picture.** Each search below tries many candidates (division
steps, automaton rules, number generators) and keeps the best. The decoder must be told which one was kept,
about $\log_2(\text{number of candidates})$ bits. Planted data, built by the rule being searched for, lands above
the diagonal; every real input lands 2–9 bits below it ([chapter 0](report/0-mission-and-theory.md#2-kolmogorov-complexity-the-shortest-program)).

<picture><source media="(prefers-color-scheme: dark)" srcset="report/figures/price-of-choice-dark.svg"><img alt="Scatter plot on log scales: bits needed to name the chosen candidate against bits it saves, for the division chain, the automaton rule tournament and the coincidence hunt. Planted inputs sit above the diagonal; text, xz output, the archive's number Q and random bytes sit 2 to 9 bits below it." src="report/figures/price-of-choice-light.svg" width="520"></picture>

<details><summary><b>What preprocessing does, transform by transform</b></summary>

Here each compressor is compared **with itself**, before and after the transform (not with the best tool).

| Data | Transform | Size of the longer form | Change in compressed size |
|---|---|---:|---|
| gzip file of Wikipedia text (≈ 8 bits/byte) | expand it, 1-byte recipe | +171% | PPMd −38% ([recompression](research/recompression/README.md)) |
| xz / bzip2 / zstd file of the same text | the same | +240% to +270% | PPMd −17% to −22%; xz on an xz file ±0 |
| `enwik8.zip` (36.4 MB) | expand it, 148-byte recipe | +174% | xz −32%, PPMd −43% |
| Tar of Mozilla binaries with JAR files (51 MB) | expand all 2,310 deflate streams + recipes | +13% | xz −11%, PPMd −11% |
| Five PDFs and a set of PNG icons | expand their [PDF and PNG streams](research/recompression/README.md#pdf-and-png) | | xz −18% to −47%, PPMd −3% to −49% |
| Forest cover and weather, [layout found automatically](research/lattice-prediction/README.md#automatic-schema) | one lane per field | < +0.1% | xz −41% to −54%, PPMd −18% to −43% |
| Forest cover, fixed layout | fields re-laid by position | +0.2% | xz −30%, CM3 −26% (−37% without the 8-field cap) |
| Forest cover, [hillshade columns replaced by the formula's small errors](research/formula-columns/README.md) | −4.6% | xz −18%; after the automatic layout xz −26%, PPMd −26%; CM3 told the columns −19% to −22% on unseen pieces |
| Weather, fixed layout | each field to its own stream | +0.01% | xz −45% to −49%, PPMd −18% to −20%, CM3 between +1% and −7% depending on its settings |
| Four rendered manuals | 8×8 tiles | | xz −34% to −45%, CM3 −42% to −50%, but still 3.1× to 3.8× larger than DjVu (+10% on the dotted one); [telling CM3 the pixels](research/context-mixer/README.md#pixels-in-the-model-instead-of-tiles) is three times smaller than the tiles |
| Wikipedia text | capital-letter flags, then BWT | +3.4% | xz −3.2% |
| Wikipedia text | bytes written in base 2, 3 or 4 | +300% to +700% | xz +3% to +12%, zstd +14% to +27% |
| Random bytes and xz output | 89 reversible transforms | | best: the one that changes nothing, +2 bytes |
| Record archive (89 MB, Neif) | division chain; bit matrices + automaton | longer | +107 bytes; +2,557 to +6,116 bytes |

</details>

**Still open.** Choosing the layout per block by real code length; letter shapes combined with a text model; other deflate
encoders than zlib's; CM3 on the full 1 GB enwik9.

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
python3 research/formula-search/test.py       # formula search, recurrences, shared factors (a few minutes)
python3 research/recurrences/test.py && python3 research/shared-factors/test.py
python3 research/hints/test.py                # hints, through our context mixer (a few minutes)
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
python3 report/make_schemas.py                                              # picture schemas
python3 report/project_pages.py && python3 report/check_links.py            # project pages, link check
```

`CORPUS` must contain `enwik8/enwik8`, `silesia/*` and `canterbury/*` (public downloads; see
[inputs](research/large-scale/README.md#inputs) for every file's source and SHA-256). The record-archive inputs
of [chapter 1](report/1-record-archive.md) (Q, Neif) are derived from published Hutter Prize archives, which are
not redistributed here; the page says how each is built.

## Status of the numbers

Every number in the report is labelled **re-verified** (rerun for this report on November 28–30, 2026, with a
byte-for-byte round trip), **carried over** (verified earlier in the project; original log kept), or
**published** (third-party, with a link). See [methods](report/methods.md#labels-on-every-number).
All 769 published benchmark archives (every input except enwik9) were rebuilt from scratch and are byte-identical
to the published ones ([rerun summary](report/data/rerun-summary.md)).

## License and contributing

- **Code** (every file that is run or compiled) is under the [MIT License](LICENSE).
- **Text, figures and measured results** are under [CC BY 4.0](licenses/CC-BY-4.0.txt): reuse them with credit.
- **Third-party material keeps its own terms**, and the two licenses above cover only this project's own work:
  - libsais in `research/statico/third_party/libsais` (Apache-2.0, [its license](research/statico/third_party/libsais/LICENSE));
  - small excerpts of the Canterbury and Silesia corpora and two Debian logos, each listed with its origin in
    [fixtures](fixtures/README.md), and three time-zone files from the tz database (public domain) in experiment 01;
  - a Project Gutenberg text used as a test input (`research/statico/tests/data/sample.txt`);
  - quoted Wikipedia text (CC BY-SA 4.0), a few rows of public data tables, and pieces of rendered software
    manuals shown in the examples and figures.

Corrections and new methods are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md), the
[code of conduct](CODE_OF_CONDUCT.md), the [security policy](SECURITY.md) and the
[accessibility statement](ACCESSIBILITY.md).
