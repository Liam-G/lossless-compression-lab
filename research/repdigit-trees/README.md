# Repdigit quotients inside factor trees

> **Verdict: no meaningful gain on real data.** Best real input: Q: the record archive as an integer, −0.0005% vs zstd -19. Planted control: Products hiding a repdigit factor, +25.3% vs brotli -11.
>
> Part of [chapter 2](../../report/2-formulas.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Can a repdigit ratio (one repeated-digit number divided by another) describe nodes inside a factor tree, even if it cannot describe a whole file?

## How it works

```mermaid
flowchart LR
    N["Integer node"] --> L["Literal"]
    N --> C["Split by bit width"]
    N --> Q["Exact repdigit quotient"]
    N --> F["FWF1 factor and correction"]
    F --> C
    C --> K["Encode both children"]
    Q --> P["Store operands and multiplier"]
```

At each tree node the encoder looks for a scaled quotient of two repdigits; if none fits it splits the cofactor again.

<details><summary>Technical details</summary>

The formula $d = G(b_1,c_1,r_1)/G(b_2,c_2,r_2)$ represents an integer as an exact ratio of repeated-digit numbers in different bases.

$$
\frac{\displaystyle\sum_{k=0}^{r_1-1} c_1 b_1^k}
     {\displaystyle\sum_{k=0}^{r_2-1} c_2 b_2^k}
=
\frac{c_1}{c_2}
\cdot \frac{b_1^{r_1}-1}{b_1-1}
\cdot \frac{b_2-1}{b_2^{r_2}-1}
= d.
$$

In the board notation $d$ is the result. The [QBT1 decoder](tree.py#L59-L73) calls the denominator base `d` and stores seven fields `(p, b, r, c, d, t, e)`. With `G(b,r,c)` denoting `r` copies of digit `c` in base `b`, its leaf value is `p × (G(b,r,c) / G(d,t,e))`. The decoder checks that the remainder is zero before multiplying by `p`. A missing denominator means one. A second experiment asks whether extracting a factor before choosing the next split can expose a quotient that a split of the original integer misses.

py`. Its modular filters discard candidates cheaply before exact integer and width checks. It tries the root, binary splits, several asymmetric root cuts and selected deeper paths anchored at the beginning, middle and end.py).md).

**Mechanism and test.** Division can expose a formula on one side of a cut. The planted tree tests that mechanism. On complete Q the whole-file encoder selected a literal root, which identifies the limit of this bounded search.

QBT1 stores the byte length in a 12-byte header. Each node selects a literal, a centered split, an explicit unequal cut or a formula with seven integer parameters. The decoder derives each child's width from its parent. The 33-byte planted archive consists of the header, one split and two formulas. The new encoder reproduced the [historical archive](original-control.qbt) byte for byte. On full Q the encoder selected a literal root, yielding 96,994,200 bytes. [Full-Q and planted replay](results/big-results.json)

FWF1 starts from 64-byte words, permits three levels and up to two factor nodes on a path. The encoder can apply `n = p × child − δ`, with δ in {0, +1, −1}, then split the child's bits. It tries up to two exact divisors per correction from ten small primes. Literal and leading-zero-trimmed leaves, bisecting splits and a common width rule are shared across profiles. The encoder chooses by the byte length of the actual tagged records.

</details>

## The formula

$$N = s\cdot\frac{G(b_1,c_1,r_1)}{G(b_2,c_2,r_2)}\;\text{or}\;N = f\cdot(Q_1\|Q_2),\;\text{recursively}$$

## Worked example

A node equal to 7 × 111111/11 can be written as a scale and a repdigit ratio; a node that is not gets split again.

## Example with real data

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

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without any compressor at its end) with the same tool and settings; shown is the smallest result where the transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares it with our archive, or with the transform followed by a tool where that beats the same tool alone; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Wikipedia text, another 24 MiB | real | 25,165,824 | 25,165,837 (`repdigit-tree`) | 6,743,812 → 6,743,680 (132 bytes smaller; xz -6, `repdigit-tree`) | 5,635,275 (PPMd) | +19.7% |
| Q: the record archive as an integer | derived from real | 96,994,187 | 96,994,200 (`repdigit-tree`) | 96,996,420 → 96,996,433 (13 bytes larger; zstd -3, `repdigit-tree`) | 96,994,649 (zstd -19) | −0.0005% |
| Products hiding a repdigit factor | planted | 25,165,824 | 16,568,758 (`forest-nested`) | — | 13,226,527 (brotli -11) | +25.3% |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on cofattore-Q.base256.](figures/paired-cofattore-Q.base256.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wiki-transfer.](figures/paired-wiki-transfer.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### cofattore-Q.base256 · 96,994,187 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on cofattore-Q.base256.](figures/paired-cofattore-Q.base256.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `repdigit-tree` | 96,994,200 | 8.0000 → 8.0000 | 7.9995 → 7.9995 | 8.0000 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `repdigit-tree` | 97,007,989 → 97,008,042 (-0.00%) | 96,996,420 → 96,996,433 (-0.00%) | 96,998,528 → 96,998,540 (-0.00%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `repdigit-tree` | 96,994,200 | -13 | 33.231 | 0.559 |

Same-input baseline archives (bytes) · XZ 9 extreme 96,998,528 · Zstandard 19 96,994,649 · Zstandard 3 96,996,424

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#cofattore-qbase256)

### hidden-products · 25,165,824 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `forest-factor` | 22,597,654 | +2,568,170 | 304.398 | 1.841 |
| `forest-leaf-factor` | 22,469,215 | +2,696,609 | 96.210 | 2.402 |
| `forest-literal` | 23,372,356 | +1,793,468 | 18.083 | 1.283 |
| `forest-nested` | 16,568,758 | +8,597,066 | 453.149 | 9.844 |
| `forest-repdigit` | 23,372,356 | +1,793,468 | 28.311 | 2.212 |

Same-input baseline archives (bytes) · XZ 9 extreme 13,309,788 · Zstandard 19 13,318,271 · Zstandard 3 14,343,987

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#hidden-products)

### wiki-transfer · 25,165,824 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wiki-transfer.](figures/paired-wiki-transfer.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 1 reduced Zstandard size and 1 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `repdigit-tree` | 25,165,837 | 5.0850 → 5.0850 | 3.8807 → 3.8807 | 5.0850 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `repdigit-tree` | 9,232,082 → 9,232,092 (-0.00%) | 8,968,455 → 8,967,874 (+0.01%) | 6,743,812 → 6,743,680 (+0.00%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `repdigit-tree` | 25,165,837 | -13 | 12.385 | 0.365 |

Same-input baseline archives (bytes) · XZ 9 extreme 6,637,336 · Zstandard 19 6,891,038 · Zstandard 3 8,968,456

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#wiki-transfer)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-repdigit-trees --project repdigit-trees --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py repdigit-tree runs/large/raw/cofattore-Q.base256 runs/paired/repdigit-trees.json
```

[All paired stream hashes and compressor versions](../large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

At each node the chance that a random value has a short repdigit description is tiny (census: 974 of 268 million below 2²⁸).

## Small-scale results

The primary trial measures `repdigit-tree` on the complete `cofattore-Q.base256` input (96,994,187 raw bytes). The runner invokes a separate decoder and compares the reconstructed file byte for byte. The earlier measurements below retain their original input sizes.

| 32 KiB hidden-product control | Archive bytes |
|---|---:|
| Literal leaves and splits | 30,577 |
| Factors and splits | 29,528 |
| Repdigit leaves and splits | 30,577 |
| Factors restricted to an unsplit leaf | 29,434 |
| Nested factors, splits and formulas | 21,597 |
| Zstandard level 3 | 18,723 |

The fixture embeds a cross-base quotient in one half of a cofactor, then applies a small prime and a possible one-unit correction. Decoding counted 507 quotient leaves below factors and 457 splits below factors. The nested method saved 7,837 bytes over restricting factors to leaves. Zstandard compressed this same control further. On the real MR, X-ray and spreadsheet slices all five profiles tied. This bounded search establishes where operator order matters and gives its cost on data without the plant. [Every profile, input hash and decoded node count](results/forest/trials.csv)

## Run it

```sh
mkdir -p runs
python3 research/repdigit-trees/tree.py decode research/repdigit-trees/original-control.qbt runs/repdigit.bin
python3 research/repdigit-trees/tree.py bench "$Q" runs/big-repdigit
cmp research/repdigit-trees/original-control.qbt runs/big-repdigit/planted-big.qbt
python3 research/repdigit-trees/benchmark_forest.py "$CORPUS" runs/forest
python3 research/repdigit-trees/factor_forest.py encode runs/repdigit.bin runs/example.fwf --profile nested
python3 research/repdigit-trees/factor_forest.py decode runs/example.fwf runs/forest.bin
cmp runs/repdigit.bin runs/forest.bin
```
