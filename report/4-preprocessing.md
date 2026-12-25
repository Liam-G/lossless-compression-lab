# 4 · Preprocessing: making data more compressible

| | |
|---|---|
| **Target** | Real tables (weather records, forest cover), numerical grids, rendered pages, Wikipedia text; shuffled controls. |
| **Hypothesis** | A reversible transform $T$ makes data more compressible for a compressor $C$: $L(T) + \lvert C(T(x))\rvert < \lvert C(x)\rvert$. |
| **Prediction from theory** | $K(T(x)) \ge K(x) - K(T^{-1}) - O(1)$: $T$ adds no information, it can only expose structure that $C$ misses. A stronger $C$ misses less, so the gain should shrink as $C$ gets stronger, and vanish when the structure is shuffled away. |
| **Result** | Two kinds of transform. **(a)** Transforms that do work a good model already does (splitting record fields, word codes, numeric deltas) give −10% to −49% with gzip/bzip2/xz (up to −54% with the [automatic layout](../research/lattice-prediction/README.md#automatic-schema)) and **≈ 0 with our context mixer** in the ladder (−5% to −7% on weather records with its stronger settings). **(b)** Transforms that change the layout so that 2-D neighbours become byte neighbours (page images stored as 8×8 tiles with empty space skipped; field positions in the forest table) **keep their gain with the strongest compressor**: −26% to −50% with CM3. The page results compare a general compressor with itself: the best one is still 3.1× to 3.8× larger than DjVu, the page format (+10% on Valgrind, whose [dot pattern](../research/context-mixer/README.md#the-dot-pattern) DjVu packs badly). **But telling the model where it is beats moving the bytes:** on page images CM3 told the pixels is about [a third of CM3 on the tiles](../research/context-mixer/README.md#pixels-in-the-model-instead-of-tiles), and CM3 with [column contexts](../research/context-mixer/README.md#columns-in-the-model-instead-of-a-table-transform) reaches −43% on forest-cover (best layout: −37%) and −16% to −19% on weather records. Prose and the shuffled-scanline control: ≈ 0 for every compressor. **Giving the model a formula's guess as a free hint beats replacing the cells by their errors** on long tables: forest cover −20.7% instead of −6.9% with the same formulas ([hints](../research/hints/README.md)). |

## The idea in pictures

A general compressor looks for repeats in a one-dimensional byte stream. Records interleave unrelated fields, so each
field's regularity is broken up. Putting each field next to its own kind hands the compressor a stream whose repeats are
near each other:

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/how-lanes-dark.svg"><img alt="Six weather records with each field in its own colour, then the same bytes with all stations together, all dates together, and so on. As one long line the colours alternate before and are grouped after." src="figures/how-lanes-light.svg"></picture>

A page image has the same problem in two dimensions: the pixel above is a whole row away.

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/how-tiles-dark.svg"><img alt="A piece of a page read row by row, where the pixel above is 216 bytes back, and the same piece read in 8 by 8 tiles, where inside a tile the pixel above is 1 byte back." src="figures/how-tiles-light.svg"></picture>

A model can also be *told* where it is, without moving any byte:

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/how-columns-dark.svg"><img alt="The same weather records. To predict the next character the model looks at the field to the left and the same field one row above. Bars: telling the model the columns beats re-laying the bytes on three tables." src="figures/how-columns-light.svg"></picture>

Some columns are not just similar, they were *computed* from others. Then a formula can regenerate them
([formula columns](../research/formula-columns/README.md)):

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/how-hillshade-dark.svg"><img alt="A hillside lit by the sun and the illumination formula. Six rows of the forest table: real brightness values, what the formula predicts, and the small ranks stored instead, mostly 0. Bars: the whole table shrinks with xz, with the columns together, and on pieces never seen before with CM3." src="figures/how-hillshade-light.svg"></picture>

A program can also *look for* such formulas by itself, in any table ([formula search](../research/formula-search/README.md)). On 191 tables it had never seen it kept
formulas in 133 and the set got 10.1% smaller (control without a formula: 2.7%); 9 tables keep one when all columns are shuffled:

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/how-search-dark.svg"><img alt="Leaf measurements: the program found diameter = 1.128379 times the root of the area, compactness = perimeter squared over area and circularity = 12.56637 over compactness, so most cells become 0. Four steps: read every cell exactly, try formulas, shorten the numbers, keep only what pays. On 191 tables never seen before formulas were kept in 133 and the total is 10.1 percent smaller; controls without formulas: 2.7 percent smaller and 1.0 percent larger." src="figures/how-search-light.svg"></picture>

Two more steps in the same direction. The search may also use **the row above** ([recurrences](../research/recurrences/README.md)): on 122 held-out tables
xz −13.1% instead of −10.4%, and on the 57 tables that use it CM3 −14.6% instead of −7.2%; plain differences, which a context model cannot subtract by itself, give two thirds of that.
And one factor can be **shared by a whole column** ([shared factors](../research/shared-factors/README.md)): it finds hidden units, such as grams that were ounces, but only in 9 of 191 tables.

The cells do not even have to be replaced. The decoder can compute a formula's guess by itself, so our context mixer may read it **beside the real cell, for free**
([hints](../research/hints/README.md)), and learn how far to trust it. On long tables this is what keeps an approximate formula useful: on the full 24 MiB forest table
the formulas found automatically then save 20.7% instead of 6.9% (more than our hand-written formula; this table was used to design the method), and on a
24 MiB electricity table not used to design the method, 6.5% where replacing the cells made it 1.9% larger (4.9 of those points come from moving the column next to its inputs, which pays only while the cell stays: ranks in that order +1.4%). On 133 held-out tables of at most 2 MiB: −12.1% against −10.9%.

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/hints-dark.svg"><img alt="Bars, change in size with our context mixer. Forest cover, 24 MiB: formulas found, old way, minus 6.9 percent; the same with the columns moved, minus 6.6; hand-written formula, old way, minus 18.2; columns moved only, minus 7.2; formulas found, as hints, minus 20.7; hints given to the wrong rows, minus 7.4. Household electricity, 24 MiB, not used to design hints: formula found, old way, plus 1.9 percent; the same with the column moved, plus 1.4; column moved only, minus 4.9; as hints, minus 6.5; hints given to the wrong rows, minus 4.9." src="figures/hints-light.svg"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/how-units-dark.svg"><img alt="Birth weights in grams are split as 28.35 times q plus r; r is 0 for every baby, because they were weighed in ounces. The spectrum of the weights that occur has a peak at 28.35 grams. On 191 held-out tables such a hidden unit was found in 9, and in none of the same tables with noise added." src="figures/how-units-light.svg"></picture>

## The ladder: the same transform, weak to strong compressors

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/ladder-dark.svg"><img alt="Dot chart. For each transform and input, the change in compressed size for gzip, bzip2, xz, PPMd and our context mixer CM3. For field splitting and word codes the gain shrinks to zero toward CM3; for the rendered pages stored as tiles it stays near −45% for every compressor." src="figures/ladder-light.svg"></picture>

*Each row is one reversible transform on one input. Grey dots: ordinary compressors from weak (light) to strong
(dark); blue diamond: our context mixer CM3. Every transform stream was inverted and compared with the original;
every compressed size except CM3's (an exact coding cost) was decoded and compared.*

**What the ladder shows.** Every transform in the table below falls in one of five groups:

<!-- BEGIN LADDER-GROUPS -->
| Group | Input · transform | gzip -9 | xz -9e | CM3 (ours) |
|---|---|---:|---:|---:|
| **Does work a context model already does: the gain fades toward CM3** | NOAA weather records 1990 · `lattice-rows-fields` | -39.3% | -48.8% | +0.1% |
|  | NOAA weather records 2020 · `lattice-rows-fields` | -40.2% | -44.7% | +1.1% |
|  | first 10 MB of enwik8 · `view-words` | -10.2% | -3.0% | +3.2% |
|  | first 10 MB of enwik8 · `view-caps` | -0.6% | -0.5% | +0.3% |
|  | Silesia numerical files (mr + x-ray + sao) · `lattice-joint` | -23.9% | -10.4% | +0.7% |
|  | Our archived formula instructions · `pilot10-fixed` | -30.8% | -8.2% | -0.5% |
|  | Silesia nci (chemical database) · `lattice-rows-prefix` | -1.3% | +4.3% | -0.5% |
| **Changes the layout so that 2-D neighbours become neighbours in the byte stream: the gain stays** | Rendered manual: Graphviz guides · `checker-bitmap-xor-tree` | -29.6% | -34.2% | -41.9% |
|  | Rendered manual: Graphviz library · `checker-bitmap-xor-tree` | -30.9% | -45.2% | -49.5% |
|  | Rendered manual: NASM · `checker-bitmap-xor-tree` | -32.6% | -43.2% | -46.9% |
|  | Rendered manual: Valgrind (dots in grey boxes) · `checker-bitmap-xor-tree` | -25.4% | -43.3% | -48.0% |
|  | UCI forest-cover table · `lattice-rows-field-positions` | -35.9% | -30.0% | -26.0% |
| **Helps weak compressors, hurts strong ones** | first 10 MB of enwik8 · `view-bwt` | -18.4% | -3.3% | +16.2% |
|  | first 10 MB of enwik8 · `view-words+bwt` | -22.7% | -5.7% | +18.0% |
| **Mixed** | Our formula listing as text · `pilot11-dag` | -21.4% | -9.0% | -5.4% |
|  | Video clip 1 (grayscale frames) · `learned-coupled` | -81.6% | +31.9% | -15.0% |
|  | nci with characters shuffled inside rows · `lattice-rows-columns` | -7.7% | -6.4% | -6.2% |
| **No structure to expose: ≈ 0 for every tool** | Graphviz pages with scanlines shuffled · `checker-bitmap-direct-flat` | +0.1% | +1.1% | +0.1% |
|  | Silesia samba (source tarball) · `four-direct` | +0.0% | +0.1% | +0.1% |
|  | Silesia webster (dictionary) · `lattice-rows-select` | +0.0% | +0.0% | +0.0% |
|  | Wikipedia text, another 24 MiB · `lattice-rows-select` | +0.0% | +0.0% | +0.0% |

- **Does work a context model already does: the gain fades toward CM3.** Splitting record fields, word codes, numeric deltas. With this CM3 profile the gain is about zero: it gets the information from the original order. With stronger settings the weather transform still gives −5% to −7% (see below).
- **Changes the layout so that 2-D neighbours become neighbours in the byte stream: the gain stays.** Page images: each occupied 8×8 tile is written as 8 consecutive bytes and empty 32×32 squares are skipped, so the pixel above is 1 byte back instead of 216. Ablation on the Graphviz guides (zstd, gzip, xz): the tile tree alone makes the files 30–37% smaller; XOR with the row above alone makes them 3% larger, 0.5% smaller and 11% larger; both together 32–39% smaller. The layout does the work ([ablation](../research/large-scale/results/preprocessing.md)).
- **Helps weak compressors, hurts strong ones.** The Burrows–Wheeler transform sorts characters by what follows them: it does the context modelling gzip lacks, but scrambles the left-to-right order that the word and match models of PPMd and CM3 rely on.
- **Mixed.** The formula listing keeps a smaller gain with CM3 (−5.4%); the video transform helps gzip, PPMd and CM3 but hurts xz; nci with characters shuffled inside rows keeps 5–8% for every tool. Not explained by one rule.
- **No structure to expose: ≈ 0 for every tool.** Controls and inputs where the transform finds nothing: it costs only its header.
<!-- END LADDER-GROUPS -->

So the theorem does not say "preprocessing is useless against strong compressors". It says a transform helps
only by structure the compressor's own model cannot express. For a byte-stream context mixer that structure is
geometric (which byte sits next to which), not statistical. And a model that is told the geometry needs no transform at all: that holds
for table columns and, measured later, for [page images](../research/context-mixer/README.md#pixels-in-the-model-instead-of-tiles).

**Two corrections from a later experiment** ([column contexts](../research/context-mixer/README.md#columns-in-the-model-instead-of-a-table-transform)).
The "≈ 0 with CM3" for weather records holds for the ladder's CM3 settings; with a stronger profile (second match model,
two mixing layers) the same transform gives −5% to −7%. And for tables the geometric structure does not need a transform:
a model that is told the field and the row above gets more from the original order (−16% to −43%) than from any layout we
tried. The ladder's CM3 sizes are code-length estimates, which read slightly high on compressible files.

<details><summary>All transforms with entropies and five compressors</summary>

<!-- BEGIN LADDER-TABLE -->
| Input | Transform | H₀ before → after | adaptive order 2 before → after | gzip -9 | bzip2 -9 | xz -9e | PPMd | CM3 (ours) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Our archived formula instructions | `pilot10-fixed` | 3.79 → 1.98 | 2.01 → 2.04 | **−30.8%** | **−0.069%** | **−8.2%** | **−0.8%** | **−0.5%** |
| UCI forest-cover table | `lattice-rows-field-positions` | 2.28 → 2.31 | 1.08 → 0.93 | **−35.9%** | **−30.6%** | **−30.0%** | **−14.0%** | **−26.0%** |
| first 10 MB of enwik8 | `view-bwt` | 5.10 → 5.10 | 3.22 → 2.46 | **−18.4%** | +6.0% | **−3.3%** | +21.7% | +16.2% |
| first 10 MB of enwik8 | `view-caps` | 5.10 → 5.13 | 3.22 → 3.25 | **−0.6%** | **−0.069%** | **−0.5%** | **−0.3%** | +0.3% |
| first 10 MB of enwik8 | `view-words` | 5.10 → 3.91 | 3.22 → 2.53 | **−10.2%** | **−5.5%** | **−3.0%** | +1.1% | +3.2% |
| first 10 MB of enwik8 | `view-words+bwt` | 5.10 → 3.91 | 3.22 → 2.37 | **−22.7%** | **−0.073%** | **−5.7%** | +17.3% | +18.0% |
| Our formula listing as text | `pilot11-dag` | 3.61 → 1.78 | 0.89 → 0.56 | **−21.4%** | **−4.9%** | **−9.0%** | **−6.2%** | **−5.4%** |
| Graphviz pages with scanlines shuffled | `checker-bitmap-direct-flat` | 0.76 → 0.76 | 0.50 → 0.50 | +0.090% | +0.093% | +1.1% | +0.087% | +0.092% |
| Video clip 1 (grayscale frames) | `learned-coupled` | 6.09 → 1.12 | 1.86 → 0.41 | **−81.6%** | **−55.4%** | +31.9% | **−46.3%** | **−15.0%** |
| Rendered manual: Graphviz guides | `checker-bitmap-xor-tree` | 0.76 → 0.44 | 0.50 → 0.34 | **−29.6%** | **−38.6%** | **−34.2%** | **−48.2%** | **−41.9%** |
| Rendered manual: Graphviz library | `checker-bitmap-xor-tree` | 1.09 → 0.65 | 0.70 → 0.48 | **−30.9%** | **−43.6%** | **−45.2%** | **−54.3%** | **−49.5%** |
| Rendered manual: NASM | `checker-bitmap-xor-tree` | 0.99 → 0.54 | 0.58 → 0.40 | **−32.6%** | **−42.8%** | **−43.2%** | **−53.0%** | **−46.9%** |
| Rendered manual: Valgrind (dots in grey boxes) | `checker-bitmap-xor-tree` | 1.30 → 0.90 | 0.72 → 0.61 | **−25.4%** | **−37.0%** | **−43.3%** | **−52.4%** | **−48.0%** |
| Silesia nci (chemical database) | `lattice-rows-prefix` | 2.43 → 2.49 | 1.35 → 1.19 | **−1.3%** | **−1.1%** | +4.3% | **−1.0%** | **−0.5%** |
| nci with characters shuffled inside rows | `lattice-rows-columns` | 2.43 → 2.48 | 2.29 → 2.15 | **−7.7%** | **−5.4%** | **−6.4%** | **−5.9%** | **−6.2%** |
| NOAA weather records 1990 | `lattice-rows-fields` | 3.98 → 3.98 | 1.79 → 1.64 | **−39.3%** | **−23.0%** | **−48.8%** | **−17.8%** | +0.053% |
| NOAA weather records 2020 | `lattice-rows-fields` | 3.95 → 3.95 | 1.88 → 1.75 | **−40.2%** | **−24.5%** | **−44.7%** | **−20.1%** | +1.1% |
| Silesia numerical files (mr + x-ray + sao) | `lattice-joint` | 6.35 → 4.93 | 3.67 → 3.53 | **−23.9%** | **−1.6%** | **−10.4%** | +0.7% | +0.7% |
| Silesia samba (source tarball) | `four-direct` | 6.09 → 6.10 | 3.08 → 3.08 | +0.049% | +0.054% | +0.082% | +0.048% | +0.055% |
| Silesia webster (dictionary) | `lattice-rows-select` | 4.97 → 4.97 | 2.49 → 2.49 | +0.016% | +0.055% | +0.011% | +0.014% | +0.019% |
| Wikipedia text, another 24 MiB | `lattice-rows-select` | 5.08 → 5.09 | 3.17 → 3.17 | +0.013% | +0.003% | +0.003% | +0.009% | +0.011% |

*Each cell: change in compressed size when the tool gets the transformed stream instead of the original (negative = more compressible). Entropies in bits per original byte.*
<!-- END LADDER-TABLE -->

</details>

<!-- BEGIN EX:preprocessing-fields -->
**Real data: six NOAA weather records, as stored and after routing each field to its own stream.**

```text
records (one per line):
  CAN05031301,19900101,TMAX,-20,,,C,
  CAN05031301,19900101,TMIN,-260,,,C,
  CAN05031301,19900101,PRCP,0,,,C,
  CAN05031301,19900101,SNOW,0,,,C,
  CAN05031301,19900101,SNWD,280,,,C,
  CAN05031301,19900101,TAVG,-140,,,C,

after splitting into field streams:
  field 1: CAN05031301 | CAN05031301 | CAN05031301 | CAN05031301 | CAN05031301 | CAN05031301
  field 2: 19900101 | 19900101 | 19900101 | 19900101 | 19900101 | 19900101
  field 3: TMAX | TMIN | PRCP | SNOW | SNWD | TAVG
  field 4: -20 | -260 | 0 | 0 | 280 | -140
  field 5:  |  |  |  |  | 

field 1 and 2 are now runs of one value; field 3 cycles through 6 codes; only field 4 varies
```
<!-- END EX:preprocessing-fields -->

## Same compressor before and after (gzip, zstd, xz)

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/reshape-dark.svg"><img alt="Grouped bar chart of the change in compressed size after reshaping, for gzip, zstd and xz. NOAA 1990 and 2020 weather fields: about minus 42 to 47 percent with every compressor. Forest-cover table: minus 35 to 38 percent. Silesia numerical with lattice prediction: minus 24 percent for gzip and zstd, minus 10 percent for xz. Rendered manual with scanline XOR and quadtree: minus 32 to 39 percent. Wikipedia BWT views: minus 8 percent gzip, minus 3 percent zstd, plus 9 percent xz. Silesia webster: no change. Silesia nci: minus 26 percent gzip, minus 12 zstd, minus 0.5 xz. Control nci with characters shuffled within rows: minus 6 to 7 percent. Control manual with shuffled scanlines: plus 27 to 34 percent." src="figures/reshape-light.svg"></picture>

*Same compressor and settings on the original bytes and on the reshaped stream (which includes everything needed
to undo the reshape). Every pair decoded byte-exact. Carried over; the underlying archives were re-verified in the
rerun.*

<!-- BEGIN EX:preprocessing-scanlines -->
**Real data: 10 scanlines × 48 pixels of a rendered manual page, before and after XOR with the row above.**

```text
original                                            after XOR                                       
················································    ················································
············■■■■■■■■■■■■■■■■■■■·················    ············■■■■■■■■■■■■■■■■■■■·················
···············■■■■■■■■■■■■■■■■■■■■·············    ············■■■················■■■■·············
················■■■■■·········■■■■■■■···········    ···············■·····■■■■■■■■■·····■■···········
················■■■■■···········■■■■■■■·········    ······························■■·····■■·········
················■■■■■·············■■■■■■········    ································■■·····■········
················■■■■■··············■■■■■■·······    ··································■·····■·······
················■■■■■···············■■■■■·······    ···································■············
················■■■■■················■■■■■······    ····································■····■······
················■■■■■················■■■■■■·····    ··········································■·····

black pixels: 116 -> 51
```
<!-- END EX:preprocessing-scanlines -->

## Entropy estimate versus real size (all 224 transform pairs)

![All matched preprocessing trials, with normalized zero-order entropy reduction on the horizontal axis and compressed size reduction on the vertical axis for gzip, Zstandard and xz.](../research/large-scale/results/entropy-agreement.svg)

Each point is one input and one transform. Right of zero: the transform lowered the order-0 entropy per original
byte. Above zero: the compressed file got smaller. Points in the upper-left and lower-right are where the entropy
estimate and the real size disagree: a lower $H_0$ does not guarantee a smaller file.

![Byte entropy before and after preprocessing, alongside measured Zstandard savings, for weather fields, a manual raster, Wikipedia BWT and numerical lattice prediction.](../research/large-scale/results/preprocessing.png)

<!-- BEGIN EX:13 -->
**Real data: 60 characters of Wikipedia and their Burrows–Wheeler transform (last column of the sorted rotations).**

```text
input: "'''Anarchism''' originated as a term of abuse first used aga"
BWT:   "asfddem'at''m$'''g   n nareesstto aicrgfhrsAi  aoeiauuirsa b "
runs of equal characters: input 57, BWT 50
```
<!-- END EX:13 -->

## Results against the best standard tool

The chart above compares a compressor with itself. The real question is whether reshape + compressor beats the
**best** standard tool on the raw file (gzip, bzip2, xz -9e, zstd -19, Brotli, PPMd):

<!-- BEGIN CH3-TABLE -->
| Input | Kind | Best standard tool on the raw bytes | Our best (archive or transform → tool) | Difference |
|---|---|---:|---:|---:|
| Silesia numerical files (mr + x-ray + sao) | real | 11,045,191 (PPMd) | 10,421,725 (`lattice-joint-xz`) | **−5.6%** |
| Silesia nci (chemical database) | real | 1,449,272 (xz -9e) | 1,686,759 (`statico`) | +16.4% |
| Silesia mozilla (Firefox binaries) | real | 13,376,240 (xz -9e) | 14,328,741 (`lattice-joint-xz`) | +7.1% |
| Silesia samba (source tarball) | real | 3,739,524 (xz -9e) | 3,763,311 (`four-direct → brotli -11`) | +0.6% |
| Silesia webster (dictionary) | real | 6,361,957 (PPMd) | 8,591,445 (`lattice-rows-select → zstd -19`) | +35.0% |
| NOAA weather records 1990 | real | 1,662,613 (PPMd) | 891,190 (`lattice-rows-fields → brotli -11`) | **−46.4%** |
| NOAA weather records 2020 | real | 1,706,267 (PPMd) | 982,611 (`lattice-rows-fields → brotli -11`) | **−42.4%** |
| UCI forest-cover table | real | 2,420,012 (xz -9e) | 1,686,701 (`lattice-rows-field-positions → brotli -11`) | **−30.3%** |
| Stamps evolved by an automaton | planted | 7,183,888 (PPMd) | 560,916 (`checker-bitmap-orbit-book + xz-6`) | **−92.2%** |
| nci with characters shuffled inside rows | control | 9,512,633 (brotli -11) | 8,868,620 (`lattice-rows-columns → brotli -11`) | **−6.8%** |
| Graphviz pages with scanlines shuffled | control | 1,202,180 (PPMd) | 1,846,387 (`checker-bitmap-direct-flat`) | +53.6% |

*Generated by [`build_scoreboard.py`](build_scoreboard.py) from the receipts and the baseline panel. A transform is credited only when it beats the same tool on the raw bytes.*
<!-- END CH3-TABLE -->

## Every losing method, used as a preprocessor

A method can lose on its own because its last step, its own coder, is weak, while its transform is fine. To check
this, every method in this repository whose verdict is not a win was run again on its real inputs (and inputs derived from real data). Its output was
handed to gzip, zstd and xz with any compressor at its end removed, and compared with the same tool on the raw file.
These outputs were checked to be byte-identical to, or to rebuild exactly, the published archives, and both paths
decoded back to the original. That gives 56 pairs (input × method) for 29 methods
([table](../research/README.md#losing-methods-used-as-a-preprocessor),
[all pairs](../research/large-scale/results/preprocessing.md)).

- **37 of 56 help no tool.**
  - In 17 cases every tool gets clearly larger (by 4% to 17×), mostly with the number and bit-matrix methods.
    Hierarchical GF(2) takes xz on a rendered manual from 1,004,072 to 2,155,064 bytes. Quartic trees make xz on
    Wikipedia 10× larger. Generator sums on the numerical files keep the file's size yet double xz's output.
  - In the other 20 the change is under 2% either way. Often the method left most of the file as it was (on the
    record archives, for example, it found nothing). These cases say little about the transform itself.
- **7 help only the weak tools.** These are BWT text views, a learned cellular rule, the 3-D automata, and motion
  residuals on one clip. They make gzip 8–88% smaller but xz up to 71% larger: they do part of what xz's long-range
  matching already does.
- **12 help all three (gzip, zstd and xz)**, mostly predictions that make neighbouring values similar:
  - integer wavelets on photos (xz −7% to −20%);
  - motion residuals on two of three video clips (xz −7%, −12%);
  - the checkerboard tile trees on page images (PPMd −48% to −54%);
  - carry trees on numerical files (xz −0.8%);
  - a learned cellular rule on one clip (xz −0.9%);
  - affine chains on our own formula listing (brotli −12.5%).

  Only the last beats the best tool on the raw file, and by 0.4% (bzip2), inside what the verdicts call no
  meaningful gain. The closest real case is the wavelet transform then xz on Photo 1, 2.3% larger than PPMd.
  Motion residuals then PPMd stay 13% behind lossless H.264. The page images stay 3–4× behind DjVu on three
  manuals.

So zipping the output of a losing method confirms the verdicts. Where a transform is a good prediction it does
help gzip, zstd and xz, but the same prediction inside a domain codec (JPEG XL, H.264, DjVu) is stronger still.

## What else was tried

| Experiment | Data | Result | Status |
|---|---|---|---|
| [Reshape tournament](../research/reshape-tournament/README.md): 381 reversible chains (BWT, MTF, delta, bit planes, base 2/3/4 expansion, transposes, capital flags, word codes) × zstd, bzip2, xz | first 10 MB of enwik8 | best chain: words + BWT, xz −5.7%, zstd −2.9%; bzip2 best with word codes (−5.5%); expanding to base 2/3/4 costs +3% to +48%; compressing twice never helps; plain PPMd is 10% smaller than the best xz chain | re-verified |
| [Text front end](../research/text-views/README.md): capital flags, word codes, XML headers as columns | full enwik8 | xz −5.9%, bzip2 −8.6%, PPMd −1.6%, Statico −2.1%, our CM: none | carried over |
| [Shape search](../research/stride-scan/README.md): fold the file into grids, triangles, spirals, Hilbert and Morton orders; search local rules | first MiB of 12 files | only raster and column orders win: fax page −25%, spreadsheet −23% vs xz (code-length estimates); triangles, spirals, Hilbert/Morton never win; text +17% to +35% | re-verified |
| [Article order](../research/article-order/README.md): Wikipedia pages sorted by title, size or ID | enwik8 | pages grouped by category: xz −0.65%, zstd −0.67%, PPMd −0.25%; random order +0.45% (the decoder sorts pages back by ID, so the order costs nothing) | re-verified |
| [Recompression](../research/recompression/README.md): expand a gzip, bzip2, xz or zstd file back to its content, keep a 1-byte recipe that rebuilds it byte for byte, recompress with a stronger model | dickens, first 10 MB of enwik8 | PPMd: −38% to −42% on gzip files, −17% to −22% on bzip2, xz and zstd files; xz on an xz file ±0; works only when the new model is stronger than the one that made the file. Deflate streams inside files: `enwik8.zip` rebuilt from enwik8 + 148 bytes (xz −32%, PPMd −43%); all 2,310 streams in Silesia mozilla (xz −11%) | re-verified |
| [Puzzle moves](../research/puzzle-moves/README.md): the file as the state of a Rubik-like puzzle (a torus of 1 to 4 axes); search for a short list of reversible moves to a simple state; also the whole file written as a move list and given to a standard compressor | every state of a 24-bit puzzle; first MiB of 10 files; 64 KiB and 256 KiB slices of 7 files | single-layer moves: at most 4,154 of 16,777,216 states get shorter; moves on every layer at once: xz −53% spreadsheet, −15% and −12% two scans, −8% fax page, all known layout transforms, text and executables within 0.4%; whole file as a move list: 1.5 to 9 times xz on the file, and the most regular list is the file under other names | new (2026-12-25) |
| [Transform controls](../research/transform-controls/README.md): search reshapes on random bytes and on xz output; sort a file and price the permutation | 8 MiB random, dickens.xz, dickens | random and xz output: the best of 89 measured transforms is the identity, 2 bytes larger (its header); sorted dickens takes 1,932 B but naming the arrangement costs 5.77 MB, twice xz on the original | re-verified |
| Reading the bits as k-bit symbols, hidden alphabets, base changes | Silesia, Canterbury | no gain beyond noise (one PPMd setting changed by 2.7% because its own raw result was unstable) | carried over |

## Why it works when it works (interpretation)

Every gain in this chapter comes from **making neighbours similar**: fields next to their own kind, a number next
to its prediction, a scanline next to the one above. That is exactly what a column store, PNG's row filters or a
spreadsheet format do, and it is the opposite of the formula idea in chapter 2: nothing is being *generated*,
existing structure is just made visible to a compressor that only looks backwards a short way.

Text has no fixed columns, so reordering mostly destroys the left-to-right context that strong text compressors
rely on: BWT lowers the "next-byte" entropy (H1) of Wikipedia from 3.88 to 2.80 bits per byte, yet xz output
grows by 9%. A lower entropy estimate does not guarantee a smaller file
([all 224 paired measurements](../research/large-scale/findings.md#all-paired-trials)).

[← 3 · Automata](3-dynamics.md) · [Contents](README.md) · [5 · Specialised models →](5-specialised.md)
