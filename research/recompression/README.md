# Recompression: expand compressed data, then compress it better

> **Verdict: works on already-compressed data, exactly when the original compressor was weaker than yours.**
> A gzip file of Wikipedia text is about 8 bits per byte and no compressor shrinks it. Expanded back to the
> text (2.7× larger) plus a 1-byte recipe that rebuilds the gzip file byte for byte, PPMd stores it **38–42%
> smaller**. Files made by bzip2, xz or zstd shrink 17–22% the same way. When the new compressor is not stronger
> than the original one, the gain is zero or negative. The Hutter record archive was made by the strongest model
> there is, so this route makes it larger. Inside a real file (Silesia *mozilla*, which contains ZIP/JAR
> entries), expanding the deflate streams zlib can rebuild makes the file 0.8 MB longer and its xz archive 2.9%
> smaller.
>
> Part of [chapter 0](../../report/0-mission-and-theory.md#4-preprocessing-making-data-more-compressible) and
> [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md).

## Question

The central idea of this project is to temporarily enlarge data so that it becomes more compressible. Is there a
case where that works literally, on data that is already compressed?

## How it works

```mermaid
flowchart LR
    Y["found file y = A(x)<br/>≈ 8 bits/byte"] -->|"expand: x = A⁻¹(y)<br/>2.6–3.7× longer"| X["x, plus recipe r<br/>(which command rebuilds y)"]
    X -->|"stronger compressor B"| Z["archive = B(x) + r"]
    Z -->|"B⁻¹, then A with recipe r"| Y2["y, byte for byte"]
```

The recipe is found by running every level of the producing tool on $x$ and keeping the one whose output equals
$y$ exactly. The tool family is known from the file's own header (gzip `1f 8b`, xz `fd 37 7a 58 5a`, …).

$$
\text{gain} \;=\; |B(y)| \;-\; \big(|B(x)| + |r|\big) \;\approx\; |A(x)| - |B(x)| .
$$

The gain is positive exactly when $B$ models $x$ better than $A$ did: the "already compressed" file was only as
random as $A$'s model could make it.

## Example with real data

64 KiB of *dickens* (Silesia):

```text
text                    65,536 B   H0 = 4.61 bits/byte   "**The Project Gutenberg Etext of ..."
gzip -9                 26,208 B   H0 = 7.99 bits/byte   1f 8b 08 00 00 00 00 00 02 03 a5 bd ed 72 1c 47 ...
xz -9e on the gzip file 26,276 B   (+68 B: looks incompressible)

expand: gunzip          65,536 B   (2.5x longer)   + recipe "gzip -9 -n" (1 byte)
  check: gzip -9 -n of the expanded text == the gzip file, byte for byte
xz -9e on the text      24,404 B   + 1 = 24,405 B  -> 6.9% smaller than the gzip file
```

## Results

Silesia *dickens* (10,192,446 B) and the first 10 MB of enwik8. Every found file was rebuilt byte for byte from
its expansion with the recipe shown ([data](results/results.json)). xz archives were decoded and compared; PPMd
sizes are real 7z archives.

| Input | Found file made by | Found file | Expanded | Recipe | xz -9e: found → expanded + recipe | PPMd order 8: found → expanded + recipe |
|---|---|---:|---:|---|---:|---:|
| dickens | gzip -9 | 3,851,815 | ×2.65 | `gzip -9 -n` | 3,852,076 → 2,831,221 (**−26.5%**) | 3,918,466 → 2,272,509 (**−42.0%**) |
| dickens | bzip2 -9 | 2,799,520 | ×3.64 | `bzip2 -9` | 2,799,728 → 2,831,221 (+1.1%) | 2,831,687 → 2,272,509 (**−19.7%**) |
| dickens | xz -6 | 2,831,684 | ×3.60 | `xz -6` | 2,831,896 → 2,831,221 (−0.02%) | 2,887,428 → 2,272,509 (**−21.3%**) |
| dickens | zstd -19 | 2,849,941 | ×3.58 | `zstd -19` | 2,850,156 → 2,831,221 (−0.7%) | 2,904,950 → 2,272,509 (**−21.8%**) |
| enwik8, 10 MB | gzip -9 | 3,685,289 | ×2.71 | `gzip -9 -n` | 3,685,544 → 2,720,265 (**−26.2%**) | 3,744,369 → 2,317,622 (**−38.1%**) |
| enwik8, 10 MB | bzip2 -9 | 2,916,026 | ×3.43 | `bzip2 -9` | 2,916,240 → 2,720,265 (−6.7%) | 2,957,800 → 2,317,622 (**−21.6%**) |
| enwik8, 10 MB | xz -6 | 2,723,044 | ×3.67 | `xz -6` | 2,723,248 → 2,720,265 (−0.1%) | 2,777,298 → 2,317,622 (**−16.6%**) |
| enwik8, 10 MB | zstd -19 | 2,795,181 | ×3.58 | `zstd -19` | 2,795,392 → 2,720,265 (−2.7%) | 2,849,042 → 2,317,622 (**−18.7%**) |

Read down the xz column: xz gains a lot over gzip, a little over zstd, nothing over xz itself, and **loses** over
bzip2 on *dickens* (bzip2 models that text better than xz). Read down the PPMd column: PPMd beats every one of the
four producers, so every row gains.

## Inside a real file

The same idea on a file that *contains* compressed parts: Silesia *mozilla* (51,220,480 bytes, a tar of the
Mozilla 1.0 binaries) holds 2,310 deflate streams in ZIP/JAR entries, 3,132,001 compressed bytes in total.
[`embedded.py`](embedded.py) replaces every stream that zlib can rebuild byte for byte by its decompressed
content and stores a 13-byte recipe per stream (position, lengths, zlib level); the whole file is then
compressed, decoded, re-deflated and compared with the original ([data](results/embedded-mozilla.json)).

| | Bytes |
|---|---:|
| Original file | 51,220,480 |
| Streams rebuilt exactly by zlib | 1,378 of 2,310 (763,720 of 3,132,001 compressed bytes) |
| Transformed file (**longer**) | 52,029,301 (+808,821) |
| Recipes, xz-compressed | 6,848 |
| xz -9e: original → transformed + recipes | 13,376,240 → **12,992,512 (−2.87%)** |
| PPMd order 8: original → transformed + recipes | 15,976,585 → **15,560,954 (−2.60%)** |

The file got 0.8 MB larger and the archive 384 kB smaller, with only a quarter of the deflate data recovered. The
other 2.37 MB were made by a deflate implementation zlib cannot reproduce exactly; tools such as preflate store the
small differences needed to rebuild those too.

## The record archive

The same route applied to the Hutter Prize archive: $A$ is the record holder's model (a cmix-class context mixer)
and $x$ is enwik9. Expanding is possible in principle (run the record decompressor), but no $B$ we have models
Wikipedia better than $A$: on enwik8 our best compressor, CM3, is 22% larger than cmix
([chapter 6](../../report/6-text.md)). Recompressing the expanded archive with CM3 would make it about that
much **larger**. For this route to shrink the archive, $B$ has to beat the record, which is the prize itself.

## Why (theory)

Compressed data is random only *relative to the model that made it*. Its Kolmogorov complexity is still at most
that of the original text plus the recipe, $K(y) \le K(x) + K(r) + O(1)$, and $K(x)$ can be far below $|A(x)|$ when
$A$ is a weak model. Expansion is how a stronger model gets to see $x$ again.

## Run it

```sh
python3 research/recompression/recompress.py runs/recompression.json ../corpus/silesia/dickens FIRST_10MB_OF_ENWIK8
python3 research/recompression/embedded.py ../corpus/silesia/mozilla runs/embedded-mozilla.json
```

Needs gzip, bzip2, xz, zstd and 7z on the path (the recipe must be made by the same tool version that made the
found file).
