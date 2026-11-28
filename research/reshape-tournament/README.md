# Reshape tournament: 381 reversible chains × 3 compressors

> **Verdict: small gains for weak compressors only.** On the first 10 MB of enwik8 the best chain (word codes,
> then BWT) makes xz 5.7% and zstd 2.9% smaller. Nothing comes close to a strong model: plain PPMd is 10% smaller
> than the best xz chain. Expanding the data (base 2, 3, 4) or compressing twice never helps.
>
> Part of [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md).

## Question

Rather than guess which transform might help text, try them all: every reversible reshape, alone and in pairs,
in front of every ordinary compressor, each checked by decoding.

## How it works

```mermaid
flowchart LR
    T["10 MB of enwik8"] --> V["19 reversible views: BWT, MTF, delta, XOR,<br/>reverse, bit planes, base 2/3/4, transposes,<br/>capital flags, word codes, field split, xz, zstd, …"]
    V --> P["every view alone and every ordered pair<br/>(381 chains)"]
    P --> C["zstd -19, bzip2 -9, xz -9e"]
    C --> R["decode and compare (SHA-256), rank"]
```

[`arena.py`](arena.py) runs the chains; [`view.cpp`](view.cpp) implements the byte-level views; word codes and
capital flags come from [`text-views/textfront.py`](../text-views/textfront.py). Chains that would grow the data
past a size cap or that fail the round trip are dropped and logged.

## Results

First 10,000,000 bytes of enwik8. Re-verified November 28, 2026 ([log](results/cheap.log),
[data](results/cheap.jsonl)): 339 of the 381 chains ran and decoded back to the input; the other 42 do not apply
(the text views need spare byte values, and after MTF or delta none are left). Every size below matches the
November 24 run except "xz, then xz again" (within 200 bytes).

| Chain | Bytes after the chain | zstd -19 | bzip2 -9 | xz -9e |
|---|---:|---:|---:|---:|
| none | 10,000,000 | 2,793,624 | 2,916,026 | 2,720,256 |
| **word codes → BWT** | 6,567,634 | **2,713,163** (−2.9%) | 2,913,909 | **2,564,696** (−5.7%) |
| word codes | 6,567,626 | 2,740,943 | **2,755,698** (−5.5%) | 2,639,496 |
| capital flags | 10,336,766 | 2,773,210 | 2,914,017 | 2,706,244 |
| BWT | 10,000,008 | 2,781,511 | 3,090,296 | 2,629,496 (−3.3%) |
| base 2 (8× larger) | 80,000,000 | 3,554,001 | 4,305,089 | 2,880,016 |
| xz, then xz again | 2,720,256 | 2,720,332 | 2,732,712 | 2,720,452 |
| *PPMd order 10 on the raw text* | | | | *2,302,168* |

## The formula

$$\text{gain}_C(T) = |C(x)| - |C(T(x))| - L(T),\qquad \text{expected to shrink as } C \text{ gets stronger}$$

## Worked example

Word codes replace frequent words by short codes: `the` → one byte. bzip2 (which sees only one block of 900 kB at a time and no word model) gains 5.5%; PPMd, which already predicts whole words well, gains nothing.

## Why it won or lost (theory)

Each reshape helps a compressor exactly where its model is weak; plain PPMd beats every chain built for xz.

## Run it

```sh
make -C research lab
head -c 10000000 "$CORPUS/enwik8/enwik8" > runs/e10m
python3 research/reshape-tournament/arena.py cheap runs/e10m runs/arena-work runs/arena.jsonl
```
