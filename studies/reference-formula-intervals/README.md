# Reference copies, local formulas and interval selection

> **Verdict: loses on real data.** Best real input: NumPy release given the previous one, 8.7× larger vs xz -9e.
>
> Part of [chapter 5](../../report/5-specialised.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Experiments 12, 15 and 16 combined: when a file mixes copies of a reference with generated stretches, does choosing between them per interval pay for the bookkeeping?

## How it works

```mermaid
flowchart LR
    I["Target plus reference"] --> T["Collect local recipes and external copies"]
    T --> W["Choose intervals and charge the reference if used"]
```

A per-interval selector chooses literal, reference copy or formula, and the result is compared with each method alone.

<details><summary>Technical details</summary>

When a target contains both movable reference spans and generated spans, does their joint selection repay its metadata?

**Mechanism and test.** Reference matches and local recipes can overlap. The interval algorithm counts each covered span once and tracks the first external-reference charge. Compare patch-only and delivered totals before concluding that a mixed representation wins.

Experiment 12 proposes variable-offset reference copies. Experiment 15 proposes local headers, constants, runs and backward copies. The interval selection from experiment 16 is extended with a state indicating whether the external reference digest has already been paid. Every record includes target offset, width, kind, recipe size and recipe. Untouched bytes remain literal. The decoder checks the reference SHA-256 whenever an external copy was selected.

</details>

## The formula

$$\min \sum_I \min\{L_{\text{literal}}(I),\,L_{\text{copy}}(I\mid\text{ref}),\,L_{\text{formula}}(I)\}$$

## Worked example

In a new software release most intervals are copies of the old one, a few are new code, and almost none is a formula.

## Entropy before and after

*Not applicable or not yet measured: this method writes its own archive rather than a reshaped stream for another compressor, or the entropy run has not reached it yet.*

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Our transform → standard tool* reshapes the bytes reversibly and hands the result to gzip, zstd or xz; it is listed only where it beats that same tool on the raw bytes. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares the better of our two columns with it; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Our transform → standard tool | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| NumPy release given the previous one | real | 53,800,960 | 72,272,117 (`study19-mixed`) | — | 8,272,288 (xz -9e) | 8.7× larger |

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

### numpy-update · 53,800,960 raw bytes

**Standalone archives**

| Profile | Archive bytes | Archive + required reference (bytes) | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|---:|
| `study19-mixed` (base `numpy-base`) | 18,553,077 | 72,272,117 | -18,471,157 | 679.012 | 15.730 | 45,340 / 23,684 |

Same-input baseline archives (bytes) · XZ 9 extreme 8,272,288 · Zstandard 19 9,104,011 · Zstandard 3 11,502,762

[Input hash and all measured codecs](../../research/large-scale/results/by-dataset.md#numpy-update)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-reference-formula-intervals --project reference-formula-intervals --all-profiles
```

[Dataset preparation](../../research/large-scale/README.md#inputs) · [Archive hashes and settings](../../research/large-scale/results/archives.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Copies carry the information; formulas rarely apply; the selector costs bytes.

## Small-scale results

Inputs include a planted copy/run mixture, a matched-size random control, two actual Statico source revisions and two packaged versions of the same PNG. The new-recipient figure includes the complete raw base only when a selected record requires it.

The following table records the original small diagnostic. The primary benchmark follows it.

The mixed archive needed 66 bytes on the planted update and 1,090 bytes when delivering the base as well. The formulas-only archive required 1,042 bytes and was independently decodable.

| Input | Profile | Raw bytes | Archive | Archive plus required base | Zstd |
|---|---|---:|---:|---:|---:|
| copied-and-generated | copies | 1222 | 259 | 1283 | 1046 |
| copied-and-generated | formulas | 1222 | 1042 | 1042 | 1046 |
| copied-and-generated | mixed | 1222 | 66 | 1090 | 1046 |
| uniform | copies | 1222 | 1235 | 1235 | 1235 |
| uniform | formulas | 1222 | 1235 | 1235 | 1235 |
| uniform | mixed | 1222 | 1235 | 1235 | 1235 |
| src | copies | 967 | 240 | 1016 | 526 |
| src | formulas | 967 | 829 | 829 | 526 |
| src | mixed | 967 | 233 | 1009 | 526 |
| logo | copies | 1678 | 1691 | 1691 | 1691 |
| logo | formulas | 1678 | 1691 | 1691 | 1691 |
| logo | mixed | 1678 | 1691 | 1691 | 1691 |

All 12 study archives reconstructed their original bytes. The [trial table](results/reference/trials.csv) includes input hashes, side-stream byte counts and single-run timings. [Study implementation](benchmark.py).

## Run it

Run from the repository root on Linux with Python and the Zstd CLI.

```sh
python3 studies/run.py reference-formula-intervals runs/reference-formula-intervals
```
