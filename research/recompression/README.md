# Recompression: expand compressed data, then compress it better

> **Verdict: works on already-compressed data, exactly when the original compressor was weaker than yours.**
> A gzip file of Wikipedia text is about 8 bits per byte and no compressor shrinks it. Expanded back to the
> text (2.7× larger) plus a 1-byte recipe that rebuilds the gzip file byte for byte, PPMd stores it **38–42%
> smaller**. Files made by bzip2, xz or zstd shrink 17–22% the same way. When the new compressor is not stronger
> than the original one, the gain is zero or negative. The Hutter record archive was made by the strongest model
> there is, so this route makes it larger. The same holds inside real files: the official `enwik8.zip` download is
> rebuilt bit for bit from *enwik8* and a **148-byte** recipe, and every one of the 2,310 ZIP/JAR streams in Silesia
> *mozilla* is rebuilt too (the file becomes 13% longer, its xz archive **11% smaller**).
>
> Part of [chapter 0](../../report/0-mission-and-theory.md#4-preprocessing-making-data-more-compressible) and
> [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md).

## Question

The central idea of this project is to temporarily enlarge data so that it becomes more compressible. Is there a
case where that works literally, on data that is already compressed?

## How it works

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/how-enlarge-dark.svg"><img alt="Real bytes drawn as grey squares. A gzip file of 26,208 bytes looks like noise; opened up it is 65,536 bytes of visibly structured text; compressed again with xz it is 24,404 bytes plus a 1-byte recipe, 6.9 percent smaller, while xz directly on the gzip file gains nothing." src="../../report/figures/how-enlarge-light.svg"></picture>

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

## Inside real files

The same idea on files that *contain* compressed parts. A deflate stream (ZIP, JAR, PNG, PDF, gzip) is decided by
three things: which token the encoder chose at each position, where it ended each block, and which Huffman code it
built per block. [`reflate.cpp`](reflate.cpp) decodes a stream, replays zlib's matcher and Huffman tree builder on
the content, and stores only what the replay gets wrong, plus the block lengths.

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/how-recompress-dark.svg"><img alt="Three lines of Dickens split into the letters and copies a deflate stream stores. Below: enwik8.zip is decoded to its text plus a 148-byte recipe; zlib's choices are replayed on the text, so only the block ends are stored." src="../../report/figures/how-recompress-light.svg"></picture>

```mermaid
flowchart LR
    S["deflate stream"] -->|decode| C["content"]
    S -->|decode| T["tokens, block lengths,<br/>Huffman headers"]
    C -->|"replay zlib's matcher<br/>and tree builder"| P["predicted tokens<br/>and headers"]
    T --> D{"same?"}
    P --> D
    D -->|differences + block lengths| R["recipe"]
```

[`zipexpand.py`](zipexpand.py) does this for every ZIP entry in a file, then again inside the expanded entries (the
JARs inside *mozilla* inside `silesia.zip`). Its decoder sees only the expanded file and the recipes, and its output
is compared with the original byte for byte.

| File as found | Streams rebuilt | Wrong predictions | Recipes (xz) | Size: found → expanded | xz -9e: found → expanded + recipes | PPMd order 8: found → expanded + recipes |
|---|---:|---:|---:|---:|---:|---:|
| Silesia *mozilla* (a tar with JARs inside) | 2,310 of 2,310 | 0 | 13,080 | 51,220,480 → 57,933,889 (**+13%**) | 13,376,240 → 11,897,888 (**−11.1%**) | 15,976,585 → 14,291,902 (**−10.5%**) |
| `enwik8.zip`, the official download | 1 of 1 | 0 | **148** | 36,445,475 → 100,000,252 (**+174%**) | 36,447,340 → 24,832,328 (**−31.9%**) | 37,282,071 → 21,413,529 (**−42.6%**) |
| `silesia.zip`, with the JARs inside *mozilla* | 12 + 2,310 | 0 | 13,968 | 68,182,744 → 218,653,043 (**+221%**) | 67,962,096 → 46,936,572 (**−30.9%**) | 69,924,966 → 48,185,503 (**−31.1%**) |

Data: [mozilla](results/zipexpand-mozilla.json), [enwik8.zip](results/zipexpand-enwik8zip.json),
[silesia.zip](results/zipexpand-silesiazip.json). The recipes and all container bytes are counted. xz archives passed
`xz -t`; the PPMd archives were not decoded again.

**Why 148 bytes are enough.** `enwik8.zip` is 21,074,147 tokens in 662 blocks. The replay of zlib level 9 predicts
every token, and the tree builder predicts every block header, so the recipe holds little more than 662 block
lengths. It was checked a second time from scratch: *enwik8* from the corpus, the 148 bytes and the 252 bytes of ZIP
container give back the download exactly, and flipping one bit of *enwik8* does not.

**Wrong predictions are possible.** On 3 MB of *dickens* deflated by zlib-ng
([data](results/zlib-ng-streams.json)), the replay misses 16,899 of 583,608 tokens at level 9 (recipe 55,404 bytes
after xz, 5% of the stream) and 481,546 of 865,060 at level 1 (1,004,308 bytes, 57% of the stream: nearly useless).
`reflate` predicts encoders that work like classic zlib; others need their own predictor.

**What this does not show.** Dropping deflate for a stronger compressor gains what compressing the content directly
would have gained. The recipe adds only that the *original compressed file* comes back too. The technique is known
(precomp, preflate). `reflate` is an independent, smaller implementation of it.

### PDF and PNG

`zipexpand.py --zlib --png` expands every zlib stream (PDF pages and images; PNG pixel rows) and joins PNG chunks first.
All inputs are documents and icons installed with Linux packages. Every file was rebuilt from the expanded file and the
recipes and compared byte for byte ([data](results/)).

| File as found | Streams rebuilt | Wrong predictions | Recipes (xz) | Size: found → expanded | xz -9e: found → expanded + recipes | PPMd order 8: found → expanded + recipes |
|---|---:|---:|---:|---:|---:|---:|
| Ghostscript.pdf | 593 of 593 | 0 | 3,652 | 4,717,677 → 42,352,289 (**+797.7%**) | 4,648,060 → 3,227,048 (**−30.6%**) | 4,694,266 → 3,288,922 (**−29.9%**) |
| valgrind_manual.pdf | 365 of 365 | 0 | 2,520 | 1,362,346 → 4,287,569 (**+214.7%**) | 882,584 → 556,124 (**−37.0%**) | 900,509 → 547,252 (**−39.2%**) |
| nasmdoc.pdf | 371 of 371 | 0 | 2,024 | 1,386,723 → 2,963,341 (**+113.7%**) | 722,364 → 386,356 (**−46.5%**) | 751,034 → 381,395 (**−49.2%**) |
| speex manual.pdf | 72 of 72 | 0 | 676 | 439,545 → 1,874,326 (**+326.4%**) | 411,376 → 258,872 (**−37.1%**) | 420,806 → 275,196 (**−34.6%**) |
| libguide.pdf | 70 of 70 | 0 | 608 | 345,600 → 727,005 (**+110.4%**) | 343,908 → 276,136 (**−19.7%**) | 350,516 → 269,063 (**−23.2%**) |
| 2,808 PNG icons (tar) | 2,239 of 2,239 | 717,605 | 703,784 | 9,912,320 → 105,912,188 (**+968.5%**) | 6,495,836 → 5,298,664 (**−18.4%**) | 6,548,695 → 6,327,199 (**−3.4%**) |

- **PDFs are a clear win:** in all five, `reflate` predicts every stream exactly (0 corrections, every Huffman header), so
  the recipes are a few kilobytes and the page content is exposed to the stronger compressor.
- **The icons show the limit.** Every stream is still rebuilt, but with 717,605 corrections and only 616 of 2,375 Huffman
  headers predicted: their encoder is not the one `reflate` replays (we did not identify it). The recipes cost 704 kB, so
  xz keeps 18% and PPMd 3%.
- A file is scanned once for zlib headers; a header counts only if its stream decodes to the end with a correct checksum.
- `enwik9.zip` was not run: the splitter needs about 4 GB of memory for it (411 MB measured on enwik8), above the limit
  set for this machine.

### A correction: the library was the limit

The first version of this page reported −2.9% (xz) on *mozilla*, rebuilding streams by calling Python's `zlib` at
each level. It said the other streams came from "a deflate implementation zlib cannot reproduce". That explanation
was wrong. On the test machine Python's `zlib` is **zlib-ng**, which writes different streams from the classic zlib:

| Method on *mozilla* | Streams rebuilt | xz -9e | PPMd order 8 |
|---|---:|---:|---:|
| [`embedded.py`](embedded.py), system zlib-ng ([data](results/embedded-mozilla.json)) | 1,384 of 2,310 | −2.9% | −2.6% |
| `embedded.py --zlib`, classic zlib 1.3.2 ([data](results/embedded-mozilla-classic.json)) | 2,289 of 2,310 | −10.3% | −9.7% |
| `zipexpand.py` with `reflate`, no zlib needed to rebuild | **2,310 of 2,310** | **−11.1%** | **−10.5%** |

The last 21 streams match none of the 72 zlib settings tried, yet all 21 contain exactly the tokens zlib level 6
chooses. Only the block ends differ: 20 of them end their first block at exactly 4,096 tokens and one holds 18,275
tokens in a single block, more than zlib's default 16,383. Both point to an encoder with zlib's matcher and different
block-ending rules.

### With our own compressor

[`zip_cm3.py`](zip_cm3.py) stores `enwik8.zip` as our CM3 archive of the text plus 288 bytes (ZIP headers and recipe): **36,445,475 → 17,753,097 bytes
(−51.3%)** ([data](results/zip-cm3-enwik8.json)). The ZIP was rebuilt byte for byte from the recipe and the text; the CM3 archive inside is the one
decoded in full in [context mixing](../context-mixer/README.md#columns-in-the-model-instead-of-a-table-transform).

## The record archive

The same route applied to the Hutter Prize archive: $A$ is the record holder's model (a cmix-class context mixer)
and $x$ is enwik9. Expanding is possible in principle (run the record decompressor), but no $B$ we have models
Wikipedia better than $A$: on enwik8 our best compressor, CM3, is 21% larger than cmix
([chapter 6](../../report/6-text.md)). Recompressing the expanded archive with CM3 would make it about that
much **larger**. For this route to shrink the archive, $B$ has to beat the record, which is the prize itself.

## Why (theory)

Compressed data is random only *relative to the model that made it*. Its Kolmogorov complexity is still at most
that of the original text plus the recipe, $K(y) \le K(x) + K(r) + O(1)$, and $K(x)$ can be far below $|A(x)|$ when
$A$ is a weak model. Expansion is how a stronger model gets to see $x$ again.

## Run it

```sh
python3 research/recompression/recompress.py runs/recompression.json ../corpus/silesia/dickens FIRST_10MB_OF_ENWIK8
make -C research build/reflate && python3 research/recompression/test_reflate.py
python3 research/recompression/zipexpand.py ../corpus/silesia/mozilla runs/zipexpand-mozilla.json
python3 research/recompression/zipexpand.py ENWIK8_ZIP runs/zipexpand-enwik8zip.json
python3 research/recompression/embedded.py ../corpus/silesia/mozilla runs/embedded-mozilla.json [--zlib CLASSIC_LIBZ.so]
```

Needs gzip, bzip2, xz, zstd and 7z on the path (the recipe must be made by the same tool version that made the
found file).
