# What did not work

The paper covers the part of this project that held up. Before it came about sixty other attempts, most of them on one question: can a file that is
*already compressed*, such as the 97 MB record archive of the Hutter Prize, be made smaller by finding a formula, an automaton or a rule that generates it?

The short answer is no, and Section 6 of the paper says why. The best match among *G* unrelated rules is about log2 *G* bits long, and
naming the rule costs log2 *G* bits.

Code, data and write-ups are in the notebook at commit [`b540cff`](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff), with
[one line per idea](https://github.com/Liam-G/lossless-compression-lab/blob/b540cff/report/ideas.md). This page is the summary.

| Attempt | Tested on | Result | Notebook |
|---|---|---|---|
| Whole-number formulas, sums of powers, quotients of repdigits | record archive | −136 bytes of 97 MB at best, program not counted | [integer-formulas](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/integer-formulas), [repdigit-intervals](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/repdigit-intervals) |
| Trees of factors and prime indices | random data, record archive, text | about +2 bits per 24-bit word | [prime-index-trees](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/prime-index-trees) |
| Digits of √2, √3, √5, e, π and their sums | text, xz output, random | 26 bits found, 26 bits to name the position | [rules-vs-noise](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/rules-vs-noise) |
| Any small rule for 300 characters, with corrections | an article of enwik8 | worse than plain letter statistics | [coincidence-hunt](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/coincidence-hunt) |
| Cellular automata with matrix factors, 2 to 4 dimensions | numerical data, medical images, video | planted data found; real data 26% larger to 3.2 times as large | [tensor-orbits](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/tensor-orbits), [learned-cellular-rules](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/learned-cellular-rules) |
| Reversible rewriting of text before a context mixer | enwik8 | helps xz and bzip2 by 6% to 9%, the mixer not at all | [text-views](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/text-views) |
| Colour transforms, wavelets, motion vectors | 3 photos, 3 video clips | 2% to 28% larger than the best existing tool | [reversible-wavelets](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/reversible-wavelets), [motion-residuals](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/motion-residuals) |
| One common factor for a whole column | 191 held-out tables | found in 9 tables; −3.2% on those | [shared-factors](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/shared-factors) |

Two results of the notebook did hold but are engineering and not new ideas, so the paper leaves them out: opening a ZIP and compressing its contents with a
stronger program ([recompression](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/recompression)), and shrinking the program inside the record
archive by 73,220 bytes, 0.075% ([portable-arithmetic](https://github.com/Liam-G/lossless-compression-lab/tree/b540cff/research/portable-arithmetic)).

## Corrections to the notebook

- **The control for the column contexts was weaker than described.** A parsing error made two of its four extra contexts (`o10`, `o3w`) copies of existing ones. The
  error is fixed here and the control was measured again; see `results/columns/control.jsonl` and Table 1 of the paper.
- **"Hints beat ranks" was stated too strongly for short tables.** The held-out total favours hints, but per table the difference is not significant, and on the development tables ranks are slightly ahead.
- **Comparisons with xz and PPMd overstate what formulas do.** Most of the −61% and −63% quoted there comes from using a context mixer that knows the columns. The paper
  compares formulas with that same mixer without formulas.
