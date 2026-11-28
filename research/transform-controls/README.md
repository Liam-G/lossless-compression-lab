# Transform controls: what reshaping can and cannot do

> **Verdict: controls.** On random bytes and on already-compressed data no reshape helps; the price of a
> permutation always eats what sorting saves; re-reading bits in a different symbol size makes normal files
> larger. When data really is hidden inside a bigger alphabet (hex, base64, UTF-16), undoing it is found and
> saves 1–31%.
>
> Part of [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md).

## Question

Every reshaping result in this repository needs a control: what does the same search do on data that has
**no** structure left? And what do changes of alphabet do to ordinary files?

## How it works

```mermaid
flowchart LR
    T["targets: 8 MiB random bytes,<br/>xz output of dickens,<br/>Silesia and Canterbury files"] --> X["2,064 reversible transforms:<br/>delta(w), column regroup(w), k-bit symbols"]
    X --> M["entropy estimates and real archives<br/>(xz -9e, zstd -19, PPMd, bzip2)"]
    M --> V["every container decoded<br/>and compared"]
```

- [`part1_search.py`](part1_search.py): 1,024 delta widths, 1,024 column regroupings and 16 bit-symbol sizes on
  8 MiB of seeded random bytes and on `xz -9e` output of Silesia *dickens*; each candidate is priced by
  entropy estimates and by real xz and zstd archives with a 2-byte header.
- [`part2_perm.py`](part2_perm.py): sort the bytes of *dickens* (very compressible) and add the exact cost of
  naming the permutation, log₂(n! / ∏ count!).
- [`alphabet/`](alphabet): re-read a file's bits as k-bit symbols (k = 1…24), undo hidden alphabets (hex, base64,
  UTF-16 versions of enwik8), relabel byte values (control).

## Results

**Rerun of November 28, 2026** ([data](results/)). Every candidate below was written, compressed, decoded and
compared with the input.

| Target | Back end | No transform | Real archives measured | Best transform | Best − none |
|---|---|---:|---:|---|---:|
| 8 MiB random bytes | xz -9e | 8,389,088 | 89 | 16-bit symbols (= the same bytes) | +2 B |
| 8 MiB random bytes | zstd -19 | 8,388,813 | 89 | 16-bit symbols | +2 B |
| xz output of *dickens* (2,831,212 B) | xz -9e | 2,831,416 | 89 | 16-bit symbols | +2 B |
| xz output of *dickens* | zstd -19 | 2,831,291 | 89 | 16-bit symbols | +2 B |

The 2 bytes are the transform's header: out of 2,064 candidates (delta widths, column regroupings, k-bit
symbols), the ones ranked best by the entropy estimates and then measured for real all lose, and the best of
them is the one that changes nothing.

**Sorting is not free.** Sorting the bytes of *dickens* (10,192,446 B) leaves a file xz stores in **1,932 bytes**.
But the decoder must also learn where every byte goes. For a file with byte counts $c_b$ the number of
arrangements is the multinomial coefficient, so naming one costs

$$
\log_2 \frac{n!}{\prod_b c_b!} = 46{,}194{,}860 \text{ bits} = 5{,}774{,}357 \text{ bytes} \;\approx\; n H_0 ,
$$

and sorted + arrangement = 5,776,289 bytes, twice what xz needs for the file as it is (2,831,212) and 2.5× PPMd
order 8 (2,272,524). Sorting moved the cost into the permutation; it did not remove it.

**Alphabets** (carried over from November 18, 2026; [raw rows](alphabet/results-2026-11-18)). Ratio = archive
with the transform (header included) ÷ archive without it, same back end.

| Experiment | Rows | Best | Median | Worst |
|---|---:|---:|---:|---:|
| Re-read bits as k-bit symbols (Silesia, Canterbury, random) | 30 | 0.973¹ | 1.037 | 1.221 |
| Undo a hidden alphabet (enwik8 as hex, base64, UTF-16) | 4 | **0.692** | 0.856 | 1.005 |
| Relabel the 256 byte values (control) | 2 | 0.995 | 1.005 | 1.043 |

¹ PPMd order 16 on *dickens*, whose own result without the transform was unusually poor; with order 8 the gain
disappears.

## The formula

$$\log_2\frac{n!}{\prod_c n_c!}\;\ge\; n H_0 - O(\log n) \quad\text{(bits to say which arrangement of the sorted bytes was the file)}$$

## Worked example

Sorting the bytes of *dickens* makes it trivially compressible (runs of each byte value), but telling the decoder the original order costs about n·H₀ bits: about what an order-0 coder needed for the original.

## Why it won or lost (theory)

A permutation moves information into its own description; on random or already-compressed data no reversible transform can help (chapter 0, section 2).

## Run it

```sh
python3 research/transform-controls/part1_search.py --dickens "$CORPUS/silesia/dickens" --work runs/tc --outdir runs/tc
python3 research/transform-controls/part2_perm.py --file "$CORPUS/silesia/dickens" --work runs/tc --out runs/tc/part2.json
```
