# 1 · The record archive: can an almost random file be re-encoded?

**The mission.** The Hutter Prize record (fx2-cmix-transformer, 2026) is a 96,996,198-byte archive of enwik9 plus a
3,428,474-byte decompressor: **100,424,672 bytes** in total. The project's first goal was to take that archive, an
already compressed and almost random binary file, and **re-encode it shorter**: as one huge number (formulas,
factors, the repdigit ratio), as its best stretches (formula intervals, catalogues), as bit matrices
(automata, factorisation), or by recognising what is inside it.

**Short answer.** The archive behaves like random data: every entropy estimate is at 8 bits per byte and every
ordinary compressor makes it *larger*. Whole-file and best-block formulas saved between 0 and 3,772 bytes of 97 MB,
which is what the counting argument allows. The only real saving, **73,220 bytes (0.075%)** including the decoders,
came from the parts of the file that are *not* compressed text: the self-extractor executable and the
neural-network weights. A new award needs at least **1% (about 1,004,000 bytes)**. **Nothing here is close**, and
section 2 of [chapter 0](0-mission-and-theory.md) explains why it cannot be.

Results that need the leaders' archives or GPL sources are **carried over** (those files are not redistributed
here); everything replayable from this repository (Q formulas, Q packages, reference patches) was **re-verified**.

## How random is the archive?

<!-- H-ARCHIVE -->

## Why a record archive resists re-encoding (theory)

Write $x$ for enwik9 and $A$ for the record archive, so $|A| + |D| = 100{,}424{,}672$ bytes with $D$ the
decompressor. Suppose a program $P$ of length $|P| < |A| - c$ prints $A$. Then "run $P$, then $D$" prints $x$, so

$$
K(x) \;\le\; |P| + |D| + O(1) \;<\; |A| + |D| - c .
$$

Re-encoding the archive by $c$ bytes is therefore *the same thing* as compressing Wikipedia $c$ bytes better than the
record holder. Nothing about $A$ as a number can help unless it reflects a weakness of the record's model of the
text. What *can* be re-encoded is what the model never touched: the executable, the weights, the container. That is
where the 73 kB came from.

The search side gives the same answer. Looking for a formula among $G$ candidates finds about $\log_2 G$ matching
bits by luck and costs $\log_2 G$ bits to name; [chapter 2](2-formulas.md) measures it.

## What the record archive contains

```mermaid
flowchart LR
    A["archive9<br/>96,996,198 B"] --> Q["÷ 3,072 = Q<br/>96,994,187 B"]
    Q --> X["× 12 exposes the original layout:"]
    X --> E["self-extractor executable<br/>(ELF prefix, ~160 kB)"]
    X --> W["model weights<br/>(~2.9 MB)"]
    X --> C["arithmetic-coded enwik9<br/>(~94 MB, already at ~8 bits/byte)"]
```

Q is the archive read as one big integer and divided by 3,072 = 3 × 2¹⁰ (it divides exactly). Multiplying by 12
lines the bytes up again with the executable, the transformer weights and the coded text.

## Getting the inputs

The archives are third-party files and are not stored in this repository.

- **Q**: download the fx2-cmix-transformer `archive9` (96,996,198 bytes) from the record's public release, read it
  as one big-endian integer, divide by 3,072 (exact) and write the quotient as big-endian bytes: 96,994,187 bytes,
  SHA-256 `5f7921346a0b045f6196be84b1c794344455a47eaf84bf9ef81b8707559ca547`.
- **Neif**: the cmix-neif 2.0 self-extracting archive (89,346,392 bytes) from its author's release.

[`research/large-scale/project_data.py`](../research/large-scale/project_data.py) and the
[input table](../research/large-scale/README.md#inputs) list every hash.

## 1.1 Q as a number: whole file and best blocks

| Method | Q (96,994,187 B) | Status |
|---|---:|---|
| Decimal text with Zstandard | 109,065,983 | carried over |
| Best of 256 number bases, then ZIP | 97,022,473 | carried over |
| Zstandard -19 on the bytes | 96,994,649 (+462) | re-verified |
| Factor trees, prime-index trees, quartic recursion | +27 B to 2.6× larger | re-verified |
| Repdigit intervals, sparse prefix + modular square | −79 to −136 B | re-verified |
| Factor 12 + sparse arithmetic regions | −3,772 B | re-verified |
| Python package incl. decoder, informed arithmetic selection | −1,684 B | re-verified |

**Best blocks instead of the whole file.** Searching every offset for the best stretch that a formula can
regenerate, and paying for its position, length and parameters:

| Target | Best stretches found | Net effect | Status |
|---|---|---:|---|
| Q, repdigits and repdigit ratios at any byte offset (up to 256 bits) | six repdigits and two zero runs | −86 B | re-verified |
| Neif archive, catalogue of 18 byte-writing formula families | 18 intervals covering 187 bytes: 9 zero runs, 7 copies, 2 exact constants (2⁴⁰+2⁸+179 at offset 348, ⌊2⁶³(√5−1)⌋ at 394, in the executable header) | −107 B, **+5,718 B** once the 5,825-byte decoder is counted | carried over |
| Q, xorshift32 / LCG / rule 30 windows of 16 bytes, ≤ 3 corrected bits | three non-overlapping rule-30 windows | −15 B | carried over |
| Neif archive, checkerboard automaton per 8-byte matrix | 17 matrices chosen, all at step 0 | −62 B | carried over |

The blocks that paid for themselves are worth tens of bytes and are mostly zero runs, copies and constants, the
kind of structure an executable header has. Over 97 MB this is what the counting argument allows: a few lucky or
structural stretches, never a description of the coded text.

## 1.2 Q as a container: format-aware packages

Each package is a self-contained Python program that rebuilds Q byte for byte. Sizes **include the decoders**.

<!-- FIG-Q -->

| Package | Bytes | Saving vs Q | What it adds |
|---|---:|---:|---|
| V8 | 96,930,189 | 63,998 | rebuild ELF tables and weights inside 12Q |
| V9 | 96,928,804 | 65,383 | better weight decoding |
| V10 | 96,923,859 | 70,328 | ELF reconstruction PNR3, correlations between weight tensors, streaming division |
| V11 | 96,922,143 | 72,044 | — |
| V12 | 96,921,555 | 72,632 | 478 unwind records grouped, native NRV regeneration |
| V14 | 96,921,200 | 72,987 | three weight-metadata streams (QWX7) |
| **V15** | **96,920,967** | **73,220** | compact weight directory (QWX8) |

[Replay of V15](../research/portable-arithmetic/README.md) · [package history](../research/portable-arithmetic/results/portable-q-v15.json).
With the exact record archive available to the decoder as a reference, a 46-byte descriptor suffices, but
delivering the reference makes the total 96,994,234 bytes ([reference patches](../research/arithmetic-references/README.md)).

## 1.3 The leaders' models, one component at a time

The later entry cmix-neif 2.0 (93,388,956 bytes) was rebuilt from source and its coded stream was replayed on
windows, so that single model components could be changed and priced with the real coder. Selected results:

| Component changed | Measured on | Saved |
|---|---|---:|
| Link-target titles predicted from decoded page-title affixes (PPMd link archive) | 14.6 MB link tail | 111,826 B of 2.47 MB |
| Trie of earlier link targets | 10 windows, 295 kB | 559 B of 57,614 |
| Word-rank prediction with global odds | 6 windows, 164 kB | 467 B |
| URL authority and path predictor, 16 MiB history | 6 windows | 150 of 37,417 B (0.4%) |
| Articles reordered by topic (within groups of 512) | whole Neif text band, Zstd-6 | **+525,442 B** (larger) |
| Model weights: five lossless re-encodings | 3,744,629 B of weights | all **larger** (+48,888 to +629,205 B) |

The local audit's arithmetic: keeping every other part of Neif fixed, its 85,417,870-byte coded stream would have
to shrink by **13,049,219 bytes (15.3%)** to reach a 20% improvement over the record. The component gains above
are 3 to 5 orders of magnitude smaller.tsv) (reports 081–147).

## Why (interpretation)

An archive produced by a strong compressor is, by design, close to random: if a simple pattern were left in it,
the compressor would have used it. The only exploitable structure left is in the *non-coded* parts (executable,
weights, metadata), which are a few percent of the file and already compact. Improving the coded part means
building a better predictor of Wikipedia text, which is the work of [chapter 6](6-text.md), and the leaders
are far ahead there.

[← 0 · Mission and theory](0-mission-and-theory.md) · [Contents](README.md) · [2 · Formulas →](2-formulas.md)
