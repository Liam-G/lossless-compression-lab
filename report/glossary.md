# Glossary

Words and abbreviations used in this repository, in alphabetical order.

| Term | Meaning |
|---|---|
| **Archive** | The complete compressed file. Every size in this repository counts the whole archive, including headers, parameters, tables, corrections and padding. |
| **Arithmetic coding** | A way to turn a sequence of probabilities into bits. A symbol predicted with probability *p* costs about −log₂ *p* bits. Every strong compressor here ends with one. |
| **Automaton (cellular)** | A grid of cells updated in steps by a fixed local rule (for example "new cell = left XOR right"). *Reversible* automata can be run backwards exactly. |
| **Baseline panel** | The standard tools measured on every input: gzip -9, bzip2 -9, xz -9e, zstd -19 --long, brotli -11 and PPMd order 10. See [methods](methods.md#the-baseline-panel). |
| **bpc / bits per byte** | Compressed bits divided by original bytes. 8.0 means no compression; enwik8 at 1.43 bpc is 17.8 MB. |
| **Bucket** | One slot of a context model's table; "2²⁰ buckets" means about a million per context. |
| **BWT** | Burrows–Wheeler transform. A reversible reordering of the bytes that groups similar contexts together (used by bzip2). |
| **Carried over** | A number measured earlier in this project with a verified round trip, kept with its original log, not rerun for this report. |
| **CM, CM2, CM3** | Our three generations of context-mixing compressor ([chapter 6](6-text.md)). CM3 is the strongest thing in this repository. |
| **cmix, paq8px, nncp** | The strongest published general compressors on text. They are context mixers or neural networks. Their numbers here are *published*, not measured. |
| **Column contexts** | Telling the context mixer which field of a table the next byte is in and what the row above had there. [Details](../research/context-mixer/README.md#columns-in-the-model-instead-of-a-table-transform). |
| **Context mixing** | Many small models each predict the next bit; a learned mixer combines their predictions; an arithmetic coder writes the result. |
| **Control** | An input built to test a claim. *Planted*: data deliberately generated with the structure a method looks for (the method should win). *Shuffled* or *uniform*: the same bytes with the structure destroyed (the method should not win). In the model experiments a *control* arm adds ordinary contexts instead of the new ones. |
| **Corpus** | A standard set of test files: **enwik8** (first 100 MB of an English Wikipedia dump), **enwik9** (first 1 GB), **Silesia** (12 mixed files, 212 MB), **Canterbury** (11 small files). |
| **Counting argument** | There are 2ⁿ files of *n* bits but fewer than 2ⁿ shorter descriptions, so no method shrinks most files. A search over *G* candidate rules can "find" about log₂ *G* bits by luck, and naming the winning rule costs those same log₂ *G* bits. [Chapter 0](0-mission-and-theory.md#2-kolmogorov-complexity-the-shortest-program). |
| **Cross-entropy** | The number of bits a model *q* pays on data: −Σ log₂ *q*(xᵢ \| past). What a compressor's output size measures. [Chapter 0](0-mission-and-theory.md#1-shannon-entropy-the-average-cost-under-a-model). |
| **Delivered size** | Archive plus anything else the receiver must be sent to decode it (a reference file, a dictionary, sometimes the decoder program). |
| **Detector test** | A run on planted data. A success shows that the method *can find* the structure it was built for. It says nothing about how often real files have that structure. |
| **DjVu, JBIG, JPEG XL, H.264** | Formats made for pages (the first two), photos and video; used here as the domain baselines. |
| **Empirical entropy Hₖ** | Entropy of the next byte given the previous *k* bytes, computed from the counts in one file. The *plug-in* version ignores the cost of learning the counts and is optimistic for large *k*. |
| **Entropy (H0, H1)** | H0: the bits per byte a coder would need using only byte frequencies. H1: the same, given the previous byte. Rough guides only; the real test is the archive size. |
| **enwik8 / enwik9** | See *corpus*. The Hutter Prize is judged on enwik9; this report tests on enwik8 (10× smaller, same kind of text). |
| **Factor tree** | Writing a big integer as a product of factors and recursing into them, keeping the widths needed to rebuild the bytes. |
| **GF(2)** | Arithmetic on bits where 1 + 1 = 0 (addition is XOR). *GF(2) factorization* writes a bit matrix as a product of two smaller bit matrices plus an error matrix. |
| **Grammar compression** | Replace repeated strings with rule numbers, recursively (Statico, GLZA). |
| **Hutter Prize** | A prize for compressing enwik9; the score counts the archive plus the decompressor. The record when this work started was 100,424,672 bytes (fx2-cmix-transformer). |
| **Kolmogorov complexity K(x)** | Length of the shortest program that prints *x*. Uncomputable; every compressor gives an upper bound. A reversible transform changes it by at most its own size. [Chapter 0](0-mission-and-theory.md#2-kolmogorov-complexity-the-shortest-program). |
| **Kronecker product** | A way to build a big matrix from two small ones; a reversible orbit can hide one. |
| **KT estimator** | Krichevsky–Trofimov: an adaptive probability estimate (counts + ½) used to compute a code length a real decoder can achieve. |
| **Lane** | One stream of a re-laid file, for example all the values of one column. |
| **LSTM** | A small recurrent neural network; CM3 uses one as an extra predictor. |
| **LTCB** | The Large Text Compression Benchmark, the public table of enwik8/enwik9 results. Source of all *published* numbers. |
| **MDL (minimum description length)** | Price a model together with the data given the model: L(M) + L(x \| M). The project's form: L(T) + L(G) + L(θ) + L(R). |
| **MTF** | Move-to-front: replace each symbol by how recently it was used. |
| **Neif** | `cmix-neif 2.0`, a 2026 enwik9 entry whose 89,346,392-byte self-extracting archive is studied in [chapter 1](1-record-archive.md). |
| **Orbit** | The sequence of states an automaton passes through. "Reversing the orbit" means running it backwards to an earlier, simpler state. |
| **Pipeline A, pipeline B** | The two attempts on the record archive: a chain of divisions (A), bit matrices and an automaton (B). [Chapter 1](1-record-archive.md). |
| **Pixel contexts** | Telling the context mixer the pixels around the one to predict ([evaluation running](../research/context-mixer/README.md#pixel-contexts-evaluation-running)). |
| **PPMd** | Prediction by partial matching, a strong classic text compressor (in 7-Zip). |
| **Preprocessing** | A reversible transform *T* applied before an ordinary compressor, to make data more compressible for it. Wins when L(T) + \|C(T(x))\| < \|C(x)\|. |
| **Published** | A third-party number copied from a public table with its link, not measured here. |
| **Q** | The Hutter-record archive file (`fx2-cmix-transformer` archive9; the release studied here is 96,994,188 bytes, the awarded one 96,996,198) read as one big integer and divided by 3,072. Canonical Q is 96,994,187 bytes. [Chapter 1](1-record-archive.md). |
| **Recipe** | The few bytes that let a decoder rebuild a compressed file exactly from its content. [Recompression](../research/recompression/README.md). |
| **Repdigit** | A number made of one repeated digit in some base, like 7777 in base 10 or 1111 in base 2. The project's first formula divides one repdigit by another. |
| **Residual / correction** | What a model gets wrong, stored exactly so decoding is lossless (for example the positions of wrong bits). |
| **Re-verified** | Measured again for this report (November 28–29, 2026), with a byte-for-byte round trip. |
| **Round trip** | Encode, decode, compare every byte with the original. Every archive size in this report passed one. |
| **Shannon entropy** | H = −Σ p log₂ p: the minimum average bits per symbol for a source with probabilities p. [Chapter 0](0-mission-and-theory.md). |
| **SSE / APM** | A last correction step of a context mixer: it looks up how often a predicted probability really came true. |
| **Statico** | Our grammar compressor (`research/statico`), the project's first product. |
| **Stride** | The length of one row in a file that is really a grid. |
| **Tile** | A square of 8×8 pixels of a page, written as 8 consecutive bytes. [Chapter 4](4-preprocessing.md). |
| **Wire formats** | Short tags for our archive layouts: LCX1 (common container of experiments 02–16), RPS1 (experiment 01), GFH1 (hierarchical GF(2)), QRT (factor trees), QPI1 (prime-index trees), SFF1 (shared factor forest), WCT1/WFW1 (repdigit census and witnesses), QFT1 (repdigit quotient trees), QHY (hybrid Q packages). |
