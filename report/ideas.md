# Every idea we tried

One line per idea (a few small probes are grouped), grouped by chapter. **Verdict** compares with the best standard tool on the same bytes
(see [methods](methods.md)). **Where**: a folder in this repository (runnable) or "notes only" (the original
tsv); the code
depended on third-party archives or GPL sources that are not redistributed).

Symbols: ✅ beats the best standard tool on real data · ➖ ties or wins only on its own planted data ·
❌ loses on real data · 🔬 detector or measurement tool, not a compressor.

## 1 · Formulas, numbers and coincidences

| Idea | Where | Tested on | Result | Verdict |
|---|---|---|---|---|
| *d* = repdigit / repdigit | [repdigit-census](../research/repdigit-census/README.md) | every *d* < 2²⁸ | 974 of 268 million numbers get shorter, none by 16 bits | ❌ |
| Census tables and witnesses rebuilt from the enumerator | [repdigit-census](../research/repdigit-census/README.md) | our own enumerator output | 15–48 B + program; shuffled records lose the gain | ➖ self-generated |
| Repdigit ratio as a leaf of a factor tree, shared recipes | [shared-factor-forest](../research/shared-factor-forest/README.md), [repdigit-trees](../research/repdigit-trees/README.md) | planted products; Q; numerical | planted −1.6% vs xz; no gain on real data | ➖ |
| Repdigit ratios with adaptive segments (exp. 01) | [experiments/01](../experiments/01-repdigit-segmentation/README.md) | plants; Wikipedia | 3.8× xz on Wikipedia | ❌ |
| Repdigit intervals with movable boundaries | [repdigit-intervals](../research/repdigit-intervals/README.md) | Q | −86 B of 97 MB | ❌ |
| Near-factorization and digit concatenation (exp. 02) | [experiments/02](../experiments/02-near-factorization/README.md) | plants; Wikipedia | loses to zstd even on its plant | ❌ |
| Powers and generator sums with residuals (exp. 03), three-generator sums | [experiments/03](../experiments/03-generator-residuals/README.md), [generator-sums](../research/generator-sums/README.md) | plants; Q; Wikipedia | planted 25 MB → 37 kB; Q +18 B | ➖ |
| Sums of irrational numbers with checkpoints (exp. 04) | [experiments/04](../experiments/04-irrational-checkpoints/README.md) | plants; Wikipedia | 4.1× xz on Wikipedia | ❌ |
| Local number bases (exp. 05); Q in all bases 2–257 | [experiments/05](../experiments/05-local-bases/README.md); notes only (report 080) | plants; Q | best base still larger than Q | ❌ |
| Exact formula for enwik7 / enwik9 as one integer | notes only (reports 002–003) | enwik7, enwik9 | correction is 79,999,935 of 80,000,000 bits | ❌ |
| Whole-integer formulas (squares, products, modular squares) | [integer-formulas](../research/integer-formulas/README.md) | Q | −136 B | ❌ |
| Factor trees: split cofactors, recurse | [factor-trees](../research/factor-trees/README.md), [carry-trees](../research/carry-trees/README.md) | Q | +27 to +31 B; with factor 12: −3,772 B | ❌ |
| Recursive prime trees: add, factor, index, repeat (optimal tree for every 24-bit number) | [prime-index-trees](../research/prime-index-trees/README.md#the-recursive-version-add-factor-index-repeat) | random, xz, Q, text, planted | +2 bits per word; planted −27% | ❌ |
| Prime-index trees | [prime-index-trees](../research/prime-index-trees/README.md) | Q | literal root wins | ❌ |
| Recursive fourth-power quotients | [quartic-trees](../research/quartic-trees/README.md) | Q | 2.6× larger | ❌ |
| Division chains (219 million divisions), 72 settings | [division-chain](../research/division-chain/README.md); notes (reports 023–026) | Neif, samples | inversion exact; no pattern pays | ❌ |
| Learned finite-field recurrences, modular differences, periodic edits | notes only (reports 133, 135, 136) | Q windows | no fit; planted rules found | ❌ |
| Affine instruction chains (exp. 10) | [experiments/10](../experiments/10-affine-chains/README.md) | our archived instruction stream | 0.6% larger than bzip2 -9 | ➖ |
| Shared subexpressions, expression DAG (exp. 11) | [experiments/11](../experiments/11-shared-subexpressions/README.md) | our formula listing | 5.3× xz as an archive; its transform gives PPMd −6.2% | ➖ |
| Coincidence hunt: any rule matching 300 characters | [coincidence-hunt](../research/coincidence-hunt/README.md) | enwik8 Anarchism article | best "win" is ASCII layout, worse than letter statistics | ❌ |
| Rules recreating noise (automata, XOR pairs, LFSRs) | [rules-vs-noise](../research/rules-vs-noise/README.md) | xz/PPMd output, random | bits found = bits to name the rule | 🔬 counting argument |
| Digits of √2, √3, √5, e, π and their sums | [rules-vs-noise](../research/rules-vs-noise/README.md) | text, xz output, random | 26 bits found vs 26 bits to name the position | 🔬 counting argument |
| Block-by-block generator programs | [block-programs](../research/block-programs/README.md) | first 1 KB of enwik8 | 946 B (math only), 526 B (with copies) vs brotli 300 B | ❌ |
| Transform search on random and already-compressed data | [transform-controls](../research/transform-controls/README.md) | 8 MiB random; xz output of dickens | nothing helps | 🔬 control |
| Price of a permutation (sorted bytes + the permutation) | [transform-controls](../research/transform-controls/README.md) | dickens | the permutation costs more than sorting saves | 🔬 control |
| Re-reading bits as k-bit symbols, hidden alphabets, base change | [transform-controls/alphabet](../research/transform-controls/alphabet) | Silesia, Canterbury | no gain beyond noise | ❌ |

## 2 · Automata and matrix factors

| Idea | Where | Tested on | Result | Verdict |
|---|---|---|---|---|
| Reversible automata with stored step counts (exp. 06) | [experiments/06](../experiments/06-reversible-automata/README.md) | plants | finds planted steps | ➖ |
| Automaton + recursive GF(2) factorization (exp. 07) | [hierarchical-gf2](../research/hierarchical-gf2/README.md) | plants; rendered manual | 16× DjVu on the manual | ❌ |
| Equivalent factor bases (exp. 08) | [experiments/08](../experiments/08-equivalent-factors/README.md) | plants; numerical | 2.1× xz | ❌ |
| Walsh–Hadamard bit planes (exp. 09) | [experiments/09](../experiments/09-walsh-bitplanes/README.md) | plants; manuals | 65× DjVu | ❌ |
| 3-D automata + matrix panels | [tensor-orbits](../research/tensor-orbits/README.md) | planted volume; numerical, samba, MR | planted −61%; real +26% to 3.2× | ➖ |
| 4-D automata + bit factors | [four-dimensional-factors](../research/four-dimensional-factors/README.md) | planted field; numerical, samba | real +37% to +56% | ➖ |
| Byte-valued orbits + Kronecker factors | [modular-kronecker](../research/modular-kronecker/README.md) | planted panels; numerical | planted −82%; real +28% | ➖ |
| Learning the cellular rule and residual basis jointly | [learned-cellular-rules](../research/learned-cellular-rules/README.md) | planted field; 3 video clips | planted −62%; video +34% (transform then xz) to 2.5× (own coder) H.264 | ➖ |
| One shared automaton clock per page | [checkerboard-orbits](../research/checkerboard-orbits/README.md) | planted; numerical | real +38% vs PPMd | ➖ |
| Checkerboard automaton on 11 million 8-byte matrices of Neif | notes only (reports 004–005) | Neif | lower bit entropy, archive 4% larger | ❌ |
| GF(2) grids, all 65,536 cellular rules | [matrix-cellular](../research/matrix-cellular/README.md); notes (reports 028–031) | Neif, samples | no gain | ❌ |

## 3 · Reshaping data for a standard compressor

| Idea | Where | Tested on | Result | Verdict |
|---|---|---|---|---|
| Route each field of a record to its own stream | [lattice-prediction](../research/lattice-prediction/ragged-rows.md) | NOAA weather, Covertype | forest cover −30% vs the best standard tool; NOAA weather −42% to −47% vs xz | ✅ |
| Integer lattice prediction, separated bit planes | [lattice-prediction](../research/lattice-prediction/README.md) | Silesia numerical | −10.6% vs xz -9e | ✅ |
| Scanline XOR + quadtree of empty regions | [checkerboard-orbits/bitmap-trees](../research/checkerboard-orbits/bitmap-trees.md) | 4 rendered manuals | −33% to −39% for zstd, but 4–6× DjVu | ❌ |
| Stride scan: find the row width of a file | [stride-scan](../research/stride-scan/README.md) | Silesia, Canterbury | finds widths in images and tables | 🔬 |
| Shape search: fold into shapes, walk in formula orders | [stride-scan](../research/stride-scan/README.md) | first MiB of 12 files | only raster and column-major orders win (fax, spreadsheet) | ➖ |
| Puzzle moves: a file as the state of a Rubik-like puzzle, described by a simple state plus a list of moves | [puzzle-moves](../research/puzzle-moves/README.md) | every state of a 24-bit puzzle; first MiB of 10 files | at most 4,154 of 16,777,216 states get shorter; moves on every layer at once are the known layout transforms (xz −8% to −53% on four files) | ➖ |
| A whole file as a move list, then a standard compressor | [puzzle-moves](../research/puzzle-moves/README.md) | 64 KiB and 256 KiB slices of 7 files | the list is 1.5 to 9 times xz on the file; the most regular list is the file under other names and ends just above it | ❌ |
| Reversible text views: BWT, MTF, spelling, field normalisation | [text-views](../research/text-views/README.md) | Wikipedia | helps gzip and zstd, hurts xz | ❌ |
| Tournament: 381 reversible reshape chains × 3 compressors | [reshape-tournament](../research/reshape-tournament/README.md) | 10 MB of enwik8 | best: words + BWT, xz −5.7% | ➖ |
| Capital-letter flags, word codes, header columns | [text-views](../research/text-views/README.md) (textfront) | enwik8 | xz −5.9%, bzip2 −8.6%, CM none | ➖ helps weak back ends |
| **Recompression**: open gzip, ZIP, JAR, PDF or PNG streams, keep a recipe, compress again | [recompression](../research/recompression/README.md) | enwik8.zip, mozilla, 5 PDFs, icons | enwik8.zip −41% (PPMd), −51% (CM3); PDFs −20% to −47% (xz) | ✅ |
| **Formula columns**: three columns regenerated by the illumination formula | [formula-columns](../research/formula-columns/README.md) | forest cover | xz −18% to −26%; CM3 with columns −18% on 24 MiB (past values without a formula: −16%), −19% to −22% on unseen 2 MiB pieces (−5% to −6%) | ✅ |
| **Formula search**: formulas between the columns of any table, found by the program | [formula-search](../research/formula-search/README.md) | 191 unseen tables | formulas kept in 133; total −10.1% with xz (lookup control −2.7%); with CM3 on those 133: −10.9% (exact formulas −17%); 9 of 191 shuffled tables keep one | ✅ |
| **Recurrences**: the same search, also over the row above | [recurrences](../research/recurrences/README.md) | 122 held-out tables | xz −13.1% (inside the row −10.4%); CM3 on the 57 tables that use it −14.6% (−7.2%; plain differences alone −12.0%); 2 of 122 shuffled tables keep one | ✅ |
| **Shared-factor trees**: one factor for a whole column, split again (v = o + m·q + r) | [shared-factors](../research/shared-factors/README.md) | 191 held-out tables, an electricity table | hidden units in 9 tables (ounces, half pounds, binary floats), 0 of 191 noisy copies; CM3 −3.2% on those 9; −0.4% on a 24 MiB electricity table | ➖ rare |
| **Hints**: the formula's guess read by the context mixer beside the cell, computed again by the decoder | [hints](../research/hints/README.md) | 133 held-out tables; forest cover and electricity, 24 MiB | held-out −12.1% (cells replaced by ranks −10.9%; the smallest of the three −12.6%); forest −20.7% (ranks −6.9%, hand-written formula −18.2%; development); electricity −6.5% (ranks +1.9%, in the same column order +1.4%; moving the column alone −4.9%) | ✅ |
| Table layout found automatically | [lattice-prediction](../research/lattice-prediction/README.md#automatic-schema) | 3 tables, 8 controls | tables: xz −41% to −54%; controls unchanged | ✅ |
| Article reordering | [article-order](../research/article-order/README.md) | enwik8 | category order −0.25% to −0.67% | ➖ |
| xz option search (lc/lp/pb, x86 filter) | notes only | Silesia | small per-file gains | ➖ |
| Grammar from arithmetic (split, multiply, remainder, references) | notes only (report 119) | random, xz output, planted products | random +15 B; planted −58% | ➖ |
| Line grammar with backward references and edits | notes only (report 126) | FX2 text tape | — | ❌ |
| Byte-pair tokens ranked by frequency | notes only (report 144) | enwik9 | — | ❌ |

## 4 · Specialised models

| Idea | Where | Tested on | Result | Verdict |
|---|---|---|---|---|
| Glyph dictionary + exact page residual | [glyph-residuals](../research/glyph-residuals/README.md) | 5 rendered manuals | −8.5% to +3.3% against DjVu on clean pages (the −52% on Valgrind was a dot pattern); +25% on a noisy scan | ➖ level with DjVu |
| Pixel contexts in CM3 | [context-mixer](../research/context-mixer/README.md#pixels-in-the-model-instead-of-tiles) | fax page, 5 manuals, noisy scan | a third of tiles + CM3; −2% vs DjVu on the fax page; +10% to +21% on clean rendered pages | ✅ on the real scan |
| Raster shape context (fax) | [shape-context](../research/shape-context/README.md) | Canterbury ptt5 | 28,037 B: beats Group 4 (32,344) and xz, loses to JBIG (25,917) and DjVu (22,490) | ❌ vs the right tool |
| Distances from landmark columns | [distance-geometry](../research/distance-geometry/README.md) | distances between 4,600 real places | −77% vs xz | ✅ derived data |
| Reversible colour transform + wavelets | [reversible-wavelets](../research/reversible-wavelets/README.md) | 3 photos | +2.3% to +19% vs the best tool with xz or brotli after the transform (own coder +53% to +87%) | ❌ |
| Motion vectors + spatial prediction | [motion-residuals](../research/motion-residuals/README.md) | 3 video clips | +13% to +28% vs H.264 lossless with xz or PPMd after the transform (own coder +46% to 2.1×) | ❌ |
| Patches against the previous software release | [arithmetic-references](../research/arithmetic-references/README.md) | NumPy, Mesa updates | +16% to +23% vs xz | ❌ |
| Regenerate ELF headers, local formulas (exp. 15) | [experiments/15](../experiments/15-binary-regions/README.md) | Firefox binaries | 2.6× xz | ❌ |
| Per-interval method selection (exp. 16) | [experiments/16](../experiments/16-joint-selection/README.md) | rendered manual | 1.7× xz | ❌ |
| Relative patches (exp. 12) | [experiments/12](../experiments/12-relative-patches/README.md) | Wikipedia vs Wikipedia | 2.3× xz | ❌ |
| BWT + prediction (exp. 13), sparse residual coding (exp. 14) | [experiments/13](../experiments/13-bwt-prediction/README.md), [14](../experiments/14-sparse-residuals/README.md) | Wikipedia; numerical | 4× and 1.8× xz | ❌ |

## 5 · Text compressors on enwik8

| Idea | Where | Tested on | Result | Verdict |
|---|---|---|---|---|
| Statico M1 grammar | [statico](../research/statico/README.md) | enwik8, Silesia | 26.35 MB vs xz 24.70 | ❌ |
| GLZA-style rule scoring | [grammar-probes](../research/grammar-probes/README.md) | enwik8 | 23.77 MB | ✅ vs xz, ❌ vs PPMd |
| Better symbol coding for the grammar | [grammar-probes](../research/grammar-probes/README.md) | enwik8 | about −8% | ➖ |
| BWT + context mixing | [bwt-lab](../research/bwt-lab/README.md) | 10 MB of enwik8 | 2.39 MB vs ~2.0 MB for raw-text CM | ❌ |
| Context mixing CM → CM2 → CM3 | [context-mixer](../research/context-mixer/README.md) | enwik8 | **17,752,803 B** | ✅ beats paq8l, PPMd, xz |
| LSTM as an extra predictor (with learning-rate decay) | [context-mixer](../research/context-mixer/README.md) | enwik8 | −1.3% at 100 MB | ✅ |
| Best of 32 earlier matches ("longest block") | [context-mixer](../research/context-mixer/README.md) | enwik8 | −0.91% | ✅ |
| Learned second mixing layer, second match model, word stems | [context-mixer](../research/context-mixer/README.md) | enwik8 | −0.57% | ✅ |
| Column contexts: tell the model the field and the row above | [context-mixer](../research/context-mixer/README.md#columns-in-the-model-instead-of-a-table-transform) | 3 tables, enwik8 | tables −16% to −43%; enwik8 −0.33% | ✅ |
| Generators (π digits, patterns) as mixer inputs | notes only | 3 MB of enwik8 | +150 B and +15 B (worse) | ❌ |
| Wikipedia structure: page order, templates, primed CM3 members | [wiki-structures](../research/wiki-structures/README.md) | 2 × 24 MiB of Wikipedia | 5.31 MB vs xz 6.64 | ✅ vs xz |

## 6 · The record archive

| Idea | Where | Tested on | Result | Verdict |
|---|---|---|---|---|
| Portable Q packages V8 → V15 (ELF, weights rebuilt inside 12Q) | [portable-arithmetic](../research/portable-arithmetic/README.md) | Q | −73,220 B (0.075%) incl. decoder | ✅ tiny |
| Conditional coding against the exact record archive | [arithmetic-references](../research/arithmetic-references/README.md) | Q | 46 B + the 97 MB reference | ➖ |
| Article-order descriptors (AOR4–7, AOG1, AOH1) | notes only (reports 040–047) | FX2 page order | order in 39 kB | ➖ |
| Dictionary reconstruction (DCR3–7) | notes only (reports 048–052) | FX2 lexicon | 19,353 B given the Neif dictionary | ➖ |
| Executable prefix models (PNR4–7, ELF, libm) | notes only (reports 053–056, 060, 064) | FX2 prefix, math library | a few kB | ➖ |
| Re-encoding model weights (INT4 tensors, QWX7/8) | notes only (reports 015–020, 101) | FX2/Neif weights | Q: part of −73 kB; Neif: all larger | ➖ |
| Reproduce Q by re-running FX2 on enwik9 | notes only (report 058) | enwik9 | 92.78 MB package, full run unverified | 🔬 |
| Rank, URL, link-target and title predictors in Neif | notes only (reports 091–118) | Neif windows | 150–560 B per experiment | ➖ |
| Link titles from decoded page-title affixes | notes only (report 131) | FX2 link tail | −111,826 B of 2.47 MB (PPMd archive) | ✅ component |
| Articles reordered by topic | notes only (report 105) | Neif text band | +525,442 B | ❌ |
| Engineering the FX2 transformer (memory, parallel rows, determinism) | notes only (reports 059–079) | FX2 | runtime studies, no size change | 🔬 |
