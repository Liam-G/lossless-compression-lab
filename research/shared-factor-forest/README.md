# Shared formulas inside a factor tree

> **Verdict: detector only.** Best real input: Silesia numerical files (mr + x-ray + sao), +38.3% vs PPMd. Planted control: Products hiding a repdigit factor, −1.6% vs brotli -11.
>
> Part of [chapter 2](../../report/2-formulas.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

If several words of a file share the same factor and the same formula, can one stored recipe serve them all?

## How it works

```mermaid
flowchart LR
    W["Word plus correction"] --> D["Extract divisor"]
    D --> S["Split cofactor by bit width"]
    S --> A["Formula child"]
    S --> B["Literal child"]
    A --> I["Inline recipe or dictionary index"]
    I --> P["Page with divisor, widths and corrections"]
    B --> P
```

Words are divided, cofactors are cut at bit boundaries, children that match a repdigit quotient become formula leaves, and identical recipes are stored once in a shared table.

<details><summary>Technical details</summary>

Can an exact repdigit ratio become useful after dividing a word and cutting its cofactor at a bit boundary? Can several words pay for the same formula once?

**Mechanism and test.** The hidden-product plant contains a formula child and a random child. Factoring exposes the first, and reuse amortizes its description. Inline and shared coding tie on the numerical input, so the dictionary saving is input-dependent.

Each 256 KiB page can store direct bytes, Zstandard 3, a split after a common factor, an inline formula, or an indexed formula dictionary. Candidate widths are 16, 32 and 64 bytes. For an exact factor of x + δ, the decoder joins the two cofactor children, multiplies, then subtracts δ. The page pays for the exceptions, recipe book, references, little integer fields, literal lanes, and tail. Formula-aware search uses sampled recipe hits to shortlist divisors. The factor-only profile ranks divisors without that signal.

</details>

## The formula

$$w_j = f\cdot(\ldots\|\,R\,\|\ldots),\qquad R = G(b_1,c_1,r_1)/G(b_2,c_2,r_2)\;\text{stored once, referenced by many } w_j$$

## Worked example

If 1,000 words contain the same 30-bit repdigit ratio after division, one recipe plus 1,000 short references beats 1,000 copies.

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
| Silesia numerical files (mr + x-ray + sao) | real | 25,696,748 | 15,271,526 (`shared-factor`) | 11,665,916 → 11,865,456 (1.7% larger; xz -6, `shared-factor`) | 11,045,191 (PPMd) | +38.3% |
| Our archived formula instructions | derived from real | 25,165,824 | 9,445,541 (`shared-factor`) | 6,866,512 → 6,895,584 (0.4% larger; xz -6, `shared-factor`) | 6,265,260 (bzip2 -9) | +50.8% |
| Witness records printed by our enumerator | self-generated | 22,630,320 | 4,460,659 (`shared-factor`) | — | 2,679,352 (xz -9e) | +66.5% |
| Products hiding a repdigit factor | planted | 25,165,824 | 13,097,327 (`shared-shared`) | 13,314,968 → 13,011,616 (**2.3% smaller**; xz -6, `shared-shared`) | 13,226,527 (brotli -11) | **−1.6%** |
| Uniform random bytes | control | 25,165,824 | 25,166,508 (`shared-direct`) | — | 25,165,869 (brotli -11) | +0.0025% |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on hidden-products.](figures/paired-hidden-products.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on affine-pairs.](figures/paired-affine-pairs.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on numerical.](figures/paired-numerical.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### hidden-products · 25,165,824 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on hidden-products.](figures/paired-hidden-products.svg)

Of 1 measured profiles on this input, 1 reduced gzip size, 1 reduced Zstandard size and 1 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `shared-shared` | 13,379,724 | 6.3745 → 7.9279 | 4.3616 → 7.7994 | 4.2150 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `shared-shared` | 14,118,577 → 13,077,821 (+7.37%) | 14,343,986 → 13,038,675 (+9.10%) | 13,314,968 → 13,011,616 (+2.28%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `shared-direct` | 14,336,766 | +10,829,058 | 0.283 | 0.147 |
| `shared-factor` | 14,336,766 | +10,829,058 | 18.808 | 0.134 |
| `shared-formula` | 14,336,766 | +10,829,058 | 18.963 | 0.357 |
| `shared-inline` | 13,286,101 | +11,879,723 | 55.139 | 6.850 |
| `shared-shared` | 13,097,327 | +12,068,497 | 101.292 | 2.754 |

Same-input baseline archives (bytes) · XZ 9 extreme 13,309,788 · Zstandard 19 13,318,271 · Zstandard 3 14,343,987

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#hidden-products)

### affine-pairs · 25,165,824 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on affine-pairs.](figures/paired-affine-pairs.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `shared-factor` | 26,223,468 | 3.7941 → 3.6917 | 2.3861 → 2.4718 | 3.8469 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `shared-factor` | 9,973,948 → 9,994,212 (-0.20%) | 9,297,291 → 9,315,321 (-0.19%) | 6,866,512 → 6,895,584 (-0.42%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `shared-direct` | 10,160,796 | +15,005,028 | 1.587 | 0.546 |
| `shared-factor` | 9,445,541 | +15,720,283 | 39.486 | 6.369 |
| `shared-formula` | 9,445,541 | +15,720,283 | 35.866 | 5.845 |
| `shared-inline` | 9,445,541 | +15,720,283 | 80.511 | 7.063 |
| `shared-shared` | 9,445,541 | +15,720,283 | 132.395 | 8.254 |

Same-input baseline archives (bytes) · XZ 9 extreme 6,867,572 · Zstandard 19 7,421,335 · Zstandard 3 9,297,292

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#affine-pairs)

### numerical · 25,696,748 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on numerical.](figures/paired-numerical.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `shared-factor` | 25,701,551 | 6.3494 → 6.3486 | 5.5271 → 5.5263 | 6.3498 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `shared-factor` | 15,063,439 → 15,066,887 (-0.02%) | 15,163,679 → 15,166,764 (-0.02%) | 11,665,916 → 11,865,456 (-1.71%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `shared-direct` | 15,272,238 | +10,424,510 | 0.751 | 0.316 |
| `shared-factor` | 15,271,526 | +10,425,222 | 27.673 | 0.546 |
| `shared-formula` | 15,271,526 | +10,425,222 | 27.244 | 0.626 |
| `shared-inline` | 15,271,526 | +10,425,222 | 65.107 | 0.664 |
| `shared-shared` | 15,271,526 | +10,425,222 | 115.195 | 0.686 |

Same-input baseline archives (bytes) · XZ 9 extreme 11,662,476 · Zstandard 19 13,213,336 · Zstandard 3 15,163,683

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#numerical)

### repdigit-witnesses · 22,630,320 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `shared-direct` | 4,499,458 | +18,130,862 | 1.094 | 1.286 | 24,564 / 23,896 |
| `shared-factor` | 4,460,659 | +18,169,661 | 49.224 | 5.501 | 26,224 / 24,232 |
| `shared-inline` | 4,460,659 | +18,169,661 | 79.120 | 2.271 | 27,868 / 24,284 |
| `shared-shared` | 4,460,659 | +18,169,661 | 96.080 | 2.162 | 28,152 / 24,384 |

Same-input baseline archives (bytes) · XZ 9 extreme 2,679,352 · Zstandard 19 3,705,005 · Zstandard 3 4,602,358

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#repdigit-witnesses)

### uniform · 25,165,824 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `shared-direct` | 25,166,508 | -684 | 1.207 | 0.842 |
| `shared-factor` | 25,166,508 | -684 | 58.998 | 0.962 |
| `shared-formula` | 25,166,508 | -684 | 51.896 | 0.356 |
| `shared-inline` | 25,166,508 | -684 | 97.905 | 0.982 |
| `shared-shared` | 25,166,508 | -684 | 172.823 | 1.231 |

Same-input baseline archives (bytes) · XZ 9 extreme 25,167,136 · Zstandard 19 25,166,414 · Zstandard 3 25,166,414

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#uniform)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-shared-factor-forest --project shared-factor-forest --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py shared-shared runs/large/raw/hidden-products runs/paired/shared-factor-forest.json
```

[All paired stream hashes and compressor versions](../large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Sharing amortises the recipe, but only if the same recipe recurs; it recurs in the planted products and not in real data.

## Small-scale results

The planted 24 MiB stream contains independently generated words. One child of a 17-fold product is an exact repunit quotient and the other has fresh random bits. The numerical stream, real affine instructions and uniform control use the same encoder.

Direct, factor-only and formula-only all gave 14,336,766 bytes on the plant. Inline composition gave 13,286,101. Sharing gave 13,097,327, beating inline by 188,774 and whole-file XZ extreme by 212,461. On the numerical data the shared and inline results tied at 15,271,526. On uniform data every profile tied at 25,166,508. [Full archive sizes, times and hashes](../large-scale/results/by-dataset.md)

## Run it

Run these commands from the repository root. The [large-suite instructions](../large-scale/README.md) give input preparation, dependencies and the complete benchmark command.

```sh
mkdir -p runs
python3 research/shared-factor-forest/codec.py encode runs/large/raw/hidden-products runs/products.sff --profile shared
python3 research/shared-factor-forest/codec.py decode runs/products.sff runs/products.restored
cmp runs/large/raw/hidden-products runs/products.restored
```
