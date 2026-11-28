# Data portraits: what high entropy looks like

> **Verdict: a Hutter Prize archive looks like random bytes at every position.** Drawn as a picture, 64 KiB of
> the Neif archive (89 MB, an entry for the Hutter Prize) looks like 64 KiB of random bytes and like the output of
> xz; text, tables, a program archive and a photo all show visible texture. Scanned in 1 MiB windows, its byte
> statistics sit at the level pure chance gives (86 windows, mean 1.005× the chance level). A variance test finds
> the windows a little more uneven than random (p = 0.007), worth at most 89 bytes in total, less than the cost of
> describing it. xz makes every window larger.
>
> Part of [chapter 0](../../report/0-mission-and-theory.md) and [chapter 1](../../report/1-record-archive.md) of the [report](../../report/README.md).

## Question

Before trying to re-encode a file, look at it. Where in the file is there structure, and how much?

## Method

**Byte map.** 65,536 bytes from the middle of each file are laid along a Hilbert curve on a 256 × 256 grid. A
Hilbert curve keeps neighbouring bytes as neighbouring pixels, and every 256 consecutive bytes fill one 16 × 16
square. Colour = byte value.

**Entropy map.** Same layout; each 16 × 16 square (256 consecutive bytes) is coloured by its order-0 entropy

$$
H_0 = -\sum_{b=0}^{255} p_b \log_2 p_b \qquad (p_b = \text{share of byte value } b \text{ in the window}).
$$

At most 8 bits per byte; 256 random bytes give about 7.2 because a short window cannot contain every value.

**Archive profile.** The whole Neif archive in 1 MiB windows. For $N$ uniform random bytes the plug-in entropy
falls short of 8 by chance alone:

$$
\mathbb{E}[\,8 - H_0\,] \approx \frac{255}{2N\ln 2}\quad(=1.75\times10^{-4}\ \text{bits/byte for } N=2^{20}),
\qquad 2N\ln 2\,(8 - H_0) \sim \chi^2_{255}.
$$

Each window's deficit is divided by this chance level: random bytes give $1 \pm 0.089$. A window holding
structure (a header, a table, text) would stand far above 1.

## Example with real data

The first 12 bytes of each 64 KiB sample (hex), and the same bytes as characters (`·` = not printable):

```text
Wikipedia text (enwik8)      3a 41 73 74 72 6f 6e 6f 6d 65 72 20  |:Astronomer Royal]]·[[it|
Weather table (NOAA)         30 0a 55 53 57 30 30 30 31 33 37 34  |0·USW00013743,20200104,P|
Forest table (Covertype)     30 2c 30 2c 30 2c 30 2c 30 2c 30 2c  |0,0,0,0,0,0,0,0,0,0,0,1,|
Program archive (Samba)      78 37 35 30 35 09 23 43 4a 4b 20 55  |x7505·#CJK UNIFIED IDEOG|
Photo, grey levels           2c 2c 2c 2c 2b 2b 2c 2c 2c 2c 2c 2c  |,,,,++,,,,,,,,,,,,,-----|
xz output of text            4d cf 4f 97 0b 75 44 5f b6 13 2a ec  |M·O··uD_··*··(·*··_/···=|
Hutter entry archive (Neif)  7b 0e 23 2e 02 82 86 fa e7 54 b1 ef  |{·#.·····T··~···}···F(··|
Random bytes                 e4 b0 03 07 98 95 47 e8 62 d9 ca b5  |······G·b·······y·······|
```

One 256-byte window of the weather table uses 23 distinct byte values and has $H_0 = 3.54$ bits per byte;
256 random bytes give $H_0 = 7.28$.

## Results

### Byte maps

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/portrait-bytes-dark.svg"><img alt="Eight 256 by 256 pixel maps of 64 KiB each. Text, tables, a program archive and a photo show texture; xz output, the Neif Hutter-entry archive and random bytes look identical, like static." src="../../report/figures/portrait-bytes-light.svg"></picture>

### Entropy maps

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/portrait-entropy-dark.svg"><img alt="The same eight samples coloured by the entropy of each 256-byte square. Structured files are dark to mid-grey; xz output, the Neif Hutter-entry archive and random bytes are uniformly bright." src="../../report/figures/portrait-entropy-light.svg"></picture>

| 64 KiB sample | $H_0$ (bits/byte) | xz -9e (bits/byte) |
|---|---:|---:|
| Wikipedia text (enwik8) | 4.83 | 2.82 |
| Weather table (NOAA) | 3.78 | 0.75 |
| Forest table (Covertype) | 2.29 | 0.81 |
| Program archive (Samba) | 4.79 | 0.51 |
| Photo, grey levels | 3.94 | 1.09 |
| xz output of text | 8.00 | 8.01 |
| **Hutter entry archive (Neif)** | **8.00** | **8.01** |
| Random bytes | 8.00 | 8.01 |

$H_0$ alone misleads: the program archive has $H_0 = 4.79$, close to text, yet xz needs only 0.51 bits per byte
because the structure is in long repeats, not in byte frequencies.

### The whole Neif archive, 1 MiB at a time

<picture><source media="(prefers-color-scheme: dark)" srcset="../../report/figures/archive-profile-dark.svg"><img alt="Line chart over 86 one-MiB windows of the Neif archive. The entropy deficit divided by its chance level wanders between 0.72 and 1.28, inside or just at the edge of the grey band where random files fall." src="../../report/figures/archive-profile-light.svg"></picture>

| | Neif archive (86 windows) | Random bytes (400 windows of 1 MiB, measured) |
|---|---:|---:|
| Mean of deficit ÷ chance | 1.005 | 1.002 |
| Standard deviation | 0.107 | 0.090 (theory: 0.089) |
| Windows outside the grey band | 8 of 86 (9.3%) | 4.5% |
| Smallest xz size ÷ window size | 1.0001 | > 1 |

**The archive is slightly more uneven than random bytes, and it does not matter.** The spread of the windows is
larger than chance (variance test: $\chi^2 = 120.8$ with 85 degrees of freedom, p = 0.007; 8 windows outside the
band, binomial p = 0.04; both tests were chosen after looking at the chart, so read them as indicative). The
cause is not tested; one guess is that stretches of Wikipedia the model predicts well and badly leave slightly
different byte counts. How much could it be worth? Adding up every window's deficit above its
chance level gives **89 bytes for the whole 89 MB archive**, while telling a decoder one byte-frequency table
costs about $\tfrac{255}{2}\log_2 N \approx 320$ bytes **per window**. The trace is measurable and worth less
than nothing.

## Why

The archive is the output of a strong compressor. If any position held a visible bias, that compressor's own model
could have used it, and the archive would be smaller. The picture is the counting argument of
[chapter 0](../../report/0-mission-and-theory.md) made visible: what is left after a good model looks like noise,
because if it did not, the model was not good.

## Run it

```bash
python3 research/data-portraits/portrait.py report/data/portraits.json
```

Reads 64 KiB from inputs under `runs/` (see [`fixtures/README.md`](../../fixtures/README.md) for how to fetch
them) and writes the three figures to `report/figures/`.
