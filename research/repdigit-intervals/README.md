# Adaptive repdigit intervals

> **Verdict: no meaningful gain on real data.** Best real input: Q: the record archive as an integer, −0.0006% vs zstd -19.
>
> Part of [chapter 2](../../report/2-formulas.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Do repdigit numbers appear at useful positions inside the record archive Q?

## How it works

```mermaid
flowchart LR
    I["Byte intervals"] --> T["Match direct repdigits, quotients or products"]
    T --> W["Store offset, width and recipe plus literal gaps"]
```

Every byte offset is tried as the start of a repdigit or repdigit quotient; dynamic programming picks the set of non-overlapping replacements that saves most.

<details><summary>Technical details</summary>

Do repdigit ratios occur at profitable positions inside the real cofactor Q? This experiment tries each useful byte offset and selects a set of disjoint replacements by dynamic programming.cpp}`.

**Mechanism and test.** A match must save more than its offset and parameters. Relaxing the allowed span can uncover longer profitable matches, but sparse hits on a large file still have little effect on its total size.

RPS1 caps each interval at 32 bytes and enumerates arithmetic descriptions up to 28 bits. It compares fixed 32-byte boundaries, movable intervals with direct repdigits, exact cross-base quotients and zero runs. A 12-byte header carries source size and record count. Every substitution pays for a 4-byte offset, a byte width, a recipe length and its packed recipe. Literal gaps fill the rest. QFT1 extends the maximum interval to 255 bytes and permits a small prime as a multiplier.

</details>

## The formula

$$\max_{\text{disjoint } I}\;\sum_I \big(8|I| - L(\text{offset}) - L(\text{width}) - L(\text{recipe})\big)$$

## Worked example

A 16-byte run of 0x00 is G(2,0,…) trivially; a 7-byte value equal to 3·(10¹⁶−1)/9 is a decimal repdigit. Each costs an offset of about 27 bits in a 97 MB file before any gain.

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
| Q: the record archive as an integer | derived from real | 96,994,187 | 96,994,101 (`qft255`) | 96,996,420 → 96,996,334 (86 bytes smaller; zstd -3, `qft255`) | 96,994,649 (zstd -19) | −0.0006% |
| Neif: a later enwik9 archive | derived from real | 89,346,392 | 89,346,365 (`qft255`) | 89,348,448 → 89,348,421 (27 bytes smaller; zstd -3, `qft255`) | — | — |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on cofattore-Q.base256.](figures/paired-cofattore-Q.base256.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on neif-archive9.](figures/paired-neif-archive9.svg)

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

Of 1 measured profiles on this input, 0 reduced gzip size, 1 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `qft255` | 96,994,101 | 8.0000 → 8.0000 | 7.9995 → 7.9995 | 8.0000 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `qft255` | 97,007,989 → 97,008,075 (-0.00%) | 96,996,420 → 96,996,334 (+0.00%) | 96,998,528 → 96,998,540 (-0.00%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `qft255` | 96,994,101 | +86 | 11.244 | 0.675 | 163,716 / 24,244 |
| `rps32` | 96,994,108 | +79 | 19.178 | 0.550 | 152,500 / 19,916 |

Same-input baseline archives (bytes) · XZ 9 extreme 96,998,528 · Zstandard 19 96,994,649 · Zstandard 3 96,996,424

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#cofattore-qbase256)

### neif-archive9 · 89,346,392 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on neif-archive9.](figures/paired-neif-archive9.svg)

Of 1 measured profiles on this input, 1 reduced gzip size, 1 reduced Zstandard size and 1 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `qft255` | 89,346,365 | 8.0000 → 8.0000 | 7.9995 → 7.9995 | 8.0000 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `qft255` | 89,360,630 → 89,360,594 (+0.00%) | 89,348,448 → 89,348,421 (+0.00%) | 89,350,880 → 89,350,852 (+0.00%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `qft255` | 89,346,365 | +27 | 8.741 | 0.680 | 156,652 / 24,264 |
| `rps32` | 89,346,365 | +27 | 18.771 | 0.326 | 145,024 / 19,820 |

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#neif-archive9)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-repdigit-intervals --project repdigit-intervals --all-profiles
```

[Dataset preparation](../large-scale/README.md#inputs) · [Archive hashes and settings](../large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py qft255 runs/large/raw/cofattore-Q.base256 runs/paired/repdigit-intervals.json
```

[All paired stream hashes and compressor versions](../large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Naming the position in an N-byte file costs log₂ N ≈ 27 bits, so a stretch must save more than that just to break even.

## Small-scale results

The primary trial measures `qft255` on the complete `cofattore-Q.base256` input (96,994,187 raw bytes). The runner invokes a separate decoder and compares the reconstructed file byte for byte. The earlier measurements below retain their original input sizes.

On full Q, fixed RPS1 blocks occupied 96,994,199 bytes. Moving the boundaries and enabling all families produced 96,994,108 bytes, saving 79 bytes over the input. The selected intervals were six direct repdigits and three zero runs. On the 184,958-byte plant, adding quotients reduced 148,418 bytes to 116,299. The random control paid only the header. [RPS1 replay](results/intervals.jsonl)

QFT1 reached 96,994,101 bytes on Q, saving 86 bytes over the input. The full-width solution used six direct repdigits and two zero runs. Enabling prime-scaled quotients added no savings to that solution. The same implementation selected them on its planted input. All distinct archive selections in the evaluation were reconstructed and compared in a separate process. [QFT1 replay and selected recipe families](results/products.json)

## Run it

```sh
mkdir -p runs
python3 research/repdigit-intervals/benchmark.py runs/intervals --q "$Q"
python3 research/repdigit-intervals/quotient_trial.py bench "$Q" research/build/product-scan runs/products
python3 research/repdigit-intervals/quotient_trial.py decode runs/products/Q.qft runs/products/restored
cmp "$Q" runs/products/restored
```

The drivers generate seeded planted and random controls and preserve the winning real archive in the output directory. RPS1 also accepts a single file via `codec.py encode INPUT OUTPUT --scanner research/build/interval-scan` and `codec.py decode ARCHIVE RESTORED`.
