# 2 · Can a file be regenerated from a short formula?

| | |
|---|---|
| **Target** | Real data (text, binaries, the record archive Q) and planted controls. |
| **Hypothesis** | A short formula regenerates a whole file, or its best block, with few corrections: a repdigit ratio $d = \frac{c_1(b_1^{r_1}-1)(b_2-1)}{c_2(b_2^{r_2}-1)(b_1-1)}$, powers, sums of irrational numbers, digit sequences, random-number seeds, recurrences, automata. |
| **Prediction from theory** | A search over $G$ candidates matches about $\log_2 G$ bits by luck and needs $\log_2 G$ bits to name the winner, so there is no gain on data the formulas did not produce ([chapter 0](0-mission-and-theory.md#2-kolmogorov-complexity-the-shortest-program)). |
| **Result** | Confirmed on about $10^{10}$ candidates. Best formula on 300 characters of Wikipedia: 2,134 bits (gzip: 1,760). Best on the 97 MB record archive: −0.004%. Every planted control is found. |

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/counting-dark.svg"><img alt="Scatter plot. For real targets (text, compressed output, random bytes) every point lies on or near the diagonal where bits reproduced equal bits needed to name the rule: between 18 and 33 bits. Planted controls lie far above: 2,400 bits for a generator seed, a formula and the primes; at least 128 bits for a piece of the square root of 2; at least 64 for rule 30 and for two rules combined." src="figures/counting-light.svg"></picture>

*Every search in this chapter, on one chart. Blue: real targets. They sit on the dashed line: what a rule
reproduces by luck is what it costs to name the rule. Orange: planted controls, found completely (≥ means the
search stopped at that length). Re-verified November 28, 2026.*

## The idea in one picture

```mermaid
flowchart LR
    F["file bytes"] --> N["read as one integer d"]
    N --> S["search a family of rules<br/>(formulas, digits, seeds, automata)"]
    S --> R["best rule r and its output g"]
    R --> C["corrections: d XOR g<br/>(positions of wrong bits)"]
    R --> A["archive = name of r + parameters + corrections"]
    C --> A
    A --> X{"smaller than<br/>the file?"}
```

The archive is smaller only if the rule's output agrees with the file on more bits than it costs to say
which rule it is and where it is wrong.

## 2.1 The repdigit ratio

The formula is *d* = G(b₁,c₁,r₁) / G(b₂,c₂,r₂), where G(b,c,r) is the digit *c* repeated *r* times in
base *b* (for example G(10,7,4) = 7777). Six small numbers would describe a large one.

**How many numbers can it actually shorten?** We enumerated every 6-tuple and every number below 2ᴺ, with a
price that a decoder can actually read (Elias-gamma codes for the six parameters). Carried over, code and data:
[`research/repdigit-census/counts`](../research/repdigit-census/counts).

| Numbers tested (all *d* < 2ᴺ) | Shortened by ≥ 1 bit | by ≥ 8 bits | by ≥ 16 bits |
|---|---:|---:|---:|
| N = 16: 65,535 | 0 | 0 | 0 |
| N = 20: 1,048,575 | 20 | 0 | 0 |
| N = 24: 16,777,215 | 171 (0.001%) | 0 | 0 |
| N = 28: 268,435,455 | 974 (0.0004%) | 21 | 0 |

With the looser "sum of bit lengths" price (which a decoder cannot actually parse), 142,040 numbers below 2²⁴
looked shorter; the honest price removes 99.9% of them. The formula is a fine *alphabet* for numbers that are
themselves repdigit quotients and almost useless for anything else.

**Self-generated data is not evidence.** The census tables and "witness" records that this enumeration printed
can be rebuilt from a 15–48-byte descriptor plus the enumerator program (re-verified). That only shows that
the output of a program can be re-run. When the witness records are shuffled, the advantage disappears
([repdigit census](../research/repdigit-census/README.md)).

<!-- BEGIN EX:repdigit-census -->
**The formula on numbers.** $G(b,c,r)=c\,(b^r-1)/(b-1)$ is the digit $c$ repeated $r$ times in base $b$; $d = G(b_1,c_1,r_1)/G(b_2,c_2,r_2)$.

```text
G(10,7,4) = 7777            (7777 in base 10)
G(2,1,24) = 16777215        (111111111111111111111111 in base 2)
G(3,1,15) / G(2,1,1) = 7174453  = 111111111111111 in base 3
  this 23-bit number costs 16 bits as six parameters: one of only 171 numbers below 2^24 that get shorter
first 8 bytes of Q:  0a 9b 1b b0 80 2a c0 15  = 764235006647910421
  in base 2:  101010011011000110111011000010000000001010101100000000010101
  in base 3:  12002110211200121010002211002000000111
  in base 10: 764235006647910421
  -> no base shows a repeated digit
```
<!-- END EX:repdigit-census -->

## 2.2 Whole files as one integer

| Target | Method | Result | Status |
|---|---|---|---|
| enwik7 (first 10 MB of Wikipedia) | ⌊(84^(3538²) + 350^(3077²)) / 248030456864173^(18²)⌋, then subtract a correction *R* | *R* is 79,999,935 bits long: the formula explains 65 of 80,000,000 bits | carried over |
| Q = record archive ÷ 3,072 (96,994,187 B) | Floor/nearest/mixed power formulas | 96,994,272–96,994,288 B (**larger**) | re-verified |
| Q | Sparse prefix + modular-square suffix | **−136 B** | re-verified |
| Q | Factor 12 found in the data, plus sparse regions | **−3,772 B** (0.004%) | re-verified |
| Q | Repdigit intervals (moving boundaries, all families) | −79 to −86 B | re-verified |
| Q | Factor trees (split into children, recurse) | **+27 to +31 B** | re-verified |
| Q | Prime-index trees | +11,100 B or more | re-verified |
| Q | Recursive fourth-power quotients | 247,891,575 B (**2.6× larger**) | re-verified |
| Q | Sums of three generators | +18 B | re-verified |
| Q, windows | Learned finite-field recurrences, modular differences, periodic edits | no rule fits; the same searches recover all planted rules | carried over |

The only meaningful savings on Q (up to 73 kB) came from recognising what Q *contains*, an executable and
neural-network weights, and coding those parts with format-aware models. That is ordinary modelling, not a
formula. It is described in [chapter 1](1-record-archive.md).

### Why not keep going: formula on formula on formula?

Instead of storing the correction $R$, approximate $R$ by a second formula, its correction by a third, and so on:

$$
N = F_1 + R_1,\quad R_1 = F_2 + R_2,\quad \dots \quad\Longrightarrow\quad N = F_1 \pm F_2 \pm \dots \pm F_k \pm R_k .
$$

Each $F_i$ only fixes the **leading** bits of what is left: subtracting it leaves a number $m_i$ bits shorter,
where $m_i$ is how many leading bits it got right. So the chain writes the number about 28 bits at a time,
like digits in a base where every "digit" is a formula. Each digit costs what it takes to say which formula it
is. Measured on 1 KiB of Wikipedia (8,190 bits), searching all $2^{28}$ formulas $a^x$ ($a, x < 2^{14}$,
scaled to the residual's length) at every stage:

```text
  stage  1: N  ≈ 5755^14690   (scaled)    8190 →  8162 bits   explained 28, cost 38
  stage  2: R1 ≈ 351^4464     (scaled)    8162 →  8135 bits   explained 27, cost 38
  stage  3: R2 ≈ 1193^48      (scaled)    8135 →  8109 bits   explained 26, cost 38
  stage  4: R3 ≈ 15107^11745  (scaled)    8109 →  8078 bits   explained 31, cost 38
  stage  5: R4 ≈ 8873^10256   (scaled)    8078 →  8047 bits   explained 31, cost 38
  stage  6: R5 ≈ 4109^6687    (scaled)    8047 →  8019 bits   explained 28, cost 38
  ...
  40 stages: 1,157 bits explained (28.9 per stage), 1,524 bits of formulas, signs and lengths
```

| Per stage | Bits |
|---|---:|
| Leading bits explained (mean of 40 stages) | 28.9 |
| Which formula: $\log_2 2^{28}$ | 28 |
| Sign of the correction | 1 |
| New length of the residual (Elias gamma) | 9 |
| **Net** | **−9.2** |

Even with the length given for free, formula + sign cost 29 bits and explain 28.9: a search over $G$
candidates (here $2^{28}$ formulas × 2 signs) explains about $\log_2 G$ bits, and naming the winner costs
$\log_2 G$. The formula above is the same: its six numbers take about 90 bits to write and explain 65.
Chaining cannot change the balance; it just repeats it once per stage. Code:
[`recursive.py`](../research/coincidence-hunt/recursive.py); every chain is decoded back to the input.

## 2.3 Whole file or best block?

The repdigit ratio can be applied in two ways: to the **whole file** as one number, or to the **best
contiguous block** found anywhere in it. The block version looks easier, because only part of the file must
match. Counting says it is not. To use a block the decoder needs where it starts, how long it is and the
recipe:

$$
L(\text{block}) \;=\; \underbrace{\log_2 N}_{\text{offset}} + \underbrace{\log_2 w_{\max}}_{\text{width}} + \underbrace{\log_2 G}_{\text{recipe}} + L(\text{corrections}),
$$

and the search over $N$ offsets and $G$ recipes finds, by luck, a block of about $\log_2 N + \log_2 G$ matching
bits. The offset you gain freedom from is exactly the offset you must pay for. In a 97 MB file, $\log_2 N \approx 27$
bits, so a block must beat 27 bits *before* the recipe is even counted. On Q, the best blocks the search found
saved 86 bytes in total, from runs of zeros and a few repdigits ([chapter 1](1-record-archive.md#14-whole-number-formulas-and-best-blocks-on-q)).

## 2.4 The sixteen thesis experiments

The original plan listed sixteen questions. Each has a small runnable codec in [`experiments/`](../experiments)
and was then run on 24 MiB inputs. Most find their planted structure (01 and 02 find it but still lose to zstd). On real inputs they all
lose to xz except one format-specific case.

| # | Idea | Planted input: ours / zstd | Real input, 24 MiB: ours | Real vs xz -9e |
|---|---|---|---|---|
| 01 | Repdigit ratios with adaptive segments | 4,096 → 1,900 / 1,160 B | Wikipedia: 25,178,126 B | 3.8× larger |
| 02 | Near-factorization + digit concatenation | 512 → 236 / 203 B | Wikipedia: 26,751,758 B | 4.0× larger |
| 03 | Powers and generator sums with residuals | 384 → 60 / 169 B | Wikipedia: 26,751,758 B | 4.0× larger |
| 04 | Sums of irrational numbers with checkpoints | 192 → 44 / 107 B | Wikipedia: 27,248,340 B | 4.1× larger |
| 05 | Local number bases | 512 → 236 / 288 B | Wikipedia: 26,747,076 B | 4.0× larger |
| 10 | Affine instruction chains | — | archived formula instructions: **6,304,526 B** | **8% smaller** (0.6% larger than bzip2; its transform with Brotli: 0.4% smaller than bzip2) |
| 11 | Grammars / shared subexpressions | — | formula listing: 9,357,678 B | 5.3× larger |
| 15 | Regenerate binary regions (ELF headers, local formulas) | — | Firefox binaries: 35,313,184 B | 2.6× larger |
| 16 | Choose the best method per interval | — | rendered manual: 2,157,752 B | 1.7× larger |

Even on their own planted inputs, experiments 01 and 02 lost to plain zstd: the plant was not strong enough to
pay for the recipe headers.

Experiments 06–09 and 13–14 (automata, matrix factors, Walsh–Hadamard, BWT prediction, sparse residuals) are
in [chapter 3](3-dynamics.md) and [chapter 4](4-preprocessing.md). The one win (10) is a codec written for the
exact instruction format it compresses. All sizes: [by experiment](../research/large-scale/results/by-experiment.md).

## 2.5 The coincidence hunt: any rule, any match, one small piece

If no formula fits a whole file, maybe *some* rule fits *some* small piece by luck. The hunt
([code](../research/coincidence-hunt/README.md)) takes 300 characters of the enwik8 "Anarchism" article
(2,400 bits) and tries about ten billion candidates in eight families, charging each its name plus its
corrections.

<picture><source media="(prefers-color-scheme: dark)" srcset="figures/hunt-dark.svg"><img alt="Bar chart in bits for 300 characters of Wikipedia. Ordinary tools: brotli 1,384, our CM3 starting empty 1,432, letter statistics 1,438, zstd 1,712, gzip 1,760. Best rule per family: formulas 2,134, recurrences 2,136, automata and shapes 2,157, digits of constants 2,198, roots and fractions 2,217, integer sequences 2,237, Fourier 2,337, random-number seeds 2,411. Raw text is 2,400 bits." src="figures/hunt-light.svg"></picture>

| Family | Candidates tried | Bits to name one | Longest exact match from the start | Best total (name + corrections) |
|---|---:|---:|---:|---:|
| Digits of π, e, √2, √3, √5, φ and their sums; classic sequences | 3.9 × 10⁹ | 34.9 | 33 bits | 2,198 |
| Binary digits of √n, ∛n, 1/q | 8.1 × 10⁷ | 29.3 | 24 bits | 2,217 |
| Random-number generators (every xorshift32 seed, splitmix64, 8 LCGs) | 5.5 × 10⁹ | 36.4 | 32 bits | 2,411 |
| Formulas f(i) up to 6 operations | 1.8 × 10⁷ | 27.1 | 25 bits | 2,134 |
| Recurrences x(k+1) = f(x(k), k) | 8.5 × 10⁷ | 29.3 | 25 bits | 2,136 |
| Named integer sequences (primes, Fibonacci, Collatz, …) | 1.1 × 10⁷ | 26.4 | 18 bits | 2,237 |
| Walsh–Hadamard and cosine transforms | 4.4 × 10³ | 3.0 | 0 bits | 2,337 |
| Cellular automata, Langton's ant, grids, pyramids | 3.2 × 10⁸ | 32.2 | 23 bits | 2,157 |

*Re-verified November 28, 2026 ([logs](../research/coincidence-hunt/results)); identical to the original run of November 24
except that ties between equally long matches were broken differently.*

Read the last two numeric columns together. In every family the longest stretch a rule reproduces **exactly**
is shorter than, or equal to, the bits needed just to say which rule it is. The "best total" rows beat the
2,400 raw bits only because a rule like "every 8th bit is 0" matches how ASCII text is laid out, a fact that
plain letter statistics (1,438 bits) capture far better. The best rule of all, f(i) = 100 XOR gcd(i, 5)
(mostly the letter "d"), needs **21% more bits than gzip and 54% more than brotli** on the same characters.

| Planted control (300 bytes, made by one family member) | Found | Total bits |
|---|---|---:|
| xorshift32 output, seed 123,456,789 | exactly, all 2,400 bits | 48 |
| A formula written as letters | exactly | 35 |
| The primes written out with ", " | exactly | 35 |
| Binary digits of √1234 with 72 bits flipped | the root and every flip | 503 |

<!-- BEGIN EX:coincidence-hunt -->
**Real data: the first 48 characters of the target and the best formula f(i) = 100 XOR gcd(i, 5).**

```text
target  '''Anarchism''' originated as a term of abuse fi
formula aeeeeaeeeeaeeeeaeeeeaeeeeaeeeeaeeeeaeeeeaeeeeaee
        ^^^^^ ^^^^^^^^^^^^^^^^^^ ^^^^^ ^^ ^^^^^^ ^^^ ^^^
wrong bits: 96 of 384 (25%); the formula is mostly the letter 'd' (0x64), right only where ASCII bits are fixed
```
<!-- END EX:coincidence-hunt -->

Four planted controls, each made by one member of a family, are found exactly (for example the xorshift
generator with seed 123,456,789 regenerates all 2,400 bits from a 48-bit description).

## 2.6 Rules against noise, and digits of irrational numbers

Two more direct tests of the counting argument ([code](../research/rules-vs-noise/README.md)):

| Search | Candidates | Bits to name one | Bits reproduced exactly: xz output / PPMd output / random | Planted control |
|---|---:|---:|---|---|
| Elementary cellular automata (256 rules × widths × columns × start steps) | 2²⁷·³ | 27.3 | 24 / 26 / 25 | rule-30 output: ≥ 64 (search limit) |
| Pairs of those programs, XORed | 2³³·⁴ | 33.4 | 28 / 29 / 31 | ≥ 64 |
| Every linear (XOR) rule, exactly (Berlekamp–Massey) | all | — | needs 8,192 bits to reproduce 8,192 bits | none possible: rule 30 is not linear (318 bits for 320) |
| Digits of √2, √3, √5, e, π and 11 digit-wise sums, any start | 2²⁶ | 26.0 | text 26 · xz 25 · random 25 | a piece of √2: all 128 bits |

The targets are 1 MiB of enwik8 compressed by xz and by PPMd (already almost random), seeded random bytes, and
the first bytes of enwik8. Each row is the counting argument measured directly: the best lucky match grows by
one bit each time the search space doubles, and naming the match costs exactly that bit.

## 2.7 Programs block by block, and transforms on random data

**Block programs** ([code](../research/block-programs/README.md)) give every 64-byte block its own generator plus
corrections, and re-run every generated line to check it. The first kilobyte of enwik8 costs **946 bytes** with
mathematical generators only and **526 bytes** when generators may also copy earlier data or predict from context,
against **300** (brotli), **350** (gzip) and **420** (xz). The better program wins only through copies and
context prediction, which is what an ordinary compressor does. On 4 KiB blocks of the first 10 MB, no real block
was described better than by its own letter counts (0 of 7), while four of five planted blocks were found.

**Transforms on data that is already random** ([code](../research/transform-controls/README.md)): a search over
reversible transforms on 8 MiB of random bytes and on xz output of *dickens* is the control for every transform
in this report. On the xz output of *dickens*, the best of 89 measured transforms (deltas, regroupings, bit-symbol sizes; each measured with xz and zstd) was the one that changes nothing, 2 bytes *larger* than compressing it directly because of its header (re-verified).

## Where formulas do win

On data a formula really produced. Two real tables in this repository: the distances between 4,600 places (−77%,
[distance geometry](../research/distance-geometry/README.md)) and the hillshade columns of the forest-cover table (the whole table −26% with the best
layout and xz, [formula columns](../research/formula-columns/README.md)). In both cases the formula is short, regenerates millions of numbers, and was known from
how the data was made, so there was no search to pay for.

The search itself works too, when it runs between the columns of a table: on 191 tables never seen before it kept formulas in 133 and
made the set 10.1% smaller with xz ([formula search](../research/formula-search/README.md)). That does not contradict the counting argument below: a formula between columns names one rule
and predicts thousands of cells, a formula for a file names one rule and predicts one file.

## Why it fails: the counting argument

A family of *G* rules can produce at most *G* different outputs. For a random-looking target, the chance that
some rule agrees with the first *k* bits is about *G* / 2ᵏ, so the longest lucky agreement is about log₂ *G*
bits, exactly what it costs to name the rule. More search, more threads and cleverer families move both sides
of the balance together. Real text is not random, but its structure is *statistical* (some letters and words are
more likely after others). A predictor captures that; a formula does not.

The idea does work when the data really was produced by a rule in the family. The planted controls show the
detectors are correct. They also show that in this project's real data, no such rule was there to be found.

[← 1 · Record archive](1-record-archive.md) · [Contents](README.md) · [3 · Automata →](3-dynamics.md)
