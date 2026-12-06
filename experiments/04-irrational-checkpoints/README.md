# Experiment 04 · Irrational sums, backtracking and checkpoints

> **Verdict: loses on real data.** Best real input: Wikipedia text, another 24 MiB, 4.8× larger vs PPMd.
>
> Part of [chapter 2](../../report/2-formulas.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Can digits of sums of square roots (like √2 − √3 + √5) reproduce pieces of a file, with occasional restarts when they stop matching?

## How it works

```mermaid
flowchart LR
    I["Digit string"] --> T["Match a root-sum prefix or split at a checkpoint"]
    T --> W["Emit catalog index, alphabet rank or literal"]
```

The encoder searches signed sums of up to four square roots, certifies how many digits match, and stores the coefficients plus checkpoint positions where a new sum takes over.

<details><summary>Technical details</summary>

When are signed sums of square roots cheaper than literal alphabet ranks, and when do extra segment indices repay their cost?

The interactive lab searches positive and signed combinations, certifies digit matches, and compares single-sum and checkpoint plans on short strings.

**Mechanism and test.** A catalog entry replaces many digits only when the decoder can regenerate the same prefix. Checkpoints recover partial matches but introduce tags. Packed alphabet ranks provide a separate explanation for savings on random digits.

Treat each 12-byte group as a string, including the final short group. Use the first two or four roots of 2, 3, 5 and 7, with coefficients in {0,1} or {−1,0,1}. Scaled integer square-root bounds certify the entire fractional prefix in base 10 or 36. A one-byte tag gives the mode and span. Transmit raw bytes, a packed alphabet rank, or a one-byte index into the deterministic sum table. Checkpoint profiles use dynamic programming over splits and whole profiles require one segment. Alphabet and catalog settings are conveyed once by the file profile.

The [codec](codec.py) defines the profiles in wire order. Pass a profile name with `encode --profile NAME`. The [benchmark protocol](../../PROTOCOL.md) specifies the common archive header, byte accounting and decoder delivery convention.

</details>

## The formula

$$S=\sum_i c_i\,\alpha_i,\quad c_i\in\{-1,0,1\},\qquad \text{digits}_k = \big\lfloor b^{k}\,(S-\lfloor S\rfloor)\big\rfloor$$

## Worked example

√2 + √3 = 3.14626…, close to π for two digits. A sum of up to 4 roots from a catalogue of 32 has about 3⁴·C(32,4) ≈ 2.9 million variants (21 bits): enough to match about 21 bits, i.e. 6 decimal digits, of an arbitrary target.

## Example with real data

**Digits of a sum of roots compared with a target.**

```text
√2 + √3       = 3.146264369941…
π             = 3.14159265358…
matching digits: 3.14 (3 digits) out of a catalogue of millions of sums
```

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without any compressor at its end) with the same tool and settings; shown is the smallest result where the transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares it with our archive, or with the transform followed by a tool where that beats the same tool alone; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Wikipedia text, another 24 MiB | real | 25,165,824 | 27,248,340 (`pilot04-10-2-signed-checkpoints`) | 6,743,812 → 7,028,584 (4.2% larger; xz -6, `pilot04-10-2-signed-checkpoints`) | 5,635,275 (PPMd) | 4.8× larger |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wiki-transfer.](figures/paired-wiki-transfer.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### wiki-transfer · 25,165,824 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wiki-transfer.](figures/paired-wiki-transfer.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `pilot04-10-2-signed-checkpoints` | 27,248,340 | 5.0850 → 5.1326 | 3.8807 → 3.6508 | 5.5573 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `pilot04-10-2-signed-checkpoints` | 9,232,082 → 9,632,578 (-4.34%) | 8,968,455 → 9,311,936 (-3.83%) | 6,743,812 → 7,028,584 (-4.22%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `pilot04-10-2-signed-checkpoints` | 27,248,340 | -2,082,516 | 1143.816 | 2.338 |

Same-input baseline archives (bytes) · XZ 9 extreme 6,637,336 · Zstandard 19 6,891,038 · Zstandard 3 8,968,456

[Input hash and all measured codecs](../../research/large-scale/results/by-dataset.md#wiki-transfer)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-04-irrational-checkpoints --project 04-irrational-checkpoints --all-profiles
```

[Dataset preparation](../../research/large-scale/README.md#inputs) · [Archive hashes and settings](../../research/large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py pilot04-10-2-signed-checkpoints runs/large/raw/wiki-transfer runs/paired/04-irrational-checkpoints.json
```

[All paired stream hashes and compressor versions](../../research/large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Digits of irrational numbers are believed to be normal (random-looking), so matching them is a search among G candidates: about log₂ G bits found, log₂ G bits to say which.

## Small-scale results

Concatenate generated four-character prefixes or full 12-character catalog strings. Random alphabet controls complement uniform random bytes. Real controls use two collections of lowercase identifier tokens normalized to fixed-width records.

The pilot operates on fixed-width collections and on prefixes up to 12 digits. It exhausts these small coefficient catalogs and uses exact segmentation over that catalog.

The [benchmark driver](benchmark.py) freezes the corpus construction. The same seeded uniform control has the first planted input's length. Every profile runs once per file in a fresh worker. [Fixture provenance](../../fixtures/README.md).

The full signed four-root catalog encoded the 192-byte collection of generated 12-digit decimal prefixes in 44 bytes.

| Input | Raw bytes | Smallest profile (first on ties) | Archive bytes | Zstd bytes |
|---|---:|---|---:|---:|
| base10-prefix4 | 192 | 10-2-positive-whole | 108 | 110 |
| uniform | 192 | 10-2-positive-whole | 220 | 205 |
| base10-prefix12 | 192 | 10-4-signed-whole | 44 | 107 |
| random-base10 | 192 | 10-2-positive-whole | 108 | 106 |
| base36-prefix4 | 192 | 36-4-signed-checkpoints | 108 | 166 |
| base36-prefix12 | 192 | 36-4-signed-whole | 44 | 163 |
| random-base36 | 192 | 36-2-positive-whole | 156 | 165 |
| identifiers-codec.txt | 768 | 36-2-positive-checkpoints | 443 | 307 |
| identifiers-grammar.txt | 768 | 36-2-positive-checkpoints | 474 | 330 |

All 144 profile archives decoded byte for byte. The [trial measurements](results/reference/trials.csv) give timings, peak RSS, metadata, bundle bytes and method details. The [full comparison](results/reference/comparison.csv) includes every profile and both baselines. [Environment and source hashes](results/reference/environment.json).

### Checkpoint accounting for four-character planted base-36 prefixes

| Profile | Archive bytes | Segments | Catalog index bytes | Generated characters |
|---|---:|---:|---:|---:|
| 36-4-signed-whole | 156 | 16 | 0 | 0 |
| 36-4-signed-checkpoints | 108 | 48 | 48 | 192 |

## Run it

Run from this folder on Linux with Python 3.10 or newer and the Zstd CLI. The codec writes new output files. Choose a fresh directory for each benchmark run.

```sh
python3 ../../lab.py 04 test
python3 ../../lab.py 04 encode ../../fixtures/identifiers-codec.txt sample.lcx
python3 ../../lab.py 04 decode sample.lcx sample.restored
cmp ../../fixtures/identifiers-codec.txt sample.restored
python3 ../../lab.py 04 benchmark ../../runs/recheck-04
```
