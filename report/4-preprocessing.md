# 4 · Preprocessing: making data more compressible

**Question.** Instead of compressing data directly, apply a reversible transform $T$ that makes it *more
compressible*, then hand $T(x)$ to an ordinary compressor $C$. When does

$$
L(T) + |C(T(x))| \;<\; |C(x)|
$$

hold, and for which compressors? [Chapter 0](0-mission-and-theory.md#4-preprocessing-making-data-more-compressible)
predicts two things: a transform can only *expose* structure that is already there (Kolmogorov complexity does
not drop), and the exposure matters less the stronger the compressor.

**Short answer.** **Both predictions hold.** Transforms that match how the data was made (one stream per field in
weather records and tables, prediction from neighbours in numerical grids, XOR with the row above in scanned pages)
cut the size by 10–47% for gzip, bzip2 and xz. The same transforms gain much less, or lose, for PPMd and for our
context mixer CM3, which already model that structure. On prose every transform helps gzip a little and makes
stronger compressors worse. Entropy estimates often move in the opposite direction from the final size.
Shuffling the structure away (the controls) removes the gain.

## The ladder: the same transform, weak to strong compressors

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/ladder-dark.svg"><img alt="Dot chart. For each transform and input, the change in compressed size for gzip, bzip2, xz, PPMd and our context mixer CM3. Gains are largest for gzip and shrink toward the stronger compressors." src="figures/ladder-light.svg"></picture>

*Each row is one reversible transform on one input. Grey dots: ordinary compressors from weak (light) to strong
(dark); blue diamond: our context mixer CM3. Every transform stream was inverted and compared with the original;
every compressed size except CM3's (an exact coding cost) was decoded and compared.*

<!-- BEGIN LADDER-TABLE -->
| Input | Transform | H₀ before → after | adaptive order 2 before → after | gzip -9 | bzip2 -9 | xz -9e | PPMd | CM3 (ours) |
|---|---|---:|---:|---:|---:|---:|---:|---:|

*Each cell: change in compressed size when the tool gets the transformed stream instead of the original (negative = more compressible). Entropies in bits per original byte.*
<!-- END LADDER-TABLE -->

## Same compressor before and after (gzip, zstd, xz)

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/reshape-dark.svg"><img alt="Grouped bar chart of the change in compressed size after reshaping, for gzip, zstd and xz. NOAA 1990 and 2020 weather fields: about minus 42 to 47 percent with every compressor. Forest-cover table: minus 35 to 38 percent. Silesia numerical with lattice prediction: minus 24 percent for gzip and zstd, minus 10 percent for xz. Scanned manual with scanline XOR and quadtree: minus 32 to 39 percent. Wikipedia BWT views: minus 8 percent gzip, minus 3 percent zstd, plus 9 percent xz. Silesia webster: no change. Silesia nci: minus 26 percent gzip, minus 12 zstd, minus 0.5 xz. Control nci with characters shuffled within rows: minus 6 to 7 percent. Control manual with shuffled scanlines: plus 27 to 34 percent." src="figures/reshape-light.svg"></picture>

*Same compressor and settings on the original bytes and on the reshaped stream (which includes everything needed
to undo the reshape). Every pair decoded byte-exact. Carried over; the underlying archives were re-verified in the
rerun.*

## The idea in one picture

```mermaid
flowchart LR
    R["records:<br/>ID,DATE,ELEMENT,VALUE,FLAGS<br/>ID,DATE,ELEMENT,VALUE,FLAGS<br/>…"] --> S["reversible reshape"]
    S --> F1["stream of IDs"]
    S --> F2["stream of dates"]
    S --> F3["stream of values"]
    S --> F4["stream of flags"]
    F1 & F2 & F3 & F4 --> C["the same standard compressor"]
```

A general compressor looks for repeats in a one-dimensional byte stream. Records interleave unrelated fields,
so each field's regularity is broken up. Putting each field next to its own kind (or predicting a number from the
one above it) hands the compressor a stream whose repeats are near each other.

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

## What else was tried

| Experiment | Data | Result | Status |
|---|---|---|---|
| [Reshape tournament](../research/reshape-tournament/README.md): 381 reversible chains (BWT, MTF, delta, bit planes, base 2/3/4 expansion, transposes, capital flags, word codes) × zstd, bzip2, xz | first 10 MB of enwik8 | best chain: words + BWT, xz −5.7%, zstd −2.9%; bzip2 best with word codes (−5.5%); expanding to base 2/3/4 costs +265–275%; compressing twice never helps | carried over (rerun in progress) |
| [Text front end](../research/text-views/README.md): capital flags, word codes, XML headers as columns | full enwik8 | xz −5.9%, bzip2 −8.6%, PPMd −1.6%, Statico −2.1%, our CM: none | carried over |
| [Shape search](../research/stride-scan/README.md): fold the file into grids, triangles, spirals, Hilbert and Morton orders; search local rules | first MiB of 12 files | only raster and column orders win: fax page −25%, spreadsheet −23% vs xz (code-length estimates); triangles, spirals, Hilbert/Morton never win; text +17% to +35% | carried over (rerun in progress) |
| [Article order](../research/article-order/README.md): Wikipedia pages sorted by title, size or ID | enwik8 | pages grouped by category: xz −0.65%, zstd −0.67%, PPMd −0.25%; random order +0.45% (the decoder sorts pages back by ID, so the order costs nothing) | carried over (rerun in progress) |
| [Transform controls](../research/transform-controls/README.md): search reshapes on random bytes and on xz output | 8 MiB random, dickens.xz | xz output of dickens: best of 176 measured transforms is 2 bytes larger than no transform | carried over (rerun in progress) |
| Reading the bits as k-bit symbols, hidden alphabets, base changes | Silesia, Canterbury | no gain beyond noise (one PPMd setting changed by 2.7% because its own raw result was unstable) | carried over |

## Why it works when it works (interpretation)

Every gain in this chapter comes from **making neighbours similar**: fields next to their own kind, a number next
to its prediction, a scanline next to the one above. That is exactly what a column store, PNG's row filters or a
spreadsheet format do, and it is the opposite of the formula idea in chapter 2: nothing is being *generated*,
existing structure is just made visible to a compressor that only looks backwards a short way.

Text has no fixed columns, so reordering mostly destroys the left-to-right context that strong text compressors
rely on: BWT lowers the "next-byte" entropy (H1) of Wikipedia from 3.88 to 2.80 bits per byte, yet xz output
grows by 9%. A lower entropy estimate does not guarantee a smaller file
([all 178 paired measurements](../research/large-scale/findings.md#all-paired-trials)).

[← 3 · Automata](3-dynamics.md) · [Contents](README.md) · [5 · Specialised models →](5-specialised.md)
