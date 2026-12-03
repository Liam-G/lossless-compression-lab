# Research projects

Every method in this repository, grouped by the [report](../report/README.md) chapter that discusses it. Each folder holds the code, a one-page description (verdict, question, method, results, how to run) and its measurements. Numbered experiments live in [`experiments/`](../experiments) and combined studies in [`studies/`](../studies).

## 1 · The record archive

| Project | Verdict | Evidence |
|---|---|---|
| [Arithmetic packages that include their decoder](portable-arithmetic/README.md) | no meaningful gain on real data | Best real input: Q: the record archive as an integer, −0.0022% vs zstd -19. |
| [Conditional patches after arithmetic alignment](arithmetic-references/README.md) | no meaningful gain on real data | Best real input: Q: the record archive as an integer, −0.0004% vs zstd -19. |
| [Data portraits: what high entropy looks like](data-portraits/README.md) | a Hutter Prize archive looks like random bytes at every position | Drawn as a picture, 64 KiB of the Neif archive (89 MB, an entry for the Hutter Prize) looks like 64 KiB of random bytes and like the output of xz; text, tables, a program archive and a photo all show visible texture. Scanned in 1 MiB windows, its byte statistics sit at the level pure chance gives (86 windows, mean 1.005× the chance level). A variance test finds the windows a little more uneven than random (p = 0.007), worth at most 89 bytes in total, less than the cost of describing it. xz makes every window larger. |
| [Division chain: file → number → small divisions → encoding → compression](division-chain/README.md) | exact, and never shorter than the input unless the number was built by the rule | Each step removes about 39 bits from a random-looking number but needs about 45 bits to describe; on the 89 MB Neif archive the best encoding of 219 million steps is 107 bytes larger than the archive. A planted number built from recurring factors shrinks by 70%. A sweep of 72 settings (search radius, largest prime, three step rules, honest adaptive coding) finds none that helps: the best is still 9–21% larger than each real input, while the planted number falls to 17% (when the largest prime allowed covers its factors). |
| [Matrices and cellular automata: bits → U·V ⊕ E → reverse automaton → compression](matrix-cellular/README.md) | exact, finds planted structure, adds nothing on real or compressed data | A real file's bit grid is full rank over GF(2); rank-k factors leave about half the bits to correct on compressed data; running the automaton backwards lowers the bit entropy of each block but the stored step counts make the total larger. Trying all 65,536 reversible rules of the same family saves 16–18 bits per block on real data, 6–8 bits less than naming the rule costs (the hidden rule of every planted block is found). On rendered pages, where the data really is 2-D, the automaton removes 28% of the black pixels and makes the JBIG file 2.4× larger. |

## 2 · Formulas, numbers and coincidences

| Project | Verdict | Evidence |
|---|---|---|
| [Adaptive repdigit intervals](repdigit-intervals/README.md) | no meaningful gain on real data | Best real input: Q: the record archive as an integer, −0.0006% vs zstd -19. |
| [Block programs: describe each block with the cheapest generator](block-programs/README.md) | loses to every ordinary compressor | The first kilobyte of enwik8 costs 946 bytes with mathematical generators only and 526 bytes once "copy earlier data" and "predict from context" generators are allowed, against 300 bytes for brotli, 350 for gzip and 420 for xz. On 10 MB, no real block was described better by any generator than by its own letter counts (0 of 7); 4 of 5 planted blocks were found. |
| [Census of repdigit ratios and their witness records](repdigit-census/README.md) | self-generated data only | The input is the output of our own program. |
| [Coincidence hunt](coincidence-hunt/README.md) | no coincidence exists to be found | About ten billion candidate rules were tried on 300 characters of Wikipedia. The best (2,134 bits) needs 21% more bits than gzip and 54% more than brotli; in every family the longest exact match is no longer than the bits needed to name the rule. All four planted controls are found exactly. |
| [Experiment 01 · Repdigit ratios and adaptive segmentation](../experiments/01-repdigit-segmentation/README.md) | loses on real data | Best real input: Wikipedia text, another 24 MiB, 4.5× larger vs PPMd. |
| [Experiment 02 · Near-factorization and digit concatenation](../experiments/02-near-factorization/README.md) | loses on real data | Best real input: Wikipedia text, another 24 MiB, 4.7× larger vs PPMd. |
| [Experiment 03 · Powers, generator sums and exact residuals](../experiments/03-generator-residuals/README.md) | loses on real data | Best real input: Wikipedia text, another 24 MiB, 4.7× larger vs PPMd. |
| [Experiment 04 · Irrational sums, backtracking and checkpoints](../experiments/04-irrational-checkpoints/README.md) | loses on real data | Best real input: Wikipedia text, another 24 MiB, 4.8× larger vs PPMd. |
| [Experiment 05 · Local bases and exceptional digits](../experiments/05-local-bases/README.md) | loses on real data | Best real input: Wikipedia text, another 24 MiB, 4.7× larger vs PPMd. |
| [Experiment 10 · Affine instruction chains](../experiments/10-affine-chains/README.md) | no meaningful gain on real data | Best real input: Our archived formula instructions, −0.4% vs bzip2 -9. |
| [Experiment 11 · Grammars and shared subexpressions](../experiments/11-shared-subexpressions/README.md) | wins on data derived from real data | Best: Our formula listing as text, −6.2% vs PPMd. |
| [Formula leaves, factors and grammar references](../studies/formula-factor-grammar/README.md) | planted data only | Planted control: Products hiding a repdigit factor, +53.5% vs brotli -11. |
| [Integer carries across tree boundaries](carry-trees/README.md) | no meaningful gain on real data | Best real input: Q: the record archive as an integer, −0.0044% vs zstd -19. |
| [Mixed-arity factor trees](factor-trees/README.md) | no meaningful gain on real data | Best real input: Q: the record archive as an integer, −0.0004% vs zstd -19. |
| [Prime ordinal and product coding](prime-index-trees/README.md) | no meaningful gain on real data | Best real input: Q: the record archive as an integer, +0.0110% vs zstd -19. |
| [Recursive fourth-power quotients](quartic-trees/README.md) | loses on real data | Best real input: Q: the record archive as an integer, 2.6× larger vs zstd -19. |
| [Repdigit quotients inside factor trees](repdigit-trees/README.md) | no meaningful gain on real data | Best real input: Q: the record archive as an integer, −0.0005% vs zstd -19. Planted control: Products hiding a repdigit factor, +25.3% vs brotli -11. |
| [Rules against noise, and digits of irrational numbers](rules-vs-noise/README.md) | the counting argument, measured | No family of rules reproduces compressed data, random bytes or text for longer than it costs to name the rule. Planted rule outputs are found completely. |
| [Shared formulas inside a factor tree](shared-factor-forest/README.md) | detector only | Best real input: Silesia numerical files (mr + x-ray + sao), +38.3% vs PPMd. Planted control: Products hiding a repdigit factor, −1.6% vs brotli -11. |
| [Three seeded generators plus a signed residual](generator-sums/README.md) | no meaningful gain on real data | Best real input: Q: the record archive as an integer, −0.0005% vs zstd -19. Planted control: Sums of three generators, 683× smaller vs brotli -11. |
| [Whole-file square, product and modular-square formulas](integer-formulas/README.md) | no meaningful gain on real data | Best real input: Q: the record archive as an integer, −0.0006% vs zstd -19. |

## 3 · Automata and matrix factors

| Project | Verdict | Evidence |
|---|---|---|
| [A shared clock for 8 × 8 checkerboard automata](checkerboard-orbits/README.md) | detector only | Best real input: Silesia numerical files (mr + x-ray + sao), +38.3% vs PPMd. Planted control: Stamps evolved by an automaton, −92.2% vs PPMd. |
| [Automata, factors and residual coding](../studies/automaton-factor-residual/README.md) | loses on real data | Best real input: Rendered manual: Graphviz guides, 76.7× larger vs DjVu. Planted control: 4-D noisy field from a hidden automaton, +26.3% vs brotli -11. |
| [Byte-valued cellular automata and Kronecker factors](modular-kronecker/README.md) | detector only | Best real input: Silesia numerical files (mr + x-ray + sao), +35.3% vs PPMd. Planted control: Byte orbit hiding a Kronecker product, −82.8% vs brotli -11. |
| [Experiment 06 · Reversible automata and step counts](../experiments/06-reversible-automata/README.md) | planted data only | Planted control: Matrices 1,000 automaton steps from simple, +15.0% vs PPMd. |
| [Experiment 07 · Automata and recursive GF(2) factorization](../experiments/07-recursive-gf2/README.md) | loses on real data | Best real input: Rendered manual: Graphviz guides, 16.3× larger vs DjVu. |
| [Experiment 08 · Equivalent matrix factors and error masks](../experiments/08-equivalent-factors/README.md) | loses on real data | Best real input: Silesia numerical files (mr + x-ray + sao), 2.2× larger vs PPMd. |
| [Experiment 09 · Walsh–Hadamard prediction and bit planes](../experiments/09-walsh-bitplanes/README.md) | loses on real data | Best real input: Rendered manual: Graphviz guides, 65.1× larger vs DjVu. |
| [Four-dimensional automata with noisy binary matrix factors](four-dimensional-factors/README.md) | detector only | Best real input: Silesia samba (source tarball), +0.6% vs xz -9e. Planted control: 4-D noisy field from a hidden automaton, −67.4% vs brotli -11. |
| [Hierarchical GF(2) with checkerboard evolution](hierarchical-gf2/README.md) | loses on real data | Best real input: Rendered manual: Graphviz guides, 16.2× larger vs DjVu. |
| [Jointly learning a cellular rule and the matrix of its prediction errors](learned-cellular-rules/README.md) | detector only | Best real input: Video clip 3 (grayscale frames), +55.2% vs H.264 lossless. Planted control: Field from a hidden cellular rule, −64.2% vs gzip -9. |
| [Reversible 3D automata before GF(2) panel coding](tensor-orbits/README.md) | detector only | Best real input: Silesia numerical files (mr + x-ray + sao), +31.4% vs PPMd. Planted control: 3-D field from a hidden automaton + low rank, −60.9% vs brotli -11. |

## 4 · Preprocessing: making data more compressible

| Project | Verdict | Evidence |
|---|---|---|
| [Article order: does sorting Wikipedia pages help?](article-order/README.md) | under 1% | Grouping the enwik8 pages by their first category makes xz 0.65% and PPMd 0.25% smaller; sorting by title helps even less; a random order makes everything 0.4–0.5% larger. The decoder can undo the order for free (it sorts pages back by their ID). |
| [Experiment 13 · Burrows–Wheeler transform and prediction](../experiments/13-bwt-prediction/README.md) | loses on real data | Best real input: Wikipedia text, 24 MiB, 4.7× larger vs PPMd. |
| [Formula columns: numbers a table computed from its other columns](formula-columns/README.md) | wins on real data | Three columns of the forest-cover table were computed by an illumination formula. Storing the formula and its small errors makes the 24 MiB table **25.7% smaller** with the best layout and xz, and pieces of the table that were never looked at **19% to 22% smaller** with CM3 told the columns, our strongest compressor for tables. |
| [Formula search: let the computer find which columns were computed from which](formula-search/README.md) | wins on real tables whose columns were computed from each other | On 191 real tables that the code had never seen, the search kept formulas in 133. The whole set got **10.1% smaller** with xz (best layout of columns); a lookup of past values without a formula gives 2.7%, and the same re-coding without a formula makes it 1.0% larger. With CM3, our strongest compressor, the 133 tables get 10.9% smaller (−17.0% where a formula is exact, −2.5% where all are estimates). Nobody told it that a baseball ERA is 27 runs per out, that weight is body-mass index times height squared, or that a flight arrives at its schedule plus its delay. |
| [Hints: give the compressor the formula's guess instead of replacing the cell](hints/README.md) | a better way to use formulas that are only approximately right, and on a long table much better | The cell stays as it is, and the formula's guess is given to our context mixer as a free *hint* that the decoder computes by itself. On the full 24 MiB forest-cover table the formulas found automatically then save **20.7% instead of 6.9%**, more than our hand-written formula (18.2%); this table was used to design the method. Moving each guessed column next to its inputs, without hints, gives 7.2% of that, and does nothing for the old way (−6.6%). On a 24 MiB electricity table not used to design hints (its old-way result was already known), the formula found in its first 2 MiB gives **−6.5%** where the old way made the table 1.9% larger: moving the column gives 4.9 points, but only while the cell stays (ranks in that order: +1.4%), and the hint adds 1.6. On 133 held-out tables of at most 2 MiB (code frozen first; the fourth use of these tables) hints give **−12.1% against −10.9%** (−11.2% with the columns in the same order): −18.2% against −17.1% where a formula is exact, −3.9% against −2.6% where the formulas are only estimates. On the development tables the two ways were level. Keeping the smallest of three archives (as it is, hints, ranks; the choice added after the run): **−12.6%**. |
| [Local integer grids and bit-plane residuals](lattice-prediction/README.md) | wins on real data | Best: NOAA weather records 1990, −46.4% vs PPMd. Planted control: Distances along a random planar walk, −45.8% vs brotli -11. |
| [Recompression: expand compressed data, then compress it better](recompression/README.md) | works on already-compressed data, exactly when the original compressor was weaker than yours | A gzip file of Wikipedia text is about 8 bits per byte and no compressor shrinks it. Expanded back to the text (2.7× larger) plus a 1-byte recipe that rebuilds the gzip file byte for byte, PPMd stores it **38–42% smaller**. Files made by bzip2, xz or zstd shrink 17–22% the same way. When the new compressor is not stronger than the original one, the gain is zero or negative. The Hutter record archive was made by the strongest model there is, so this route makes it larger. The same holds inside real files: the official `enwik8.zip` download is rebuilt bit for bit from *enwik8* and a **148-byte** recipe, and every one of the 2,310 ZIP/JAR streams in Silesia *mozilla* is rebuilt too (the file becomes 13% longer, its xz archive **11% smaller**). |
| [Recurrences: formulas that may use the row above](recurrences/README.md) | wins on real tables, and keeps its gain with our strongest compressor; most of it is plain differences | The formula search, allowed to use the previous row as well, was run on 122 held-out tables (under 900 kB and 30 columns; code frozen first, but these tables had been used once before by the formula search). The total got **13.1% smaller** with xz, against 10.4% for formulas inside the row. On the 57 tables where the row above was used, CM3 told the columns gets **14.6% smaller**, against 7.2% inside the row. Plain differences from the row above give about two thirds of the extra gain (CM3 −12.0%), searched recurrences such as the running total `position = distance + prev(position)` the rest. |
| [Reshape tournament: 381 reversible chains × 3 compressors](reshape-tournament/README.md) | small gains for weak compressors only | On the first 10 MB of enwik8 the best chain (word codes, then BWT) makes xz 5.7% and zstd 2.9% smaller. Nothing comes close to a strong model: plain PPMd is 10% smaller than the best xz chain. Expanding the data (base 2, 3, 4) or compressing twice never helps. |
| [Shape search: fold the bytes into a shape and look for a local rule](stride-scan/README.md) | finds every planted program; on real files only plain grids help | Planted programs (an LFSR, rule 30, rule 110, an x XOR y image) are found and described in 24–287 bytes. On real files the only shapes that win are ordinary rasters and columns: the fax page (−25% vs xz, estimate) and a spreadsheet (−23%). Triangles, spirals, Hilbert and Morton orders and formula-defined walks never win. Text has no shape (+17% to +35% vs xz). |
| [Shared-factor trees: hidden units in table columns](shared-factors/README.md) | finds real hidden units, but they are rare | One number m, shared by a whole column, splits every value as v = o + m·q + r, and the parts are split again. On 191 held-out tables (code frozen first; their formulas had been read before), 9 kept such a factor and none of 191 copies with noise added did. Found unaided: grams that were ounces (×28.35), kilograms that were half pounds, a phone tariff, prices that were binary floating point. On those 9 tables CM3 gets 3.2% smaller (powers of ten and differences alone: 0.2%); over all 191 tables xz gains 0.05 points. |
| [Text fields, BWT and move-to-front](text-views/README.md) | loses on real data | Best real input: Wikipedia text, another 24 MiB, +46.1% vs PPMd. |
| [Transform controls: what reshaping can and cannot do](transform-controls/README.md) | controls | On random bytes and on already-compressed data no reshape helps; the price of a permutation always eats what sorting saves; re-reading bits in a different symbol size makes normal files larger. When data really is hidden inside a bigger alphabet (hex, base64, UTF-16), undoing it is found and saves 1–31%. |

## 5 · Specialised models

| Project | Verdict | Evidence |
|---|---|---|
| [Distance matrices reconstructed from landmarks](distance-geometry/README.md) | wins on data derived from real data | Best: Distances between 4,600 real places, −77.0% vs xz -9e. Planted control: Distances along a random planar walk, −82.3% vs brotli -11. |
| [Experiment 12 · Relative compression](../experiments/12-relative-patches/README.md) | loses on real data | Best real input: Wikipedia text, another 24 MiB, 7.1× larger vs PPMd. |
| [Experiment 14 · Sparse residual coding](../experiments/14-sparse-residuals/README.md) | loses on real data | Best real input: Silesia numerical files (mr + x-ray + sao), +85.6% vs PPMd. |
| [Experiment 15 · Regenerating binary regions](../experiments/15-binary-regions/README.md) | loses on real data | Best real input: Silesia mozilla (Firefox binaries), 2.6× larger vs xz -9e. |
| [Experiment 16 · Joint selection of compression methods](../experiments/16-joint-selection/README.md) | loses on real data | Best real input: Wikipedia text, another 24 MiB, 5.9× larger vs PPMd. |
| [Integer lifting and color differences](reversible-wavelets/README.md) | loses on real data | Best real input: Photo 3 (RGB), +53.2% vs JPEG XL. |
| [Motion and spatial residuals on grayscale frame sequences](motion-residuals/README.md) | loses on real data | Best real input: Video clip 3 (grayscale frames), +45.6% vs H.264 lossless. |
| [Raster shape search with an actual range-coded archive](shape-context/README.md) | loses on real data | Best real input: Silesia numerical files (mr + x-ray + sao), +46.4% vs PPMd. |
| [Reference copies, local formulas and interval selection](../studies/reference-formula-intervals/README.md) | loses on real data | Best real input: NumPy release given the previous one, 8.7× larger vs xz -9e. |
| [Repeated glyphs and an exact bitmap residual](glyph-residuals/README.md) | wins on real data | Best: Rendered manual: Graphviz library, −8.5% vs DjVu. |

## 6 · Text compressors

| Project | Verdict | Evidence |
|---|---|---|
| [BWT lab: sort first, then model](bwt-lab/README.md) | helps weak models, loses to context mixing | On the first 10 MB of enwik8 the best BWT pipeline costs 2,390,774 bytes, against 2,222,042 for our first context mixer on the raw text and about 2.0 MB for CM3. Telling the decoder which letters follow (via count headers) never pays. |
| [CM3 context mixing](context-mixer/README.md) | wins on real data | Best: Wikipedia text, 24 MiB, −10.8% vs PPMd. |
| [Grammar probes: where does Statico lose to GLZA?](grammar-probes/README.md) | better rule choice helps; better symbol coding helps less than hoped | Choosing grammar rules the way GLZA does takes Statico on enwik8 from 26,346,968 to 23,774,125 bytes (−9.8%, now better than xz). Better coding of the rule numbers alone would give about −8% (24.3 MB); both together about 22.05 MB (estimate). GLZA itself reaches 20.07 MB, and our context mixer 17.81 MB. |
| [Statico M1 grammar compressor](statico/README.md) | loses on real data | Best real input: Silesia nci (chemical database), +16.4% vs xz -9e. |
| [Wikipedia page order, algebraic templates and primed context mixing](wiki-structures/README.md) | wins on real data | Best: Wikipedia text, another 24 MiB, −5.7% vs PPMd. |

## Build

```sh
make -C research -j4        # native code used by the benchmark
make -C research lab         # tools of the recovered lab experiments
python3 research/test.py     # tests
```

Measurements and how to repeat them: [benchmark runner](large-scale/README.md) · [methods](../report/methods.md).
