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

## Entropy before and after

*Not applicable or not yet measured: this method writes its own archive rather than a reshaped stream for another compressor, or the entropy run has not reached it yet.*

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Our transform → standard tool* reshapes the bytes reversibly and hands the result to gzip, zstd or xz; it is listed only where it beats that same tool on the raw bytes. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares the better of our two columns with it; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Our transform → standard tool | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Q: the record archive as an integer | derived from real | 96,994,187 | 96,994,101 (`qft255`) | — | 96,994,649 (zstd -19) | −0.0006% |
| Neif: a later enwik9 archive | derived from real | 89,346,392 | 89,346,365 (`qft255`) | — | — | — |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

This project's published large-file trials measure complete archives. The effect on gzip, Zstandard or XZ after an isolated preprocessing step is unmeasured here.

### cofattore-Q.base256 · 96,994,187 raw bytes

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `qft255` | 96,994,101 | +86 | 11.244 | 0.675 | 163,716 / 24,244 |
| `rps32` | 96,994,108 | +79 | 19.178 | 0.550 | 152,500 / 19,916 |

Same-input baseline archives (bytes) · XZ 9 extreme 96,998,528 · Zstandard 19 96,994,649 · Zstandard 3 96,996,424

[Input hash and all measured codecs](../large-scale/results/by-dataset.md#cofattore-qbase256)

### neif-archive9 · 89,346,392 raw bytes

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
