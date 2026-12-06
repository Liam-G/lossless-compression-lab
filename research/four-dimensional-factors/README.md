# Four-dimensional automata with noisy binary matrix factors

> **Verdict: detector only.** Best real input: Silesia samba (source tarball), +0.6% vs xz -9e. Planted control: 4-D noisy field from a hidden automaton, −67.4% vs brotli -11.
>
> Part of [chapter 3](../../report/3-dynamics.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

In four dimensions (space plus time) with noise, can reversing an automaton recover a low-rank structure, and does the choice among equivalent factor bases change the size?

## How it works

```mermaid
flowchart LR
    V["Same 64 KiB volume"] --> D["Direct coding"]
    V --> R["Reverse parity updates"]
    V --> F["Fit rank-two panels"]
    R --> O["Orbit-only coding"]
    R --> F
    F --> E["Basis + coordinates + exact XOR errors"]
```

The encoder reverses the 4-D evolution, factors each block into two bit matrices plus an error matrix, and tries equivalent bases.

<details><summary>Technical details</summary>

Can inverse evolution recover approximate low rank after motion in four axes? Can equally valid bases yield different coded lengths?

**Mechanism and test.** The planted generator mixes nearly low-rank panels along four axes. Undoing its schedule exposes the factors. The joint and orbit-only archives tie on numerical, Samba and uniform inputs, which bounds the observed incremental benefit of factoring.

Each 64 KiB volume has open time, z, y and packed x axes. Each axis has two parity updates. Linear neighbor-XOR and nonlinear two-neighbor rules have an exact inverse obtained by reversing the schedule. Independently, each 16×8 panel stores two basis rows, two coordinate bit masks and its exact XOR residual. Six binary changes of basis preserve the product. The joint mode ranks predecessor samples and fully prices two candidate factorizations plus the step-zero factorization. Stored bases and coordinates are sufficient to decode.

</details>

## The formula

$$X = F^{\,t}(U V \oplus E)\;\text{in 4-D (space × time)},\qquad UV = (UP)(P^{-1}V)$$

## Worked example

A noisy 4-D field built from a rank-2 core: after undoing the evolution, two binary factors plus a sparse error mask describe each block.

## Example with real data

**Real data: 32 bytes of Wikipedia as a 16×16 bit matrix, factorised over GF(2) (1+1 = 0) as M = U·V ⊕ E with rank 2.** Rank of this M: 13 (full = 16). The fit is a local search: one start can get stuck, so the best of 32 random starts is shown.

```text
M (32 bytes of text,    U (16×2)    V (2×16)            E = M ⊕ U·V     
16×16 bits)                                             47 of 256 ones  
0010011100100111        11          0110000101100100    0010000000100010
0010011101000001        01          0110011001100001    0100000100100000
0110111001100001        01                              0000100000000000
0111001001100011        01                              0001010000000010
0110100001101001        01                              0000111000001000
0111001101101101        10                              0001001000001001
0010011100100111        11                              0010000000100010
0010011100100000        01                              0100000101000001
0110111101110010        01                              0000100100010011
0110100101100111        10                              0000100000000011
0110100101101110        10                              0000100000001010
0110000101110100        10                              0000000000010000
0110010101100100        10                              0000010000000000
0010000001100001        01                              0100011000000000
0111001100100000        10                              0001001001000100
0110000100100000        10                              0000000001000100
```

**Planted control: a true rank-2 matrix is rebuilt with E = 0.**

```text
planted M = U·V     U found    V found             E               
(rank 2, 8×16)                                     0 ones          
0011100011110011    11         0010111011100100    0000000000000000
0010111011100100    10         0001011000010111    0000000000000000
0010111011100100    10                             0000000000000000
0001011000010111    01                             0000000000000000
0001011000010111    01                             0000000000000000
0000000000000000    00                             0000000000000000
0001011000010111    01                             0000000000000000
0000000000000000    00                             0000000000000000
```

## Entropy before and after

| Input | Stream | H₀ | H₁ | H₂ | adaptive order-2 | gzip | bzip2 | xz | PPMd | CM3 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Silesia samba (source tarball) | original | 6.095 | 4.217 | 2.744 | 3.082 | 5,408,266 | 4,549,759 | 3,739,524 | 3,875,759 | 2,963,150 |
| Silesia samba (source tarball) | `four-direct` | 6.095 | 4.217 | 2.744 | 3.083 | 5,410,905 | 4,552,202 | 3,742,592 | 3,877,618 | 2,964,784 |

*Entropies in bits per **original** byte (H: plug-in, optimistic; adaptive: what a decoder that learns as it goes really pays). Sizes in bytes: gzip -9, bzip2 -9, xz -9e, PPMd order 10 (round-trip checked) and CM3 (our context mixer, cost only). A transform makes data more compressible for a tool when the second row is smaller than the first. Measured November 2026 with [`entropy_ladder.py`](../../research/large-scale/entropy_ladder.py).*

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without any compressor at its end) with the same tool and settings; shown is the smallest result where the transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares it with our archive, or with the transform followed by a tool where that beats the same tool alone; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Silesia numerical files (mr + x-ray + sao) | real | 25,696,748 | 16,013,206 (`four-joint`) | 11,665,916 → 11,761,332 (0.8% larger; xz -6, `four-direct`) | 11,045,191 (PPMd) | +45.0% |
| Silesia samba (source tarball) | real | 21,606,400 | 5,843,228 (`four-direct`) | 3,766,340 → 3,763,311 (**0.1% smaller**; brotli -11, `four-direct`) | 3,739,524 (xz -9e) | +0.6% |
| 4-D noisy field from a hidden automaton | planted | 25,165,824 | 9,414,787 (`four-joint`) | 25,063,412 → 8,109,204 (**67.6% smaller**; xz -6, `four-joint`) | 24,900,193 (brotli -11) | **−67.4%** |
| Uniform random bytes | control | 25,165,824 | 25,168,140 (`four-direct`) | 25,166,413 → 25,168,729 (2,316 bytes larger; zstd -3, `four-direct`) | 25,165,869 (brotli -11) | +0.0090% |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on noisy-spacetime.](figures/paired-noisy-spacetime.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on numerical.](figures/paired-numerical.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on samba.](figures/paired-samba.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on uniform.](figures/paired-uniform.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### noisy-spacetime · 25,165,824 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on noisy-spacetime.](figures/paired-noisy-spacetime.svg)

Of 5 measured profiles on this input, 2 reduced gzip size, 2 reduced Zstandard size and 2 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `four-direct` | 25,168,140 | 7.9645 → 7.9643 | 7.9554 → 7.9552 | 7.9651 |
| `four-equivalent` | 25,168,140 | 7.9645 → 7.9643 | 7.9554 → 7.9552 | 7.9651 |
| `four-joint` | 34,605,324 | 7.9645 → 3.2005 | 7.9554 → 2.0327 | 4.4010 |
| `four-orbit` | 25,168,140 | 7.9645 → 6.8486 | 7.9554 → 5.9360 | 6.8492 |
| `four-rank` | 25,168,140 | 7.9645 → 7.9643 | 7.9554 → 7.9552 | 7.9651 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `four-direct` | 25,042,968 → 25,045,207 (-0.01%) | 25,166,413 → 25,168,729 (-0.01%) | 25,063,412 → 25,065,264 (-0.01%) |
| `four-equivalent` | 25,042,968 → 25,045,207 (-0.01%) | 25,166,413 → 25,168,729 (-0.01%) | 25,063,412 → 25,065,264 (-0.01%) |
| `four-joint` | 25,042,968 → 9,362,367 (+62.61%) | 25,166,413 → 9,397,974 (+62.66%) | 25,063,412 → 8,109,204 (+67.65%) |
| `four-orbit` | 25,042,968 → 14,605,439 (+41.68%) | 25,166,413 → 18,781,041 (+25.37%) | 25,063,412 → 10,775,652 (+57.01%) |
| `four-rank` | 25,042,968 → 25,045,207 (-0.01%) | 25,166,413 → 25,168,729 (-0.01%) | 25,063,412 → 25,065,264 (-0.01%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `four-direct` | 25,120,549 | +45,275 | 1.351 | 0.902 |
| `four-equivalent` | 25,120,549 | +45,275 | 7.538 | 1.313 |
| `four-joint` | 9,414,787 | +15,751,037 | 71.639 | 12.335 |
| `four-orbit` | 19,601,212 | +5,564,612 | 46.702 | 7.518 |
| `four-rank` | 25,120,549 | +45,275 | 5.129 | 0.756 |

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#noisy-spacetime)

### numerical · 25,696,748 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on numerical.](figures/paired-numerical.svg)

Of 5 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `four-direct` | 25,699,118 | 6.3494 → 6.3490 | 5.5271 → 5.5269 | 6.3496 |
| `four-equivalent` | 25,699,118 | 6.3494 → 6.3490 | 5.5271 → 5.5269 | 6.3496 |
| `four-joint` | 25,699,118 | 6.3494 → 6.3468 | 5.5271 → 5.5270 | 6.3474 |
| `four-orbit` | 25,699,118 | 6.3494 → 6.3468 | 5.5271 → 5.5270 | 6.3474 |
| `four-rank` | 25,699,118 | 6.3494 → 6.3490 | 5.5271 → 5.5269 | 6.3496 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `four-direct` | 15,063,439 → 15,065,547 (-0.01%) | 15,163,679 → 15,166,409 (-0.02%) | 11,665,916 → 11,761,332 (-0.82%) |
| `four-equivalent` | 15,063,439 → 15,065,547 (-0.01%) | 15,163,679 → 15,166,409 (-0.02%) | 11,665,916 → 11,761,332 (-0.82%) |
| `four-joint` | 15,063,439 → 15,073,917 (-0.07%) | 15,163,679 → 15,173,109 (-0.06%) | 11,665,916 → 11,775,660 (-0.94%) |
| `four-orbit` | 15,063,439 → 15,073,917 (-0.07%) | 15,163,679 → 15,173,109 (-0.06%) | 11,665,916 → 11,775,660 (-0.94%) |
| `four-rank` | 15,063,439 → 15,065,547 (-0.01%) | 15,163,679 → 15,166,409 (-0.02%) | 11,665,916 → 11,761,332 (-0.82%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `four-direct` | 16,014,181 | +9,682,567 | 1.946 | 1.080 |
| `four-equivalent` | 16,014,181 | +9,682,567 | 10.374 | 1.016 |
| `four-joint` | 16,013,206 | +9,683,542 | 98.398 | 1.591 |
| `four-orbit` | 16,013,206 | +9,683,542 | 49.426 | 1.247 |
| `four-rank` | 16,014,181 | +9,682,567 | 5.019 | 1.167 |

Same-input baseline archives (bytes) · XZ 9 extreme 11,662,476 · Zstandard 19 13,213,336 · Zstandard 3 15,163,683

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#numerical)

### samba · 21,606,400 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on samba.](figures/paired-samba.svg)

Of 5 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `four-direct` | 21,608,392 | 6.0945 → 6.0944 | 4.2167 → 4.2168 | 6.0950 |
| `four-equivalent` | 21,608,392 | 6.0945 → 6.0944 | 4.2167 → 4.2168 | 6.0950 |
| `four-joint` | 21,608,392 | 6.0945 → 6.0944 | 4.2167 → 4.2168 | 6.0950 |
| `four-orbit` | 21,608,392 | 6.0945 → 6.0944 | 4.2167 → 4.2168 | 6.0950 |
| `four-rank` | 21,608,392 | 6.0945 → 6.0944 | 4.2167 → 4.2168 | 6.0950 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `four-direct` | 5,460,531 → 5,463,688 (-0.06%) | 4,957,764 → 4,961,606 (-0.08%) | 3,787,400 → 3,790,252 (-0.08%) |
| `four-equivalent` | 5,460,531 → 5,463,688 (-0.06%) | 4,957,764 → 4,961,606 (-0.08%) | 3,787,400 → 3,790,252 (-0.08%) |
| `four-joint` | 5,460,531 → 5,463,688 (-0.06%) | 4,957,764 → 4,961,606 (-0.08%) | 3,787,400 → 3,790,252 (-0.08%) |
| `four-orbit` | 5,460,531 → 5,463,688 (-0.06%) | 4,957,764 → 4,961,606 (-0.08%) | 3,787,400 → 3,790,252 (-0.08%) |
| `four-rank` | 5,460,531 → 5,463,688 (-0.06%) | 4,957,764 → 4,961,606 (-0.08%) | 3,787,400 → 3,790,252 (-0.08%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `four-direct` | 5,843,228 | +15,763,172 | 1.975 | 1.221 |
| `four-equivalent` | 5,843,228 | +15,763,172 | 12.148 | 0.739 |
| `four-joint` | 5,843,228 | +15,763,172 | 52.373 | 0.861 |
| `four-orbit` | 5,843,228 | +15,763,172 | 39.657 | 1.470 |
| `four-rank` | 5,843,228 | +15,763,172 | 5.621 | 1.424 |

Same-input baseline archives (bytes) · XZ 9 extreme 3,739,524 · Zstandard 19 3,894,675 · Zstandard 3 4,957,768

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#samba)

### uniform · 25,165,824 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on uniform.](figures/paired-uniform.svg)

Of 5 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `four-direct` | 25,168,140 | 8.0000 → 8.0000 | 7.9981 → 7.9981 | 8.0007 |
| `four-equivalent` | 25,168,140 | 8.0000 → 8.0000 | 7.9981 → 7.9981 | 8.0007 |
| `four-joint` | 25,168,140 | 8.0000 → 8.0000 | 7.9981 → 7.9981 | 8.0007 |
| `four-orbit` | 25,168,140 | 8.0000 → 8.0000 | 7.9981 → 7.9981 | 8.0007 |
| `four-rank` | 25,168,140 | 8.0000 → 8.0000 | 7.9981 → 7.9981 | 8.0007 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `four-direct` | 25,169,682 → 25,171,998 (-0.01%) | 25,166,413 → 25,168,729 (-0.01%) | 25,167,136 → 25,169,452 (-0.01%) |
| `four-equivalent` | 25,169,682 → 25,171,998 (-0.01%) | 25,166,413 → 25,168,729 (-0.01%) | 25,167,136 → 25,169,452 (-0.01%) |
| `four-joint` | 25,169,682 → 25,171,998 (-0.01%) | 25,166,413 → 25,168,729 (-0.01%) | 25,167,136 → 25,169,452 (-0.01%) |
| `four-orbit` | 25,169,682 → 25,171,998 (-0.01%) | 25,166,413 → 25,168,729 (-0.01%) | 25,167,136 → 25,169,452 (-0.01%) |
| `four-rank` | 25,169,682 → 25,171,998 (-0.01%) | 25,166,413 → 25,168,729 (-0.01%) | 25,167,136 → 25,169,452 (-0.01%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `four-direct` | 25,168,140 | -2,316 | 0.882 | 0.824 |
| `four-equivalent` | 25,168,140 | -2,316 | 7.082 | 1.470 |
| `four-joint` | 25,168,140 | -2,316 | 59.974 | 0.834 |
| `four-orbit` | 25,168,140 | -2,316 | 48.124 | 0.760 |
| `four-rank` | 25,168,140 | -2,316 | 4.588 | 1.319 |

Same-input baseline archives (bytes) · XZ 9 extreme 25,167,136 · Zstandard 19 25,166,414 · Zstandard 3 25,166,414

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#uniform)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-four-dimensional-factors --project four-dimensional-factors --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py four-direct runs/large/raw/noisy-spacetime runs/paired/four-dimensional-factors.json
```

[All paired stream hashes and compressor versions](../large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

On real data the factor stage is never selected (0 blocks): there is no low rank to find.

## Small-scale results

The 24 MiB plant has slowly changing bases, independently sampled coordinates and a deliberate one-bit error in every other panel. Each volume then evolves a chosen number of steps. The real numerical and Samba inputs and uniform bytes use exactly the same search.

On the plant, direct and equivalent-factor profiles gave 25,120,549 bytes. The orbit alone gave 19,601,212. Combining inverse evolution with factor/residual coding gave 9,414,787. On real numerical data the joint profile tied the orbit-only result of 16,013,206. Samba and uniform data also showed no incremental factor gain. [Full archive sizes, times and hashes](../large-scale/results/by-dataset.md)

### What does factoring add after the automaton?

All five profiles used the same four pinned inputs. The direct profile retains the native record headers. The raw baseline skips those headers. Comparing orbit with joint holds the framing and backend fixed and tests the additional option to fit factors on a predecessor. Comparing direct with rank and equivalent tests those factor choices before reversing any steps.

| Input | Factored blocks selected by joint / total | gzip 6 bytes saved by adding factors | Zstandard 3 bytes saved | XZ 6 bytes saved |
|---|---:|---:|---:|---:|
| `noisy-spacetime` | 384 / 384 | 5,243,072 | 9,383,067 | 2,666,448 |
| `numerical` | 0 / 393 | 0 | 0 | 0 |
| `samba` | 0 / 330 | 0 | 0 | 0 |
| `uniform` | 0 / 384 | 0 | 0 | 0 |

On every input, direct, rank-only and equivalent-basis coding emitted byte-identical prepared streams. On the plant, undoing the evolution first changed that outcome on all 384 blocks. The orbit-only stream had normalized H0 of **6.8492 bits per original byte**. Adding factors lowered it to **4.4010**, even though the prepared stream grew from **25,168,140 to 34,605,324 bytes**. All three backends benefited, by different amounts.

On numerical, Samba and uniform input the orbit and joint prepared hashes match exactly. The zeroes above mean the encoder selected no factor records. On numerical it selected an orbit on just two blocks. That choice saved **975 bytes** in the native block archive, yet cost **6,700 bytes** with whole-stream Zstandard compared with the framed direct profile, and **9,430 bytes** compared with raw Zstandard. The block-wise selection objective and the whole-stream objective can favor different choices.

The paired runs used native archives checked against the previously published SHA-256 for each input and profile. Where profiles already had identical verified archives, one matching native file supplied those profiles. Each pair ran inverse preprocessing and all three compress/decompress comparisons. This is one planted source with specific dynamics, two real files and one uniform control. It establishes a mechanism on this plant and leaves its prevalence on other volumes open. [Native selections and hashes](../large-scale/results/archives.jsonl) · [Prepared stream hashes and backend sizes](../large-scale/results/preprocessing.jsonl)

<details>
<summary>Reproduce the complete five-by-four paired experiment</summary>

From the repository root after building the panel factorizer and preparing the pinned inputs, use a fresh output directory.

```sh
mkdir -p runs/four-paired
for input in noisy-spacetime numerical samba uniform; do
  for profile in direct orbit rank equivalent joint; do
    python3 research/large-scale/entropy_bench.py "four-$profile" \
      "runs/large/raw/$input" "runs/four-paired/$input-$profile.json" || exit 1
  done
done
```

</details>

## Run it

Run these commands from the repository root. The [large-suite instructions](../large-scale/README.md) give input preparation, dependencies and the complete benchmark command.

```sh
mkdir -p runs
python3 research/four-dimensional-factors/control.py runs/spacetime.bin
python3 research/four-dimensional-factors/codec.py encode runs/spacetime.bin runs/spacetime.f4d --profile joint
python3 research/four-dimensional-factors/codec.py decode runs/spacetime.f4d runs/spacetime.restored
cmp runs/spacetime.bin runs/spacetime.restored
```
