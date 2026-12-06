# Experiment 08 · Equivalent matrix factors and error masks

> **Verdict: loses on real data.** Best real input: Silesia numerical files (mr + x-ray + sao), 2.2× larger vs PPMd.
>
> Part of [chapter 3](../../report/3-dynamics.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

A bit matrix written as U × V plus errors has many equally valid (U, V) pairs. Does picking the pair that is cheapest to store make the archive smaller?

## How it works

```mermaid
flowchart LR
    I["Rows in a binary panel"] --> T["Change basis and transform coordinates inversely"]
    T --> W["Store both factors and unchanged XOR errors"]
```

The encoder fixes the rank and the error mask, then changes the factor basis to the version whose U and V cost fewest bits.

<details><summary>Technical details</summary>

Can changing a GF(2) factor basis reduce the archive while preserving both the prediction and its exact error mask?

The matrix laboratory serializes U, V and E such that M = UV XOR E. The source thesis proposes the additional equivalent-basis comparison.

**Mechanism and test.** Equivalent bases reconstruct the same panel and preserve the error mask. Any size change at fixed residual comes from representing the factor coordinates and basis rows.

Treat 16 rows of eight bits as a matrix. Greedily choose two basis vectors from observed rows to reduce residual Hamming weight. For each row choose the nearest of four products. Test the initial basis, swaps, elementary XOR, and a search over the six invertible two-coordinate basis transforms. Apply the corresponding inverse operation to the coordinates. Serialize both coordinate columns and both basis rows as varints, and DEFLATE the unchanged E stream. Metadata gives the U and V lengths. Actual U, V and E bytes are recorded separately.

The [codec](codec.py) defines the profiles in wire order. Pass a profile name with `encode --profile NAME`. The [benchmark protocol](../../PROTOCOL.md) specifies the common archive header, byte accounting and decoder delivery convention.

</details>

## The formula

$$U V = (U P)(P^{-1} V)\quad\text{for every invertible } P\text{ over GF(2)}$$

## Worked example

With U = [[1,0],[1,1]] and P swapping the two columns, UP = [[0,1],[1,1]] and P⁻¹V swaps the rows of V: the product is the same, but one pair may have fewer ones and code cheaper.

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

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without any compressor at its end) with the same tool and settings; shown is the smallest result where the transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares it with our archive, or with the transform followed by a tool where that beats the same tool alone; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Silesia numerical files (mr + x-ray + sao) | real | 25,696,748 | 24,565,555 (`pilot08-search`) | 11,665,916 → 18,744,596 (60.7% larger; xz -6, `pilot08-search`) | 11,045,191 (PPMd) | 2.2× larger |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on numerical.](figures/paired-numerical.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### numerical · 25,696,748 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on numerical.](figures/paired-numerical.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `pilot08-search` | 37,555,985 | 6.3494 → 5.1411 | 5.5271 → 4.6021 | 7.5137 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `pilot08-search` | 15,063,439 → 21,902,467 (-45.40%) | 15,163,679 → 21,497,383 (-41.77%) | 11,665,916 → 18,744,596 (-60.68%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `pilot08-search` | 24,565,555 | +1,131,193 | 800.557 | 29.549 |

Same-input baseline archives (bytes) · XZ 9 extreme 11,662,476 · Zstandard 19 13,213,336 · Zstandard 3 15,163,683

[Input hash and all measured codecs](../../research/large-scale/results/by-dataset.md#numerical)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-08-equivalent-factors --project 08-equivalent-factors --all-profiles
```

[Dataset preparation](../../research/large-scale/README.md#inputs) · [Archive hashes and settings](../../research/large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py pilot08-search runs/large/raw/numerical runs/paired/08-equivalent-factors.json
```

[All paired stream hashes and compressor versions](../../research/large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Choosing among equivalent bases is a small search; it can trim the factors of a low-rank matrix but cannot help when there is no low rank to begin with.

## Small-scale results

Construct rank-two matrices with two independent rows, then add four errors in isolated cells, a burst or a single row. Evaluate the same predictors on fax and medical-image bytes.

The factor budget is two columns. Degenerate inputs can use fewer independent vectors. Initial factors are fitted from observed rows, so the resulting E need not equal the planted noise.

The [benchmark driver](benchmark.py) freezes the corpus construction. The same seeded uniform control has the first planted input's length. Every profile runs once per file in a fresh worker. [Fixture provenance](../../fixtures/README.md).

The full equivalent-basis search reduced the isolated-error archive from 281 to 276 bytes with the same residual.

| Input | Raw bytes | Smallest profile (first on ties) | Archive bytes | Zstd bytes |
|---|---:|---|---:|---:|
| isolated | 384 | search | 276 | 386 |
| uniform | 384 | search | 559 | 397 |
| burst | 384 | search | 272 | 363 |
| one-row | 384 | search | 286 | 347 |
| fax.bin | 512 | initial | 157 | 22 |
| fax-mid.bin | 512 | initial | 195 | 80 |
| medical.bin | 512 | xor | 283 | 137 |

All 28 profile archives decoded byte for byte. The [trial measurements](results/reference/trials.csv) give timings, peak RSS, metadata, bundle bytes and method details. The [full comparison](results/reference/comparison.csv) includes every profile and both baselines. [Environment and source hashes](results/reference/environment.json).

### Factor and error bytes on the isolated-error control

| Basis search | Coordinate columns U | Basis rows V | Mask E |
|---|---:|---:|---:|
| initial | 124 | 73 | 70 |
| swap | 124 | 73 | 70 |
| xor | 123 | 72 | 70 |
| search | 121 | 71 | 70 |

## Run it

Run from this folder on Linux with Python 3.10 or newer and the Zstd CLI. The codec writes new output files. Choose a fresh directory for each benchmark run.

```sh
python3 ../../lab.py 08 test
python3 ../../lab.py 08 encode ../../fixtures/medical.bin sample.lcx
python3 ../../lab.py 08 decode sample.lcx sample.restored
cmp ../../fixtures/medical.bin sample.restored
python3 ../../lab.py 08 benchmark ../../runs/recheck-08
```
