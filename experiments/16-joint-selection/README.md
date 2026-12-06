# Experiment 16 · Joint selection of compression methods

> **Verdict: loses on real data.** Best real input: Wikipedia text, another 24 MiB, 5.9× larger vs PPMd.
>
> Part of [chapter 5](../../report/5-specialised.md) of the [report](../../report/README.md). Terms: [glossary](../../report/glossary.md).

## Question

Is it worth switching between methods inside one file (for example a formula here, a copy there), once every switch is paid for?

## How it works

```mermaid
flowchart LR
    I["Byte intervals"] --> T["Price formula, rank-one and literal candidates"]
    T --> W["Choose a path covering the whole input"]
```

The encoder compares one method for the whole file, a choice per fixed block, and a choice per variable interval found by dynamic programming.

<details><summary>Technical details</summary>

Does selecting a method at different offsets beat a single method once headers and model resets are fully priced?

The prior mixed archive combines generated blocks with compressed literals. The original formula scanner uses dynamic programming over competing intervals.

**Mechanism and test.** A method can help on one region while interrupting a productive compressed literal stream. Comparing fixed boundaries with variable intervals tests whether moving the cuts pays for restarts and tags.

Each candidate emits a method tag, regenerated width, body length and body. Compare a complete-file choice, choices on fixed 32-byte blocks and variable intervals starting at every byte. At each permitted width try DEFLATE, a direct repdigit from a frozen catalog, or an exact rank-one GF(2) row model with a basis byte and row mask. Variable search uses widths 1, 4, 8, 12, 16, 24, 32, 48 and 64, clipped at EOF, plus a complete-file edge. The regions extension additionally tests ELF headers and frozen constants. Dynamic programming charges a fresh DEFLATE stream at every literal interruption and checks the serialized record bytes against its predicted cost.

The [codec](codec.py) defines the profiles in wire order. Pass a profile name with `encode --profile NAME`. The [benchmark protocol](../../PROTOCOL.md) specifies the common archive header, byte accounting and decoder delivery convention.

</details>

## The formula

$$\min_{\text{cuts}} \sum_{\text{intervals } I}\Big( L(\text{method}_I) + L(I\mid \text{method}_I) \Big)\quad\text{(dynamic programming)}$$

## Worked example

If bytes 0–99 compress best with method A and 100–199 with B, switching once costs a selector and a model reset; switching pays only if the two halves really differ.

## Results on 20 MiB inputs

Every archive below decoded byte-exact. *Our archive* is this project's own format. *Same standard tool* compresses the raw bytes with gzip, zstd or xz, then this project's transform output (its archive without any compressor at its end) with the same tool and settings; shown is the smallest result where the transform helps (bold), or else the smallest result. *Best standard tool* is the smallest of gzip, bzip2, xz, Zstandard, Brotli and PPMd (plus domain codecs for images, page rasters and video) on the raw bytes. *Difference* compares it with our archive, or with the transform followed by a tool where that beats the same tool alone; negative = ours is smaller.

| Input | Kind | Raw bytes | Our archive | Same standard tool: raw → our transform first | Best standard tool | Difference |
|---|---|---:|---:|---:|---:|---:|
| Rendered manual: Graphviz library | real | 24,283,584 | 2,157,752 (`pilot16-intervals-regions`) | 1,375,968 → 1,384,644 (0.6% larger; xz -6, `pilot16-intervals-regions`) | 175,164 (DjVu) | 12.3× larger |
| Wikipedia text, another 24 MiB | real | 25,165,824 | 33,206,752 (`pilot16-fixed`) | 6,743,812 → 7,024,196 (4.2% larger; xz -6, `pilot16-fixed`) | 5,635,275 (PPMd) | 5.9× larger |

### Charts

*Left chart: every measured profile on every input, as a percentage of the raw size (lower is better; standard tools below the line). Other charts: entropy before and after the transform and the change in size with gzip, Zstandard and xz.*

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on manual-library.](figures/paired-manual-library.svg)

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wiki-transfer.](figures/paired-wiki-transfer.svg)

<details><summary>All profiles, timings and entropy tables</summary>

<!-- BEGIN generated project measurements -->

Each archive passed a byte-for-byte round trip. *Bytes saved* is raw size minus archive (and any reference the decoder needs). Timings are one run on a shared desktop.

These tables list every measured profile. The comparison with the best standard tool on each input (gzip, bzip2, xz, Zstandard, Brotli, PPMd and the domain codecs) is the Results table above.

### Archive comparison across inputs

![Delivered size by profile and input, expressed as a percentage of the original. Exact bytes follow in the tables.](figures/archives.svg)

Read down a column to compare methods on identical input. Lower is better. 100% is the raw file size. Where available, standard codecs appear below the dividing line. Near 100%, cells give the exact byte difference from raw (+ means larger). Below 0.1%, they give the exact delivered total. A dash means the combination was unmeasured.

The paired figures below measure preprocessing separately. H0 measures byte frequencies. H1 conditions on the previous byte. The tables give both in bits per byte of their own stream. The figures express model costs per original byte. H0 counts every byte. H1 counts each adjacent pair, omitting the first byte’s marginal cost. Positive compressor savings mean a smaller compressed file.

### manual-library · 24,283,584 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on manual-library.](figures/paired-manual-library.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `pilot16-intervals-regions` | 24,304,207 | 1.0898 → 1.0957 | 0.7688 → 0.7723 | 1.0966 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `pilot16-intervals-regions` | 2,189,641 → 2,208,663 (-0.87%) | 1,903,362 → 1,911,573 (-0.43%) | 1,375,968 → 1,384,644 (-0.63%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) | Peak KiB (encode / decode) |
|---|---:|---:|---:|---:|---:|
| `pilot16-fixed` | 10,520,316 | +13,763,268 | 56.062 | 19.452 | 24,704 / 23,520 |
| `pilot16-intervals-regions` | 2,157,752 | +22,125,832 | 913.789 | 1.369 | 39,716 / 23,580 |
| `pilot16-single` | 2,157,752 | +22,125,832 | 4.051 | 0.881 | 25,204 / 23,652 |

Same-input baseline archives (bytes) · DjVu 202,780 · DjVu (separated foreground) 202,666 · DjVu (wide strips) 175,164 · CCITT Group 4 1,678,602 · JBIG 1,049,864 · 1-bit PNG 1,996,848 · XZ 9 extreme 1,304,420 · Zstandard 19 1,457,017 · Zstandard 3 1,903,366

[Input hash and all measured codecs](../../research/large-scale/results/by-dataset.md#manual-library)

### wiki-transfer · 25,165,824 raw bytes

![Normalized H0 and H1 before and after and compressed savings for each measured profile on wiki-transfer.](figures/paired-wiki-transfer.svg)

Of 1 measured profiles on this input, 0 reduced gzip size, 0 reduced Zstandard size and 0 reduced XZ size. Exact ties count separately from improvements.

**Entropy before and after preprocessing**

| Profile | Prepared bytes | H0 before → after | H1 before → after | Post H0 per raw byte |
|---|---:|---:|---:|---:|
| `pilot16-fixed` | 29,112,457 | 5.0850 → 5.0410 | 3.8807 → 3.6032 | 5.8315 |

**Same compressor on original → prepared bytes**

| Profile | gzip 6 | Zstandard 3 | XZ 6 |
|---|---:|---:|---:|
| `pilot16-fixed` | 9,232,082 → 9,699,889 (-5.07%) | 8,968,455 → 9,427,634 (-5.12%) | 6,743,812 → 7,024,196 (-4.16%) |

**Standalone archives**

| Profile | Archive bytes | Bytes saved vs raw | Encode (s) | Decode (s) |
|---|---:|---:|---:|---:|
| `pilot16-fixed` | 33,206,752 | -8,040,928 | 29.777 | 4.621 |

Same-input baseline archives (bytes) · XZ 9 extreme 6,637,336 · Zstandard 19 6,891,038 · Zstandard 3 8,968,456

[Input hash and all measured codecs](../../research/large-scale/results/by-dataset.md#wiki-transfer)

### Reproduce the large-file comparison

From the repository root, with the pinned inputs and project dependencies installed, replay all published standalone profiles for this folder into a fresh directory.

```sh
python3 research/large-scale/primary.py runs/replay-16-joint-selection --project 16-joint-selection --all-profiles
```

[Dataset preparation](../../research/large-scale/README.md#inputs) · [Archive hashes and settings](../../research/large-scale/results/archives.jsonl)

A separate paired run also records entropy, stream hashes and the three backend sizes.

```sh
mkdir -p runs/paired
python3 research/large-scale/entropy_bench.py pilot16-intervals-regions runs/large/raw/manual-library runs/paired/16-joint-selection.json
```

[All paired stream hashes and compressor versions](../../research/large-scale/results/preprocessing.jsonl)

<!-- END generated project measurements -->

</details>

## Why it won or lost (theory)

Selection can never beat its best ingredient by more than the differences between parts; with weak ingredients (formulas, low rank) the best single method is literal or a general compressor.

## Small-scale results

The mixed control alternates 11 random bytes, a 24-byte arithmetic region, 16 bytes of rank-one rows and an eight-byte constant. Only the generator knows these boundaries. A second positive control changes the repdigit exponent, basis and constant across regions. Test uniform noise and prefixes of two real executables and a medical-image file.

The shortest path is optimal within the stated interval and method catalog. The arithmetic search and rank-one model are bounded subsets of the families in experiments 01 and 07. Full-file DEFLATE can benefit from a larger history than local literal streams.

The [benchmark driver](benchmark.py) freezes the corpus construction. The same seeded uniform control has the first planted input's length. Every profile runs once per file in a fresh worker. [Fixture provenance](../../fixtures/README.md).

On the repeated-motif input the complete-file candidate used 191 bytes and variable selection tied it. On the separate 1,824-byte varying-recipe control, single used 1,369 bytes, variable intervals used 1,158, and adding local regions reduced the archive to 1,020. Zstd used 1,384 bytes on that control.

| Input | Raw bytes | Smallest profile (first on ties) | Archive bytes | Zstd bytes |
|---|---:|---|---:|---:|
| mixed-11-24-16-8 | 354 | single | 191 | 185 |
| uniform | 354 | single | 382 | 367 |
| mixed-varying-recipes | 1,824 | intervals-regions | 1,020 | 1,384 |
| rusage.elf | 512 | single | 175 | 173 |
| scanner.elf | 512 | single | 179 | 179 |
| medical.bin | 512 | single | 141 | 137 |

All 24 profile archives decoded byte for byte. The [trial measurements](results/reference/trials.csv) give timings, peak RSS, metadata, bundle bytes and method details. The [full comparison](results/reference/comparison.csv) includes every profile and both baselines. [Environment and source hashes](results/reference/environment.json).

## Run it

Run from this folder on Linux with Python 3.10 or newer and the Zstd CLI. The codec writes new output files. Choose a fresh directory for each benchmark run.

```sh
python3 ../../lab.py 16 test
python3 ../../lab.py 16 encode ../../fixtures/medical.bin sample.lcx
python3 ../../lab.py 16 decode sample.lcx sample.restored
cmp ../../fixtures/medical.bin sample.restored
python3 ../../lab.py 16 benchmark ../../runs/recheck-16
```
