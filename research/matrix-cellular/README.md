# Matrices and cellular automata: bits → U·V ⊕ E → reverse automaton → compression

> **Verdict: exact, finds planted structure, adds nothing on real or compressed data.** A real file's bit grid is full
> rank over GF(2); rank-k factors leave about half the bits to correct on compressed data; running the automaton
> backwards lowers the bit entropy of each block but the stored step counts make the total larger. Trying all
> 65,536 reversible rules of the same family saves 16–18 bits per block on real data, 6–8 bits less than naming the
> rule costs (the hidden rule of every planted block is found). On rendered pages, where the data really is 2-D,
> the automaton removes 28% of the black pixels and makes the JBIG file 2.4× larger.
>
> Part of [chapter 1](../../report/1-record-archive.md#13-pipeline-b-bits--matrices--cellular-automaton--compression) of the [report](../../report/README.md).

## Method

1. **Grid.** The file's bits form an $H \times 512$ grid $M$.
2. **Matrices.** Over GF(2): $M = U V \oplus E$, $U \in \{0,1\}^{H\times k}$, $V \in \{0,1\}^{k \times 512}$,
   $k \in \{1,2,4,8\}$. $U$ and $V$ are fitted by alternating exact updates: each row of $U$ and each column of $V$
   is the best of the $2^k$ choices given the other. The rank of $M$ is computed exactly.
3. **Cellular automaton.** Each 8×8 block runs backwards through the reversible checkerboard rule
   $c \leftarrow c \oplus ((L \wedge R) \oplus (U \vee D))$ on one parity class at a time, for up to 255 steps; the
   sparsest state and the step count $t$ (one byte) are stored. $t$ steps forward restore the block.
4. **Compression.** $U, V, E$ and seeds + steps are serialised and compressed with xz, zstd and PPMd, against the
   same tools on the original.

$$
L = kW + Hk + L(E),\qquad L(E) \approx \log_2\binom{HW}{m}\quad(m = \text{ones in } E)
$$

## Worked example

A 4×4 grid whose rows are `1010, 1010, 0101, 1111` has rank 2: with $V = \binom{1010}{0101}$ and $U$'s rows
$(1,0), (1,0), (0,1), (1,1)$ it is rebuilt exactly, 8 + 8 bits instead of 16, no gain at this size but a factor
$k(H+W)/(HW)$ in general. A random grid has full rank, so $U$ and $V$ are as large as $M$, or $E$ is half ones.

## Example with real data

<!-- BEGIN EX:matrix-cellular -->
**Real data: one 8×8 block of Wikipedia bits through the reversible checkerboard automaton c ← c ⊕ ((L∧R) ⊕ (U∨D)).** The search keeps the sparsest state within 255 steps back; the block needs its 8 bytes of state *plus* one byte for t.

```text
8 bytes of text    sparsest state,      t steps forward
"'''Anarc"         t = 12 steps back    (decoder)      
··■··■■■           ·····■··             ··■··■■■       
··■··■■■           ■·■■···■             ··■··■■■       
··■··■■■           ··■■····             ··■··■■■       
·■·····■           ■··■■···             ·■·····■       
·■■·■■■·           ··■·■·■·             ·■■·■■■·       
·■■····■           ·······■             ·■■····■       
·■■■··■·           ··■·■■·■             ·■■■··■·       
·■■···■■           ■■····■■             ·■■···■■       
30 ones            22 ones              identical: True
```

**Planted control: a sparse seed evolved 9 steps is recovered exactly.**

```text
planted seed    after 9 steps    found by the 
(4 ones)        forward          search: t = 9
·····■··        ■·■■···■         ·····■··     
···■···■        ····■■■·         ···■···■     
········        ····■■■·         ········     
········        ·■·■·■·■         ········     
········        ····■·■·         ········     
········        ········         ········     
·■······        ■·■·■■■·         ·■······     
········        ■·■■···■         ········     
```
<!-- END EX:matrix-cellular -->

## Results

64 KiB samples (text, xz output, random bytes, a piece of Q, a planted rank-4 grid, planted automaton blocks) and
the full Neif archive are in [chapter 1](../../report/1-record-archive.md#13-pipeline-b-bits--matrices--cellular-automaton--compression);
raw measurements in [`results/`](results).

## All 65,536 rules

Pipeline B uses one automaton rule. Is there a better one? Every rule of the form

$$
c \;\leftarrow\; c \oplus f(L, R, U, D),\qquad f:\{0,1\}^4 \to \{0,1\}
$$

applied to the even cells and then to the odd cells of an 8 × 8 torus is reversible (the four neighbours of a
cell always have the other colour, so the half-step can be undone by applying it again). $f$ is a 16-entry truth
table, so there are $2^{16} = 65{,}536$ such rules; pipeline B's $f = (L \wedge R) \oplus (U \vee D)$ is rule 30,584.
For each block every rule is run **backwards** up to 128 steps and the sparsest state is kept:

$$
\underbrace{\min\!\big(64,\ \log_2 65 + \log_2\tbinom{64}{m_0}\big)}_{\text{block as it is}}
\quad\text{vs}\quad
\underbrace{1 + 16 + 7}_{\text{flag, rule, steps}} + \log_2 65 + \log_2\tbinom{64}{m},
$$

($m_0$, $m$ = ones before and after). The encoder tries $2^{16} \times 2^7 = 2^{23}$ (rule, step) pairs per
block, so by the counting argument the best one should save about 23 bits by luck alone, about what naming it
costs.

**Real data: one 8 × 8 block of Wikipedia text (8 bytes, one per row) and the best of the 8.4 million tries.**

```text
bytes: e="prese   65 3d 22 70 72 65 73 65

block (31 ones)        rule 15,808, 127 steps back (12 ones)
  ·■■··■·■             ··■·····
  ··■■■■·■             ···■····
  ··■···■·             ·····■■·
  ·■■■····             ·■······
  ·■■■··■·             ··■·····
  ·■■··■·■             ·······■
  ·■■■··■■             ·■■·■··■
  ·■■··■·■             ····■···

cost: 64 bits as it is (literal);  47.6 + 24 = 71.6 bits as rule + steps + sparse state  ->  7.6 bits worse
(the median rule reaches 22 ones; pipeline B's rule reaches 24)
```

**Planted: a 6-one seed run forward 65 steps by a random rule (62,794); the search finds that rule and step.**

```text
planted block (24 ones)   rule 62,794, 65 steps back (6 ones = the seed)
  ■■···■··                ········
  ··■··■■■                ··■·····
  ·■·■···■                ········
  ·■■■····                ·······■
  ····■···                ·■······
  ·■·■····                ····■···
  ··■■■■■·                ········
  ···■··■■                ···■··■·
```

48 random blocks per input; code: [`tournament.py`](tournament.py), run with
[`run-tournament.sh`](run-tournament.sh).

<!-- BEGIN TOURNAMENT -->
| Input | Blocks | Ones per block: before → best rule (median rule; pipeline B rule) | Saving of the best of 8.4 M tries (bits/block) | Price of naming it | Net bits, all blocks | Blocks that win | One rule for the file, held-out half |
|---|---:|---|---:|---:|---:|---:|---:|
| planted | 48 | 26.4 → **5.8** (19.9; 19.6) | 29.0 | 24 | **+292** | 43 | -29 |
| random | 48 | 32.9 → **11.9** (22.0; 22.0) | 16.5 | 24 | **-48** | 0 | -40 |
| archive Q | 48 | 30.8 → **11.8** (22.0; 21.9) | 16.9 | 24 | **-48** | 0 | -40 |
| text | 48 | 30.5 → **11.2** (21.7; 21.0) | 17.7 | 24 | **-48** | 0 | -32 |
| xz output | 48 | 31.4 → **11.7** (22.0; 21.5) | 17.1 | 24 | **-48** | 0 | -40 |

Planted blocks: the true rule takes 48 of 48 blocks back to a state at least as sparse as the 6-one seed (it can only be sparser if the orbit passes a sparser state).

*Price of naming = 1 flag + 16 bits for the rule + 7 bits for the step count. Net = bits before − bits after over all blocks; a block that does not gain keeps its bits and pays the 1-bit flag. Held-out: the single rule that scores best on the even blocks, charged on the odd blocks (16 bits once).*

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/tournament-dark.svg"><img alt="Strip chart: bits saved per block by the best of 65,536 rules, for each input, with a line at the 24 bits it costs to name the rule and step. Planted blocks sit above the line; text, xz output, archive Q and random sit below it." src="../../report/figures/tournament-light.svg"></picture>
<!-- END TOURNAMENT -->

## On rendered pages

The pipeline on data that really is two-dimensional: three pages of a rendered manual, against JBIG.

<!-- BEGIN PAGES -->
| 3 pages of a rendered manual (1728 × 2237 px each) | Black pixels | Order-0 cost (bytes) | xz -9e (bytes) | JBIG (bytes) |
|---|---:|---:|---:|---:|
| page as is | 360,363 (—) | 280,432 (—) | 78,276 (—) | **52,197** (—) |
| rank-1 factors: E | 360,363 (—) | 281,919 (+0.5%) | 78,280 (+0.0%) | **52,413** (+0.4%) |
| rank-2 factors: E | 358,248 (-0.6%) | 282,239 (+0.6%) | 79,120 (+1.1%) | **54,807** (+5.0%) |
| rank-4 factors: E | 347,633 (-3.5%) | 277,459 (-1.1%) | 81,348 (+3.9%) | **60,307** (+15.5%) |
| rank-8 factors: E | 344,337 (-4.4%) | 281,221 (+0.3%) | 81,536 (+4.2%) | **61,248** (+17.3%) |
| reverse automaton: sparsest blocks | 258,285 (-28.3%) | 240,031 (-14.4%) | 139,392 (+78.1%) | **124,898** (+139.3%) |
| scanline XOR (row above) | 215,976 (-40.1%) | 190,363 (-32.1%) | 88,812 (+13.5%) | **63,464** (+21.6%) |

Order-0 cost = $\log_2(n+1) + \log_2\binom{n}{m}$ for the $n$ pixels with $m$ black, plus the side information (U and V; which blocks moved and their step counts). xz compresses the stream and its side information together; for JBIG the side information is xz-compressed and added. Every transform was inverted and compared with the page. Code: [`pages.py`](pages.py).

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/page-transforms-dark.svg"><img alt="Four crops of the same rendered page: as is, the rank-4 GF(2) residual (almost unchanged), the reverse automaton (fewer black pixels but letters broken into scattered dots) and scanline XOR (letter outlines only)." src="../../report/figures/page-transforms-light.svg"></picture>
<!-- END PAGES -->

## Aligned to the record length

Pipeline B cuts every file into rows of 512 bits. A file of fixed-length records lines up better: with rows of
8 × (record length) bits, the same field of every record falls in the same columns, which is where low rank
should appear if it exists anywhere. Five real files with a clear record length (found by the byte lag with
the most repeats), 1 MiB each:

| 1 MiB of … | Record length | Grid | 1-bits removed (rank 8) | Order-0 cost, best rank | xz on the original | xz on U, V, E (best rank) |
|---|---:|---|---:|---:|---:|---:|
| star catalogue (Silesia sao) | 28 B | aligned: 224 bits | 38% | -7.9% | 650,272 | **659,232** (+1.4%, k = 1) |
| star catalogue (Silesia sao) | 28 B | 512 bits | 24% | -3.1% | 650,276 | **684,792** (+5.3%, k = 1) |
| spreadsheet (kennedy.xls) | 13 B | aligned: 104 bits | 25% | -4.7% | 51,868 | **60,552** (+16.7%, k = 2) |
| spreadsheet (kennedy.xls) | 13 B | 512 bits | 25% | -13.7% | 51,868 | **64,708** (+24.8%, k = 1) |
| fax page (ptt5) | 216 B | aligned: 1728 bits | 24% | -15.8% | 39,860 | **41,080** (+3.1%, k = 1) |
| fax page (ptt5) | 216 B | 512 bits | 19% | -11.4% | 39,860 | **44,132** (+10.7%, k = 1) |
| chemical table (Silesia nci) | 70 B | aligned: 560 bits | 60% | -41.2% | 64,576 | **66,664** (+3.2%, k = 1) |
| chemical table (Silesia nci) | 70 B | 512 bits | 60% | -41.2% | 64,580 | **66,552** (+3.1%, k = 1) |
| MRI scan (Silesia mr) | 1024 B | aligned: 8192 bits | 11% | -5.7% | 264,592 | **277,748** (+5.0%, k = 1) |
| MRI scan (Silesia mr) | 1024 B | 512 bits | 16% | -7.6% | 264,592 | **274,284** (+3.7%, k = 2) |

The matrices find real structure: up to 60% fewer 1-bits and up to 41% lower order-0 cost. Yet every
factorisation makes xz's output larger. Aligning the grid helps on three of the five files (the star
catalogue: +1.4% instead of +5.3%) but never reaches break-even. The constant and repeating columns that a rank-1 or rank-2 fit captures are the
same repeats xz and PPMd already find by themselves, and XOR-ing the rest with $UV$ scatters the byte patterns
they rely on. Code: [`aligned.py`](aligned.py).

## Where it does win: XOR-based generators

GF(2) rank measures exactly one kind of structure: bits that are XOR combinations of other bits. The output
of xorshift32, a generator built only from shifts and XORs, looks random to every statistical compressor but
is a linear function of a 32-bit seed, so its grid has rank 32:

| 64 KiB of … | GF(2) rank of the 1024 × 512 grid | xz -9e | Exact $U V$ ($r(H+W)$ bits) |
|---|---:|---:|---:|
| xorshift32 output | **32** | 65,600 B (no gain) | **6,144 B (10.7× smaller)** |
| random bytes | 512 (full) | 65,600 B | 98,304 B |

Code: [`linear.py`](linear.py). A rank this low needs an exact factorisation by elimination (32 basis rows
and the coefficients of every row); the alternating fit above only tries $k \le 8$. The record archive has rank
26,733 of 26,734: its arithmetic coder works with carries and multiplications, which are not linear over GF(2).

## Why (theory)

Low rank and "this block is a few steps from a sparse state" are both rare properties: among all $H \times W$ bit
grids only a fraction of about $2^{-(H-k)(W-k)}$ has rank $k$, and the automaton is a bijection, so as many blocks
evolve *into* sparse states as out of them. Data that was not produced this way has neither property, and storing
the search result (the step count) costs more than the lower entropy saves.

## Run it

```sh
python3 research/matrix-cellular/pipeline.py INPUT runs/out.json
CORPUS=../corpus bash research/matrix-cellular/run.sh runs/matrix-cellular
bash research/matrix-cellular/run-tournament.sh runs/matrix-cellular       # all 65,536 rules (inputs from run.sh)
python3 research/matrix-cellular/pages.py RASTER documents.json manual-graphs runs/pages.json --pages 3
python3 research/matrix-cellular/pages.py RASTER documents.json manual-graphs --figure   # the four page crops
```
