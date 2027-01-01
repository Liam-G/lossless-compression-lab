# What did not work

The paper covers the part of this project that held up. Before it came about sixty other attempts, most of them on one question: can a file that is
*already compressed*, such as the 97 MB record archive of the Hutter Prize, be made smaller by finding a formula, an automaton or a rule that generates it?

The short answer is no, and Section 7 of the paper says why. The best match among *G* unrelated rules is about log2 *G* bits long, and
naming the rule costs log2 *G* bits.

Code, data and write-ups are in the notebook at commit [`220fcaf`](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf), with
[one line per idea](https://github.com/Liam-G/lossless-compression-lab/blob/220fcaf/report/ideas.md). This page is the summary.

| Attempt | Tested on | Result | Notebook |
|---|---|---|---|
| Whole-number formulas, sums of powers, quotients of repdigits | record archive | −136 bytes of 97 MB at best, program not counted | [integer-formulas](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/integer-formulas), [repdigit-intervals](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/repdigit-intervals) |
| Trees of factors and prime indices | random data, record archive, text | about +2 bits per 24-bit word | [prime-index-trees](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/prime-index-trees) |
| Digits of √2, √3, √5, e, π and their sums | text, xz output, random | 26 bits found, 26 bits to name the position | [rules-vs-noise](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/rules-vs-noise) |
| Any small rule for 300 characters, with corrections | an article of enwik8 | worse than plain letter statistics | [coincidence-hunt](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/coincidence-hunt) |
| Cellular automata with matrix factors, 2 to 4 dimensions | numerical data, medical images, video | planted data found; real data 26% larger to 3.2 times as large | [tensor-orbits](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/tensor-orbits), [learned-cellular-rules](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/learned-cellular-rules) |
| Reversible rewriting of text before a context mixer | enwik8 | helps xz and bzip2 by 6% to 9%, the mixer not at all | [text-views](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/text-views) |
| Colour transforms, wavelets, motion vectors | 3 photos, 3 video clips | 2% to 28% larger than the best existing tool | [reversible-wavelets](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/reversible-wavelets), [motion-residuals](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/motion-residuals) |
| One common factor for a whole column | 191 held-out tables | found in 9 tables; −3.2% on those | [shared-factors](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/shared-factors) |
| A file as the state of a Rubik-like puzzle: a simple state plus a list of moves; also the whole file as a move list given to a standard compressor | every state of a 24-bit puzzle, first MiB of 10 files, slices of 7 files | at most 4,154 of 16,777,216 states get shorter; the moves that help are known layout transforms; a move list is 1.5 to 9 times xz on the file, and the most regular one is the file under other names | [puzzle-moves](https://github.com/Liam-G/lossless-compression-lab/tree/a528a6a/research/puzzle-moves) (added later, tag `notebook-puzzle`) |
| General tools, both mixers, the number model and the formula search on the bytes written as a table of numbers; five families of short rules (generator seeds, digits of square roots, linear recurrences, fractions, powers) in every window of 2048 bits | the smallest archive of the text benchmark on 29 December 2026 (cmix-max-flex 1.2, 87.9 MB), read as bytes | no tool shortens the weights or the coded text; as numbers, 262,144 bytes come back as 262,613 at best; the best rule saves at most 2.3 bits after it is named, 1.7 on random bytes; planted rules are found | [`experiments/record.py`](experiments/record.py), Appendix A of the paper |
| The same tools and searches, and each published file as one number written as a power plus a remainder | the three entries below it on 31 December 2026 (eternal-sunshine 1.0, cmix-harbor 1.0, cmix-ma77e F3b), files read whole; for the numbers also cmix-max-flex | every tool makes each archive longer; paq8px takes bytes only from the programs at the front and their container (about 200; from eternal-sunshine 10,995 at the front and 33 from the ZIP directory at its end); the best rule saves 2.6 bits, and 26.6 once, in the directory of a ZIP file; as one number each file costs 54 to 65 bits more | [`experiments/record.py`](experiments/record.py) (`others-tools`, `others-search`), Appendix A of the paper |

Two results of the notebook did hold but are engineering and not new ideas, so the paper leaves them out: opening a ZIP and compressing its contents with a
stronger program ([recompression](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/recompression)), and shrinking the program inside the record
archive by 73,220 bytes, 0.075% ([portable-arithmetic](https://github.com/Liam-G/lossless-compression-lab/tree/220fcaf/research/portable-arithmetic)).

## The number model

Tried on development tables and synthetic columns, and dropped:

| Attempt | Result |
|---|---|
| Separate error histograms for calm and restless stretches of a column | further from the entropy on 4 of 4 synthetic columns (uniform, normal, random walk, linear) |
| Last value and mean of the group as inputs of the regression too, not only as predictors | 0.05 points worse on 24 development tables |
| A last mixing step for the number model inside paq8px, as in CM3 | −0.2% on 8 development tables; left out to keep the patch to one added model |

## Corrections to the notebook

- **The control for the column contexts was weaker than described.** A parsing error made two of its four extra contexts (`o10`, `o3w`) copies of existing ones. The
  error is fixed here and the control was measured again; see `results/columns/control.jsonl` and Table 1 of the paper.
- **"Hints beat ranks" was stated too strongly for short tables.** The held-out total favours hints, but per table the difference is not significant, and on the development tables ranks are slightly ahead.
- **Comparisons with xz and PPMd overstate what formulas do.** Most of the −61% and −63% quoted there comes from using a context mixer that knows the columns. The paper
  compares formulas with that same mixer without formulas.
