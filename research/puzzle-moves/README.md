# Puzzle moves: a file as the state of a generalised Rubik's cube

> **Verdict: loses, except where it finds layout transforms that are already known.** A file described as a simple puzzle state plus a list of single-layer moves does not get shorter: an exact count over all 16,777,216 states of a 24-bit puzzle finds at most 4,154 that do. Moves applied to every layer at once help files with records or pixels (xz -8% to -53% on kennedy, mr-4m, mr, ptt5, x-ray), and those are the known transforms. A whole file written as a compressed move list is larger than the compressed file; the most regular list is the file under other names.
>
> Part of [chapter 4](../../report/4-preprocessing.md) of the [report](../../report/README.md). Lab notes, 25 December 2026.

## Question

Fold a file into a torus of 1 to 4 axes, allow reversible moves (rotate a layer, swap axes, XOR one layer into another), and look for a short list of moves that links the file to a simple state. The archive is geometry + start state + moves + corrections. Does a search over geometries and moves find lists that are worth their own cost, in particular one move that pays off on many regions at once, or move lists that are themselves compressible?

## Verdict

- **The literal form (simple state + list of single-layer moves) does not compress.** An exact count over all 16,777,216 states of a 24-bit puzzle finds at most 4,154 states with a description shorter than the state. Adding geometries adds cheap one-move descriptions but makes every move dearer, so longer lists stop paying: the count goes 1,856, 455, 705 for one, six and twenty foldings. Of 1,048,576 blocks of Wikipedia text, 1, 550 and 700 get shorter.
- **Broadcast moves do pay, and the search finds them without being told the format.** One move applied to every layer at once costs a few bytes for the whole file. On the real files with a record or pixel structure this gives xz -53.3% on kennedy, -16.6% on mr-4m, -15.2% on mr, -7.8% on ptt5, -12.3% on x-ray. These are the known layout transforms (differences between records, byte planes, columns) rediscovered as puzzle moves; text, the database and the executable change by 0.4% at most.
- **A stronger model needs them less, and the moves chosen for xz can hurt it.** In front of CM3 the same moves give +97.4% on kennedy, -4.2% on mr, -1.0% on osdb, -32.1% on ptt5, -3.7% on sao, +2.8% on x-ray. When CM3 picks its own single move the changes are none on kennedy (no move kept), -4.4% on mr, -1.0% on osdb, -32.1% on ptt5, -3.7% on sao, -1.0% on x-ray. CM3 here is the frozen binary of the number study with default settings; it has no model of the pixel above, which is what the column order supplies on the fax page. None of these is a record: see the known numbers under the table.
- **A planted scramble is undone when partial progress is visible, and not otherwise.** For a picture scrambled by three rounds of row and column rotations the search, given only the scrambled file, reaches the archive size that the true key gives and lines up over 93% of the rows and columns of every round (the picture is not restored pixel for pixel). After four rounds the scrambled picture shows no trace of the last round and the search finds nothing, although the true key would halve the archive. Searching from both ends cuts the work from M^k to about M^(k/2) states but leaves the price of k moves unchanged.
- **Compressing the move list helps the list, not the idea of putting the whole file into it.** A standard compressor takes a rotation list with a rule down to a few bytes and a random one to its floor. When the whole file is turned into moves and only the moves are compressed, the result is larger than the same compressor on the file for every file tried. Exact shortest lists could be had only for 3-byte blocks, and they compress about as well as the same blocks renamed at random; for whole files the lists come from a solver and are not the shortest (section 5).
- **A solver built to keep its list regular reaches the size of the compressed file and stops there.** The most regular list has one entry per byte that depends on the byte alone, so it is the file under other names: on 64 KiB slices its archive is 525 to 2,193 bytes larger than xz on the file (the header and the parts of the list that repeat, which grow with the slice). That needs a puzzle with free cells and a column of its own for every byte value. On the plain torus, where every fetch displaces another byte, the solvers built for regularity gave xz a larger list than the solvers of 5.2 on every file except the spreadsheet at 64 KiB, and on every file with CM3 and at 256 KiB (section 5.4).

## 1. Exact count on a 24-bit puzzle

`census.cpp`. Every state of 24 bits is priced as flag + start state + number of moves + moves, against flag + 24 raw bits. Moves: rotate one layer along another axis, or XOR one layer into a parallel one. The least number of moves is exact (search over all states).

<img src="results/census.svg" alt="Bar chart: number of 24-bit states that get shorter, per set of moves" width="760">

| Moves allowed | Moves | Bits per move | States reached | Most common distance | Shorter than raw | Shorter, all lists counted | Share of code space on shortest lists |
|---|---:|---:|---:|---:|---:|---:|---:|
| ring 24, rotations | 23 | 4.52 | 52 | 1 move | 52 | 52 | 54% |
| 4x6, layer rotations | 38 | 5.25 | 2,704,182 | 6 moves | 520 | 30,869 | 53% |
| 4x6, rotations + XOR | 80 | 6.32 | 16,777,216 | 6 moves | 1,856 | 34,564 | 53% |
| six 2-D foldings | 694 | 9.44 | 16,777,216 | 4 moves | 455 | 48,070 | 52% |
| all 20 foldings, 1-D to 4-D | 1,573 | 10.62 | 16,777,216 | 4 moves | 705 | 37,103 | 51% |
| all foldings, 24 start states | 1,573 | 10.62 | 16,777,216 | 3 moves | 4,154 | 85,975 | 51% |

- With rotations and XOR on a 4x6 torus every state can be reached, but the typical state is 6 moves away, about 38 bits of moves for 24 bits of data.
- From one folding to six, the number of moves goes from 80 to 694. At 6.3 bits a move, lists of two moves still gain; at 9.4 bits only single moves do. The states that gain go from 1,856 to 455, then up to 705 with twenty foldings, which add single moves without crossing another threshold. More start states help most (4,154 with 24): a start state is a description with no moves to pay for.
- Rotations alone never leave the set of states with the same number of ones (2,704,182 states reached from six start states), so a permutation puzzle cannot do better than a code for which cells hold which symbol.
- "All lists counted" gives each state the total probability of every list that ends in it (lists of up to 3 to 7 moves, so a lower bound). About half of the code space sits on lists that are not the shortest one for their state; a coder that could get those bits back (bits-back coding) would save 1.5 to 2.7 bits on the states that already gain. The mean over all states stays above 24 bits in every row, as it must.

The same prices applied to real files cut into 24-bit blocks (mean bits per block; raw is 24, plus the flag 25):

| Moves allowed | random.bin | enwik8.3m | ptt5 | kennedy.xls |
|---|---:|---:|---:|---:|
| ring 24, rotations | 25.00 | 25.00 | 8.13 | 24.61 |
| 4x6, layer rotations | 25.00 | 25.00 | 8.15 | 24.75 |
| 4x6, rotations + XOR | 25.00 | 25.00 | 8.13 | 24.60 |
| six 2-D foldings | 25.00 | 25.00 | 8.12 | 24.66 |
| all 20 foldings, 1-D to 4-D | 25.00 | 24.99 | 8.12 | 24.65 |
| all foldings, 24 start states | 25.00 | 24.95 | 9.78 | 24.72 |
| *a fixed code for the file's own 3-byte blocks* | n/a | 11.91 | 2.64 | 7.94 |

The fax page gains because most of its blocks are empty, which is a start state at zero moves; an ordinary code for the same blocks is three times smaller again.

## 2. Search from both ends, 8x8 board

`mitm.py`. 64-bit states, 224 moves (7.81 bits each), 9 start states. A ball of radius 3 is grown around the start states and one around the target; a common state gives a list of up to 6 moves.

| Start state | Moves planted | Recovered | Mean length found | Price of that many moves | States generated | One-sided search |
|---|---:|---:|---:|---:|---:|---:|
| symmetric | 2 | 10/10 | 1.1 | 22.8 bits | 1.6e+07 | 5e+04 |
| symmetric | 4 | 10/10 | 3.1 | 40.4 bits | 1.6e+07 | 2.5e+09 |
| symmetric | 6 | 10/10 | 3.1 | 56.0 bits | 1.6e+07 | 1.3e+14 |
| irregular | 2 | 10/10 | 2.0 | 22.8 bits | 2.1e+07 | 5e+04 |
| irregular | 4 | 10/10 | 3.8 | 40.4 bits | 2.1e+07 | 2.5e+09 |
| irregular | 6 | 10/10 | 5.6 | 56.0 bits | 2.1e+07 | 1.3e+14 |

- Six moves cost 56.0 bits and seven cost 65.8, more than the 65 bits of flag + raw state. So radius 3 + 3 covers every description that could pay; nothing deeper is worth finding.
- Symmetric start states swallow moves (rotating a full row changes nothing), which is why six planted moves come back as about three.
- 8-byte blocks of real files, exact distance up to 5 moves, 2,000 blocks per file:

| File | Blocks within 5 moves | Mean bits per 64-bit block |
|---|---:|---:|
| random.bin | 0 of 2000 | 65.00 |
| enwik8 | 1 of 2000 | 64.99 |
| ptt5 | 1693 of 2000 | 18.85 |
| kennedy.xls | 338 of 2000 | 62.15 |

## 3. A picture scrambled like a cube, put back from the scrambled file alone

`scramble.py`, `signal.py`. Two 512x512 pictures (one slice of the Silesia MR scan, a crop of the Silesia X-ray, both scaled to 8 bits). Each round rotates every row, or every column, by its own random amount; this is modelled on the scrambling step of the image ciphers "based on the Rubik's cube principle". The solver sees only the scrambled picture and keeps a move when moves + xz of the state gets smaller.

<img src="results/scramble.svg" alt="Bar chart: archive size by number of scrambling rounds" width="860">

| Picture | Rounds | Scrambled, best plain xz | Greedy, one move ahead | Two moves ahead | With the true key | Rounds undone | Slabs in line, per round | True rotation ranked first (last round) |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| mr slice | 1 | 90,377 | 90,377 | 81,199 | 82,507 | 1 of 1 | 93.9% | 93.7% |
| mr slice | 2 | 166,959 | 91,275 | 82,543 | 83,233 | 2 of 2 | 100.0%, 96.1% | 100.0% |
| mr slice | 3 | 166,959 | 166,959 | 82,369 | 84,006 | 3 of 3 | 100.0%, 100.0%, 93.5% | 100.0% |
| mr slice | 4 | 167,015 | 167,015 | 167,015 | 84,740 | 0 of 4 | - | 0.2% |
| x-ray crop | 1 | 145,505 | 145,505 | 144,488 | 144,495 | 1 of 1 | 99.6% | 99.6% |
| x-ray crop | 2 | 248,051 | 146,303 | 146,303 | 145,221 | 1 of 2 | 100.0% | 100.0% |
| x-ray crop | 3 | 248,035 | 248,035 | 146,090 | 145,994 | 3 of 3 | 100.0%, 100.0%, 99.4% | 100.0% |
| x-ray crop | 4 | 248,091 | 248,091 | 248,091 | 146,728 | 0 of 4 | - | 0.2% |

"Best plain xz" is xz of the picture as it is or after one difference move. A round counts as undone when more than 90% of its rows (or columns) end up in line with their neighbour, measured against the key; "slabs in line" gives that share for each round the search undid, last round first. No run restores the picture exactly: a few rows, mostly dark ones, stay turned.

- One round barely hurts xz (97,383 against 96,587 bytes for the MR slice): a one-dimensional compressor does not see rows that were rotated. Undoing the round pays only together with a second move (each row minus the row above), so a search that looks one move ahead never takes it.
- With two rounds on the X-ray crop the search stops after one: the remaining round costs xz less than the moves to undo it.
- With three rounds, undoing the last round alone changes nothing in the archive size; the gain appears only when two rounds are undone. Two moves ahead is enough, because the scrambled picture still shows the last round: the true rotation of a row is the best match for most rows.
- With four rounds the true rotation ranks no better than chance (1 in 512). The description that would halve the archive exists (84,740 against 167,015 bytes) and costs about 3 kB of moves, but nothing in the file points to it. This is the cube itself: no measure of "almost solved" guides the last moves.

## 4. Real files

`puzzle.py`, `run_real.py`. First MiB of each file. The search proposes foldings from the file's own repeats (cell size, row width, rows per plane), then adds moves greedily, one or two at a time, judged by the real archive: header + moves + `xz -9e` of the state. Every archive was decoded and compared with the input. The same moves were then put in front of zstd -19 and CM3; for CM3 a second, small search asks CM3 itself which single move or prefix of the list it prefers.

| File | Folding | Moves | Header | xz | with moves | zstd | with moves | CM3 | xz's moves | CM3's own choice |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| kennedy | bytes 79211x13 | xdelta 0 | 17 B | 51,868 | 24,241 (-53.3%) | 64,825 | 27,518 (-57.6%) | 14,296 | 28,227 (+97.4%) | 14,296 (+0.0%) |
| ptt5 | bytes 2376x216 | swap 0 1; rev 0 | 20 B | 39,860 | 36,736 (-7.8%) | 43,640 | 38,711 (-11.3%) | 43,634 | 29,618 (-32.1%) | 29,618 (-32.1%) |
| mr | bytes 1024x512x2 | swap 0 2; delta 1; delta 2; rev 1; swap 1 2; rev 1; rev 2; rev 0 | 34 B | 264,592 | 224,374 (-15.2%) | 302,146 | 228,439 (-24.4%) | 211,181 | 202,249 (-4.2%) | 201,848 (-4.4%) |
| mr-4m | bytes 8x512x512x2 † | swap 1 3; delta 2; swap 0 1; delta 3; swap 1 2; rev 1; rolls 1 2 512 numbers | 67 B | 1,093,524 | 911,455 (-16.6%) | 1,242,996 | 933,094 (-24.9%) | - | - | - |
| x-ray | bytes 524288x2 | delta 0; swap 0 1 | 20 B | 536,956 | 470,832 (-12.3%) | 630,299 | 475,477 (-24.6%) | 444,706 | 457,065 (+2.8%) | 440,444 (-1.0%) |
| sao | bytes 37449x28 | rev 1 | 17 B | 650,276 | 645,229 (-0.8%) | 732,075 | 731,732 (-0.0%) | 645,302 | 621,244 (-3.7%) | 621,244 (-3.7%) |
| osdb | bytes 1048576 | rev 0 | 16 B | 314,072 | 312,892 (-0.4%) | 343,454 | 342,715 (-0.2%) | 253,649 | 251,140 (-1.0%) | 251,140 (-1.0%) |

† Folding given by hand (8 slices of 512 x 512 pixels of 2 bytes). The best folding the search proposed itself, rows of 512 pixels with no slice axis, gives 911,682 bytes: the third axis is worth 227 bytes, and neighbouring slices of this scan are no more alike than distant ones. mr-4m is the first 4 MiB.

Known numbers for comparison, from earlier notes of this lab and not measured again here: on the fax page (ptt5, the whole file as here) CM3 with pixel contexts reached 22,001 bytes, DjVu 22,490 and cmix 21,883 (published); on the spreadsheet (kennedy.xls, the whole file as here) the row difference at width 13 followed by bzip2 gave 20,307 bytes and cmix 7,955 (published). The -53% for xz on the spreadsheet is that same known transform, found here by the search.

| File | Folding | Moves | Header | xz | with moves | zstd | with moves |
|---|---|---|---:|---:|---:|---:|---:|
| nci | bytes 1048576 | none | 14 B | 64,580 | 64,594 (+0.0%) | 70,518 | 70,532 (+0.0%) |
| ooffice | bytes 1048576 | rev 0 | 16 B | 481,080 | 479,876 (-0.3%) | 508,020 | 508,553 (+0.1%) |
| enwik8 | bytes 1048576 | none | 14 B | 302,792 | 302,806 (+0.0%) | 312,661 | 312,675 (+0.0%) |
| dickens | bytes 1048576 | none | 14 B | 310,240 | 310,254 (+0.0%) | 313,515 | 313,529 (+0.0%) |

Null controls (the search should leave them alone):

| File | Folding | Moves | Header | xz | with moves | zstd | with moves |
|---|---|---|---:|---:|---:|---:|---:|
| null-random | bytes 1048576 | none | 14 B | 1,048,688 | 1,048,702 (+0.0%) | 1,048,609 | 1,048,623 (+0.0%) |
| null-xz | bytes 1048576 | none | 14 B | 1,048,688 | 1,048,702 (+0.0%) | 1,048,609 | 1,048,623 (+0.0%) |

Planted controls: a real file whose rows were each rotated by a random amount (or sheared by 5 cells per row) before the search saw it. "fold" means the true folding was given to the search.

| File | Untouched, xz | Untouched, best found | Scrambled, xz | Search alone | Search, folding given | With the true key | Rows matched to the key | Moves found (folding given) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| planted-mr-rows | 264,592 | 224,374 | 273,308 | 244,574 | 243,985 | 226,072 | 88.8% | bytes 1024x512x2: delta 1; swap 1 2 |
| planted-xray-rows | 536,956 | 470,832 | 543,900 | 473,562 | 473,562 | 471,719 | 54.0% | bytes 524288x2: delta 0; swap 0 1; rev 0 |
| planted-ptt5-rows | 39,860 | 36,736 | 56,084 | 53,452 | 43,944 | 43,930 | 68.0% | bits 2376x1728: rolls 0 1 2376 numbers; rev 1 |
| planted-kennedy-rows | 51,868 | 24,241 | 239,064 | 89,389 | 84,255 | 72,358 | 97.3% | bytes 79211x13: rolls 0 1 79211 numbers; delta 0; rev 0 |
| planted-ptt5-shear | 39,860 | 36,736 | 53,772 | 45,083 | - | - | - | (found alone) bits 2369x1733: shear 0 1 -1 |

"With the true key" (`oracle.py`) undoes the planted rotations with one move, changes to the folding that was best for the untouched file and applies that file's moves. "Rows matched to the key" is the share of rows for which matching against the row before gives the planted rotation.

- Rotating the rows removes the repeat at the row width, which is what the search uses to propose foldings. Left alone it therefore does not try the right folding (except on the spreadsheet), and falls back on moves that do not need it (byte planes and differences).
- The folding can still be found by trying every width and matching each row against the one before under all rotations (`foldscan.py`): the true width ranks 1 of 4033 on planted-mr-rows, 31 of 4033 on planted-xray-rows, 1 of 4033 on planted-ptt5-rows. Where it fails (the X-ray) the alternation of high and low bytes matches equally well at every width.
- With the folding given, the search finds and keeps the rotations of the fax page (2,376 numbers, about 3.4 kB of moves) and of the spreadsheet (79,211 numbers, 48 kB of moves, which is why it stays well above the untouched file). For the spreadsheet the usual limit of 65,536 slabs for per-slab rotations had to be lifted; with the limit the move was never proposed.
- On the MR scan the search ends 8% above the true-key archive. The rotations are found in the byte folding, but the best moves need a pixel axis, where a rotation by an odd number of bytes cannot be written; joining the two needs a change of folding in mid-list, which the format has and the search does not try. On the X-ray the rotations are worth almost nothing to xz, with or without the key.
- The sheared fax page: the search only tries shears of one cell per slab, so the planted shear of 5 could not be found as planted. It was found as a different folding (1,733 bits per row, the true 1,728 plus the 5 of the shear) and one shear move: 19 bytes of header, where a list of one rotation per row would cost kilobytes. It wins back about half of what the shear cost xz.

### The literal reading: simple state plus corrections

If the state after the moves is described as an all-zero start state plus a list of corrections, the corrections cost about what it takes to code every byte on its own, by how often its value occurs. Bytes, before and after the moves:

| File | Raw file as corrections | State after the moves as corrections | xz of the state |
|---|---:|---:|---:|
| kennedy | 459,970 | 128,012 | 24,241 |
| ptt5 | 77,635 | 77,635 | 36,736 |
| mr | 439,761 | 318,687 | 224,374 |
| x-ray | 818,177 | 589,363 | 470,832 |
| sao | 979,832 | 979,827 | 645,229 |
| osdb | 863,994 | 863,994 | 312,892 |

Differences between layers do make the state sparser, so the literal form improves; an ordinary compressor on the same state is still far smaller, because what is left is not noise.

## 5. The move list as the thing to compress

A different pipeline: file -> solver -> move list, written out uncompressed -> a standard compressor. Here the compressor sees only the moves. Three measurements, each against the same compressor on the file itself.

### 5.1 The lists the codec already writes

`keylists.py`. The only long lists in sections 3 and 4 are the rotations per row. The codec wrote them as steps from one row to the next and passed them through zlib. Below, the same lists as plain numbers, as steps, and as byte planes, given to zlib, xz and CM3 (smallest form per tool). The floor is what a list of independent, uniformly random rotations must cost: numbers x log2(values) / 8 bytes.

| Key of 1,024 rotations, each below 1,024 | Uncompressed | Floor for a random key | Codec | zlib | xz | CM3 |
|---|---:|---:|---:|---:|---:|---:|
| all rows the same rotation | 2,048 | 1,280 | 23 | 23 | 84 | 13 |
| linear (a shear of 5 per row) | 2,048 | 1,280 | 29 | 24 | 84 | 14 |
| period 7 | 2,048 | 1,280 | 42 | 38 | 100 | 29 |
| slow drift (step -1, 0 or +1) | 2,048 | 1,280 | 335 | 370 | 412 | 248 |
| smooth wave | 2,048 | 1,280 | 246 | 273 | 304 | 186 |
| random | 2,048 | 1,280 | 1,699 | 1,548 | 1,512 | 1,320 |

| Planted file, true key | Rotations | Values | Floor | Codec | xz | CM3 | List found by matching: codec | xz | CM3 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| planted-mr-rows | 1,024 | 1,024 | 1,280 | 1,697 | 1,512 | 1,315 | 1,690 | 1,512 | 1,320 |
| planted-xray-rows | 275 | 3,800 | 409 | 546 | 516 | 439 | 545 | 512 | 441 |
| planted-ptt5-rows | 2,376 | 1,728 | 3,194 | 4,054 | 3,400 | 3,263 | 3,382 | 2,828 | 2,726 |
| planted-kennedy-rows | 79,211 | 13 | 36,639 | 48,117 | 38,344 | 36,842 | 48,160 | 38,344 | 36,837 |

A list with a rule collapses (a shear: 14 bytes from 2,048). A random list stops at its floor: CM3 ends 3.1% above it, xz 18.1%. The codec's own coding was worse than either on random keys (32.7% above the floor), because steps between random numbers are more spread than the numbers. On the spreadsheet control that is 48,117 bytes of list where CM3 needs 36,842: the archives of that row in section 4 carry about 11 kB that a better list coder would remove (measured on the byte folding; the search and the true key lose the same list cost, so their order stays). On the fax page the list found by matching is smaller than the true key because the page has 407 blank rows, and a blank row gets the rotation of the row before it (410 of the 412 steps of zero are beside a blank row).

### 5.2 A whole file solved into moves

`movelist.py`. The file is the state of a torus puzzle of bytes (rows and columns turn). A solver takes it all the way to a start state that needs no data: the bytes in sorted order, named by the histogram (the last row is left as found and stored as it is). The archive is sizes + histogram + last row + the compressed list. The solver fixes the cells in reading order; each wanted byte is fetched from a later cell by four moves (column, row, column back, row back) that cycle three cells and leave the rest alone. Two rules for choosing the source cell were run (first in reading order; nearest column in the nearest row) and the smaller archive is shown. Lists:

- **moves**: every move, 5 bytes each (axis, index, amount);
- **fetches**: one pair (rows down, columns right) per cell, 4 bytes, from which the four moves follow;
- **gaps**: no puzzle at all: for each byte value in turn, the steps between its occurrences in the file.

"Order 0" is the size of the file when every byte is coded by how often its value occurs. Every archive was decoded from its own bytes and compared with the file.

First 65,536 bytes of each file, 256 x 256:

| File | Moves | Moves, uncompressed | Order 0 | xz: file | xz: moves | xz: fetches | xz: gaps | CM3: file | CM3: moves | CM3: fetches | CM3: gaps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| enwik8 | 260,808 | 1,304,040 | 40,706 | 22,604 | 155,120 | 54,992 | 50,507 | 17,845 | 93,271 | 47,201 | 49,491 |
| dickens | 258,316 | 1,291,580 | 37,752 | 24,396 | 146,948 | 53,228 | 48,319 | 19,160 | 86,764 | 44,516 | 47,220 |
| ptt5 | 46,732 | 233,660 | 4,743 | 2,720 | 17,113 | 5,417 | 4,508 | 2,651 | 10,316 | 4,964 | 4,278 |
| kennedy | 261,096 | 1,305,480 | 28,414 | 4,920 | 103,911 | 35,391 | 7,070 | 2,605 | 59,737 | 28,652 | 6,253 |
| mr | 261,100 | 1,305,500 | 22,358 | 13,452 | 99,995 | 24,163 | 19,758 | 11,757 | 41,702 | 20,245 | 18,272 |
| x-ray | 261,096 | 1,305,480 | 53,292 | 36,432 | 168,865 | 52,881 | 47,512 | 31,729 | 102,738 | 47,484 | 44,056 |
| random | 261,056 | 1,305,280 | 65,510 | 65,600 | 225,653 | 82,221 | 80,956 | 65,654 | 152,829 | 74,198 | 78,272 |

First 262,144 bytes of each file, 512 x 512:

| File | Moves | Moves, uncompressed | Order 0 | xz: file | xz: moves | xz: fetches | xz: gaps |
|---|---:|---:|---:|---:|---:|---:|---:|
| enwik8 | 1,046,300 | 5,231,500 | 165,001 | 79,116 | 518,097 | 219,245 | 189,000 |
| dickens | 1,034,548 | 5,172,740 | 148,096 | 85,820 | 493,298 | 208,518 | 188,185 |
| ptt5 | 809,076 | 4,045,380 | 46,691 | 25,444 | 151,079 | 54,371 | 44,094 |
| kennedy | 1,046,504 | 5,232,520 | 114,265 | 14,420 | 340,880 | 130,672 | 17,271 |
| mr | 1,046,492 | 5,232,460 | 100,069 | 62,024 | 342,495 | 98,231 | 87,866 |
| x-ray | 1,046,444 | 5,232,220 | 212,281 | 137,552 | 556,323 | 199,651 | 175,042 |
| random | 1,044,528 | 5,222,640 | 262,121 | 262,216 | 766,365 | 327,237 | 320,540 |

On the 64 KiB slices the list of moves, compressed, is 4.6 to 21 times the compressed file with xz and 3.2 to 23 times with CM3; the fetch list 1.5 to 7.2 times with xz. The 256 KiB slices give the same picture: the fetch list is 1.5 to 9.1 times the compressed file with xz, the moves 4.0 to 24 times. On random bytes (64 KiB) the fetch list costs 74,198 bytes for a file of 65,536: nothing is uncounted.

<img src="results/lists.svg" alt="Dot chart: size of the compressed move lists relative to the compressed file, per file" width="760">

What the list holds explains the numbers. A fetch says how far away the next copy of the wanted byte is, so the whole list is, for each byte value, the places where it occurs: an index of the file by value. What came before each byte, which is what xz and CM3 predict from, is no longer in view. On the two text files and on random bytes every list ends above the order-0 size. On the pictures and the spreadsheet the plain gap list goes below it, because equal values bunch together or come back at regular steps, and still stays above the compressed file. With xz the puzzle's fetch list is larger than the plain gap list on every file: by 2% to 22% on six of them and 5.0 times on the spreadsheet. The likely reason is that each fetch also displaces two other cells, which breaks the regular steps of a table. With CM3 the order is reversed on enwik8, dickens, random, where the fetch list is the smaller of the two.

Planted: the start state of the text slice with k random row or column turns applied, so a list of k moves (5 bytes each) is known to exist. Source rule: first in reading order.

| Turns planted | Known list | Moves in the solver's list | Uncompressed | xz of the solver's moves | xz of its fetches | xz of the state itself |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5 B | 184 | 920 | 720 | 752 | 476 |
| 4 | 20 B | 84,140 | 420,700 | 21,380 | 4,660 | 988 |
| 16 | 80 B | 126,052 | 630,260 | 37,020 | 11,080 | 2,132 |
| 64 | 320 B | 194,956 | 974,780 | 65,344 | 21,516 | 5,544 |
| 256 | 1,280 B | 251,076 | 1,255,380 | 118,456 | 41,836 | 17,712 |

The solver does not find the short list, and compressing its long list does not give the short one back: the compressed list stays above xz on the state itself. Each fetch moves cells that were already in place, so a handful of turns grows into tens of thousands of moves. Finding the short list is the search problem of sections 2 and 3; a compressor after the solver does not replace it.

### 5.3 The shortest list of every block

`blocklists.cpp`, `blocklists.py`. On the 24-bit puzzle of section 1 (4 x 6, rotations and XOR, 80 moves, every state reachable) the shortest list of every state is known exactly. Each 3-byte block of a file (first 1,048,575 bytes) is replaced by its shortest list: start state, moves, end mark, one byte each. The lists are then compressed (smallest of three layouts per tool); every one was turned back into the file.

Control (`relabel.py`): the same blocks renamed by one fixed random one-to-one table over all 2^24 values. Equal blocks stay equal and nothing else of the file is kept.

| File | Moves per block | Lists, uncompressed | Lists at the fixed price of section 1 | xz: file | xz: lists | xz: blocks renamed at random | CM3: file | CM3: lists | CM3: blocks renamed at random |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| enwik8 | 5.59 | 2,651,977 | 1,918,720 | 302,792 | 457,276 | 466,992 | 225,003 | 402,234 | 430,794 |
| dickens | 5.61 | 2,659,962 | 1,925,219 | 310,240 | 413,252 | 434,316 | 230,466 | 349,972 | 374,600 |
| ptt5 | 0.78 | 474,921 | 217,700 | 39,860 | 72,444 | 63,624 | 43,634 | 59,345 | 61,389 |
| kennedy | 3.99 | 2,055,230 | 1,445,025 | 51,868 | 179,280 | 156,752 | 14,296 | 151,022 | 195,604 |
| mr | 2.95 | 1,730,231 | 1,135,751 | 264,592 | 356,372 | 361,404 | 211,181 | 284,386 | 317,602 |
| x-ray | 5.31 | 2,554,920 | 1,841,737 | 536,956 | 813,540 | 828,204 | 444,706 | 729,690 | 812,113 |
| random | 5.50 | 2,621,537 | 1,894,603 | 1,048,688 | 1,456,572 | 1,048,688 | 1,049,384 | 1,332,779 | 1,049,370 |

A standard compressor on the lists does far better than the fixed price per move, and on every file it does worse than the same compressor on the file: +33.2% to +245.6% with xz, +34.7% to +956.4% with CM3. On random bytes the lists cost 1,332,779 bytes with CM3 against 1,048,575: of the 846,028 bytes that the fixed price spends beyond the file, the compressor wins back 66%. Block and shortest list determine each other, so the lists hold exactly the information of the file; what changes is how visible it is.

The control says how visible. On the six real files the lists compress about like the blocks renamed at random: from 5% smaller to 14% larger with xz, and 3% to 23% smaller with CM3. So the shortest lists keep little of the file beyond which blocks are equal; the likeness between blocks that differ a little, and repeats that do not start on a block boundary, are gone in both. On random bytes the renaming costs nothing and the lists still cost 27% more than the file.

### 5.4 A solver built to keep its list regular

`regular.py`. The solvers of 5.2 were written to solve, with no thought for what their lists look like. Here the solver is chosen for the compressor: regular means smaller after the same tool, not fewer moves. Two steps: the same puzzle with other solvers, then puzzles with free cells.

**The same puzzle.** Byte torus, sorted start state, four-move fetches, as in 5.2. The solver is free in which of the equal bytes it fetches and in the order it fixes the cells. Three solvers:

- **sorted order, habit**: the order of 5.2; among the cells that hold the wanted byte, the one at the offset used most often so far (32 offsets remembered), otherwise the first.
- **file order, first**: the solver starts from the sorted state and fixes the cells in the order of the file, so the list has one entry per byte of the file, in file order. Source: the first cell that holds the byte.
- **file order, lanes**: the same order. In the sorted state each byte value fills whole rows. The solver takes the byte from the row it used last for that value, in the column of the cell being fixed, while that row still has it there; then from another row it has used, a new row, or one or two columns aside.

A fetch is written as (rows down, columns right) or, in file order, as (source row, columns right); the smaller archive per tool is shown. First 65,536 bytes of each file:

| File | xz: file | xz: solver of 5.2 | xz: sorted order, habit | xz: file order, first | xz: file order, lanes | CM3: file | CM3: solver of 5.2 | CM3: sorted order, habit | CM3: file order, first | CM3: file order, lanes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| enwik8 | 22,604 | 54,992 | 64,936 | 102,056 | 66,860 | 17,845 | 47,201 | 62,808 | 95,070 | 61,465 |
| dickens | 24,396 | 53,228 | 64,900 | 102,284 | 64,200 | 19,160 | 44,516 | 61,779 | 94,642 | 58,749 |
| ptt5 | 2,720 | 5,417 | 6,857 | 7,609 | 6,781 | 2,651 | 4,964 | 6,330 | 7,470 | 6,519 |
| kennedy | 4,920 | 35,391 | 48,603 | 49,927 | 33,063 | 2,605 | 28,652 | 41,587 | 45,346 | 29,883 |
| mr | 13,452 | 24,163 | 33,603 | 44,791 | 30,395 | 11,757 | 20,245 | 27,586 | 38,966 | 26,699 |
| x-ray | 36,432 | 52,881 | 64,985 | 94,217 | 76,933 | 31,729 | 47,484 | 58,402 | 89,564 | 73,523 |
| random | 65,600 | 82,221 | 89,089 | 115,893 | 89,093 | 65,654 | 74,198 | 80,461 | 114,347 | 87,054 |

With xz the new solvers give a smaller list than the solvers of 5.2 on kennedy; with CM3 on no file; on the 262,144-byte slices with xz on no file. The lanes list is 2.1 to 6.7 times the compressed file with xz on the six real files. On the text slice the lanes solver gets its bytes like this: 6% already in place, 33% from the lane in use, 32% from another known lane, 8% from a known lane, columns aside, 9% from a new lane, 11% from elsewhere. A row serves each column once, so the row in use changes all the time, and every fetch leaves the byte it displaced somewhere in the stock, from where it has to be fetched later by an entry of its own. The settings were compared with xz on three of the slices (`results/regular-sweep.json`): the number of lanes remembered, their order and the sideways reach move the lanes list by at most 6%. For the habit solver the smallest list on all three comes with one remembered offset, and it is still 2.5%, 5.5%, 0.5% larger than the list of the first-in-reading-order rule of 5.2 (lists alone, without the header: 55,784 against 54,420 bytes on the text slice).

**Puzzles with free cells.** On the torus above every cell is both stock and destination. Below, the grid has blank cells, as the 15-puzzle has one, and the solver needs no commutators: every move is one plain turn. The start state is still named by the histogram, and the decoder applies the moves to it.

- **two rings**: only row 0 and column 0 of a large torus are used. The row holds the sorted bytes, the column collects the file. Per byte: turn the row until the byte is at the corner, turn the column by one.
- **warehouse**: row 0 is kept blank; the file is built in the first columns; to the right every byte value has columns of its own, as tall as the grid. Per byte: its column up by one, row 0 turned until the byte is over its place, that column up by one. **Hub** splits the row turn in two, so that one move depends on the byte only and the other on the place only.
- **tall**: one column per byte value, as tall as the file, and one column for the file. Three moves per byte, none of which depends on the place. The column of a byte value is its own number, so one byte plane of the list is the file itself (with two byte values exchanged, since column 0 is taken). The grid has 257 columns and one row more than the file has bytes; nearly all of it is blank.

Moves are 7 bytes (axis, index, amount). Three layouts of the same list were compressed: the records as they are, byte planes of the record, and byte planes of the group of moves made for one byte; the smallest is shown. First 65,536 bytes:

| File | Order 0 | xz: file | xz: two rings | xz: warehouse | xz: warehouse, hub | xz: tall | CM3: file | CM3: two rings | CM3: warehouse | CM3: warehouse, hub | CM3: tall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| enwik8 | 40,706 | 22,604 | 107,392 | 116,404 | 42,360 | 23,248 | 17,845 | 105,654 | 108,370 | 36,426 | 18,818 |
| dickens | 37,752 | 24,396 | 112,868 | 118,612 | 44,320 | 25,016 | 19,160 | 110,502 | 109,768 | 37,229 | 20,286 |
| ptt5 | 4,743 | 2,720 | 8,105 | 10,165 | 5,193 | 3,245 | 2,651 | 8,234 | 10,717 | 5,310 | 3,595 |
| kennedy | 28,414 | 4,920 | 49,975 | 65,891 | 10,935 | 5,587 | 2,605 | 50,355 | 67,319 | 9,708 | 3,364 |
| mr | 22,358 | 13,452 | 49,167 | 45,847 | 17,767 | 14,063 | 11,757 | 42,636 | 51,252 | 15,823 | 12,417 |
| x-ray | 53,292 | 36,432 | 87,589 | 95,557 | 43,669 | 37,361 | 31,729 | 78,527 | 98,823 | 42,742 | 32,660 |
| random | 65,510 | 65,600 | 132,725 | 152,229 | 74,601 | 67,793 | 65,654 | 131,824 | 146,312 | 71,600 | 66,815 |

The tall list by layout, to show how much of the result is the form of the list:

| File | xz: file | xz: records | xz: planes | xz: planes per byte | CM3: file | CM3: records | CM3: planes | CM3: planes per byte |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| enwik8 | 22,604 | 33,808 | 51,836 | 23,248 | 17,845 | 27,170 | 40,166 | 18,818 |
| dickens | 24,396 | 35,260 | 55,888 | 25,016 | 19,160 | 27,510 | 42,204 | 20,286 |
| ptt5 | 2,720 | 5,513 | 6,773 | 3,245 | 2,651 | 5,045 | 5,926 | 3,595 |
| kennedy | 4,920 | 8,823 | 12,339 | 5,587 | 2,605 | 8,724 | 8,918 | 3,364 |
| mr | 13,452 | 21,671 | 30,863 | 14,063 | 11,757 | 14,667 | 24,601 | 12,417 |
| x-ray | 36,432 | 66,837 | 73,165 | 37,361 | 31,729 | 35,471 | 48,644 | 32,660 |
| random | 65,600 | 114,521 | 148,853 | 67,793 | 65,654 | 67,312 | 93,888 | 66,815 |

<img src="results/regular.svg" alt="Dot chart: size of the compressed move list relative to the compressed file, for four solvers, per file" width="760">

The lists get smaller as the moves depend less on the place and on what was used before. In two rings the length of each turn depends on how many copies of both bytes are gone; in the warehouse a column holds only as many bytes as the grid has rows, so the column of a frequent byte changes, and one move counts the place. In the tall puzzle neither happens, and the list ends 525 to 2,193 bytes above the file with xz and 660 to 1,161 bytes above the file with CM3. With xz at 64 KiB the excess splits like this (`regular.py excess`): the header with the histogram, 277 to 525 bytes; the plane that holds the file compresses within 40 bytes of the file; the same number written a second time, as the amount of the second move, adds 52 to 144; the planes that never change add 192 to 1,524. The last two grow with the slice (100 to 372 and 772 to 3,348 bytes at 262,144), so the list does not converge on the file; it stays a little above it. With xz at both slice sizes, and with CM3 at 64 KiB, no list is smaller than the compressed file. With zstd the tall list is smaller than zstd on the file on kennedy (579 bytes, 65,536-byte slice), mr (251 bytes, 65,536-byte slice). That is zstd and not the puzzle: the same file with as many zero bytes in front, which is how the file plane sits in the list, gives 6,895 against 7,776 bytes on kennedy, 15,399 against 15,696 bytes on mr; zstd -19 does less well on these short inputs alone. On the 262,144-byte slices with xz the tall list is 931 to 4,245 bytes above the file, the warehouse with hub 1.2 to 2.7 times the file, the lanes solver on the plain torus 2.3 to 9.2 times on the real files.

Planted states of 5.2 (sorted text slice plus k turns), xz:

| Turns planted | Known list | xz of the state itself | Solver of 5.2, fetches | sorted order, habit | file order, first | file order, lanes | tall |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5 B | 476 | 752 | 752 | 808 | 812 | 1,040 |
| 4 | 20 B | 988 | 4,660 | 7,356 | 2,556 | 2,976 | 1,568 |
| 16 | 80 B | 2,132 | 11,080 | 14,736 | 8,768 | 10,596 | 2,776 |
| 64 | 320 B | 5,544 | 21,516 | 27,252 | 23,736 | 21,944 | 6,220 |
| 256 | 1,280 B | 17,712 | 41,836 | 47,776 | 68,028 | 48,312 | 18,364 |

In file order a planted state needs fewer fetches, because most cells are already in place (60,704 of 65,280 after four turns), and the list is smaller than that of 5.2 for 4 and 16 turns and not for the others. It is 1.7 to 4.1 times xz on the state, and far from the known list: no solver here looks for the turns that were applied. The tall list follows xz on the state plus its header, as it does on any file.

The regular end of this scale is reached, and it is the file. A list is regular when the entry for a byte depends on the byte alone; such a list is the file with its bytes renamed, the compressor finds in it what it finds in the file, and the puzzle adds the constant parts. The same holds on the plain torus, in file order, if an entry names the byte to fetch and leaves the choice of cell to a fixed rule that the decoder repeats: that list is the file by definition, so it was not built. Every dependence on place or on the state of the stock adds to the list something the file does not contain. A list smaller than the compressed file needs moves that say more than "this byte next".

### 5.5 Reading

- Compressing the list is worth doing and costs nothing to add: it brings a list with a rule down to a few bytes and a random one to its floor (5.1).
- Turning the whole file into moves and compressing those loses on every file tried: with the shortest lists on small blocks the result is 1.3 to 3.5 times the compressed file with xz and 1.3 to 10.6 times with CM3 (5.3), and more with a solver on the whole file (5.2). The moves of a rotation puzzle say where things are; they do not say what the data repeats.
- The pipeline itself is sound and is how the usual tools are built. In zip and xz the file is rewritten as a list of moves of another kind ("copy n bytes from d bytes back", "new byte") and that list goes to an entropy coder. The difference lies in the kind of move: a copy names a regularity of the data directly, so data with repeats gives a short list with skewed numbers; a layer rotation does not.
- A solver can be built so that its list is regular, and the most regular list is the file under other names: it compresses like the file and not better (5.4). What the solver would have to add is moves that stand for more than one byte, or for a guess of the next one; those are the copy moves above, the rules of a grammar, and the layer-wide moves of section 4.

## 6. The four open points of the idea

1. **One move that pays off in many places.** Yes, and it is the only kind that paid on real files: a move
   applied to every layer at once costs a few bytes whatever the file size. Such moves exist when the file really
   has axes (records, pixels, samples). They are the layout steps that image formats and column stores already
   use; the puzzle search finds them from the data, and a shear can make up for a folding that is slightly off.
2. **Move lists that are themselves compressible.** A rotation per layer is a list of numbers. When the list
   follows a rule (a shear) it costs a few bytes; when it does not (a random scramble) it costs its full length
   and pays only if what it uncovers is worth more, as in the scrambled pictures. Section 5 measures this
   directly, and also the stronger form in which the whole file becomes a move list: that form loses to the
   same compressor on the file, on every file tried. A solver that keeps the whole-file list regular
   brings it down to the size of the compressed file, at which point the list is the file under other names
   (5.4).
3. **More variety.** More geometries and more kinds of moves make every move cost more bits. On the 24-bit
   puzzle the number of states that gain falls when geometries are added; on random bytes and on compressed data
   the search changes nothing. Variety helps only where it adds cheap descriptions that real data actually has.
4. **Search from both ends.** It cuts the work to about the square root and recovers every planted list of up
   to six moves on the 8x8 board. It does not shorten the description, and the price of seven moves already
   exceeds the 64 bits of the board. On large states the limit is elsewhere: after four scrambling rounds
   nothing in the file says which move comes next, and no search short of trying keys can start.

## 7. Limits

- First MiB of each file (4 MiB for one run of the MR scan). The search is driven by xz; for CM3 only single
  moves and prefixes of xz's list were tried. paq8px was not run: it needed more than twelve minutes of
  processor time per MiB on this machine while it was busy.
- The search is greedy with two moves of lookahead and ranks candidates with quick stand-ins (zstd -3, xz -1)
  before the real archive decides. It does not change folding in mid-list, tries shears of one cell per slab
  only, proposes per-slab rotations only up to 65,536 slabs (lifted for the spreadsheet control), and does not
  try single-layer moves on large states.
- A first version of the search (one move ahead, three candidates per step) gave the same archives within
  0.3% on the four files it finished; its logs are in `results/first-run`.
- "Four rounds cannot be undone" is measured for two matchers (a row against the row before, and against the
  16 rows before); it is not a proof that no test finds a signal.
- Only the permutation stage of the Rubik's-cube image ciphers was used; their XOR stage was not attacked, and
  only the abstract of the cipher paper could be read.
- Section 5.2 uses one puzzle (byte torus), one start state (sorted bytes) and one family of solvers (fix
  the cells in reading order, two rules for the source cell), on slices of 64 KiB and 256 KiB; CM3 was run on
  the 64 KiB slices only. Section 5.3 takes, for each
  block, the first shortest list the search meets; other shortest lists of the same block were not compared.
- Section 5.4 tries three solvers on the plain torus and three puzzles with free cells. Their settings were
  compared with xz on three 64 KiB slices only. "The most regular list is the file" is true of the tall puzzle
  by the way it is built; that no solver on the plain torus can do better than the ones tried is not shown.
  A solver whose entries stand for more than one byte (a phrase, a guess from the row above) was not built
  here: it would be a dictionary or a filter in front of the compressor, which other parts of the lab measure.
- The 24-bit count uses six or 24 start states chosen by hand. "All lists counted" stops at 3 to 7 moves.
- The two pictures are scaled to 8 bits from 16-bit medical scans; they are not standard test pictures.
- Timings are not reported: the machine was heavily loaded by other work.

## 8. Related work

- Amano et al., *How to Solve the Torus Puzzle*, Algorithms 5(1), 2012, doi:10.3390/a5010018
  (<https://www.mdpi.com/1999-4893/5/1/18>): rows and columns of an m x n grid rotated cyclically. Every
  arrangement can be reached when m or n is even, half of them otherwise; at most 4mn + c·max(m, n) moves are
  needed and, by counting, at least ε·mn for some boards. The rotations-only rows of the census are this puzzle
  on 24 bits.
- Demaine, Demaine, Eisenstat, Lubiw, Winslow, *Algorithms for Solving Rubik's Cubes*, arXiv:1106.5736
  (<https://arxiv.org/abs/1106.5736>): the n x n x n cube needs Θ(n²/log n) moves, the lower bound again by
  counting; shortest solutions are NP-hard for an n x n x 1 variant with some cubies ignored.
- Loukhaoukha, Chouinard, Berdai, *A Secure Image Encryption Algorithm Based on Rubik's Cube Principle*,
  Journal of Electrical and Computer Engineering 2012, doi:10.1155/2012/173931
  (<https://doi.org/10.1155/2012/173931>): the scramble of section 3 is modelled on its row and column
  rotations; the cipher then applies XOR with two keys. Only the abstract could be read.
- Hoogeboom, Peters, van den Berg, Welling, *Integer Discrete Flows and Lossless Compression*, NeurIPS 2019,
  arXiv:1905.07376 (<https://arxiv.org/abs/1905.07376>): data = a chain of learned reversible integer maps
  applied to a simple state. The moves are trained once and shared by all data, which is how their cost is
  spread.
- Zenil et al., *A Decomposition Method for Global Evaluation of Shannon Entropy and Local Estimations of
  Algorithmic Complexity*, arXiv:1609.00110 (<https://arxiv.org/abs/1609.00110>): small blocks priced by
  the total probability of all small programs that print them, the idea behind "all lists counted".
- The Burrows–Wheeler transform is the standard example of one reversible permutation, named by a single
  index, that helps every later stage; earlier results in this notebook are in
  [reshape-tournament](../reshape-tournament/README.md), [stride-scan](../stride-scan/README.md),
  [transform-controls](../transform-controls/README.md) and [coincidence-hunt](../coincidence-hunt/README.md).

## 9. Run it again

`CORPUS` is a folder with `enwik8/enwik8`, `silesia/*` and `canterbury/*` (the public downloads; default
`../corpus` beside the repository). `PUZZLE_CM3` is the `cm3` binary of the tables study (branch `plain`).

```
mkdir -p work && head -c 1048576 /dev/urandom > work/random.bin && head -c 3145728 $CORPUS/enwik8/enwik8 > work/enwik8.3m
g++ -O3 -march=native -fopenmp -std=c++20 -o work/census census.cpp
./work/census work/random.bin work/enwik8.3m $CORPUS/canterbury/ptt5 $CORPUS/canterbury/kennedy.xls > results/census.json
python3 test_puzzle.py          # 300 round trips of random move lists
python3 mitm.py work/random.bin $CORPUS/enwik8/enwik8 $CORPUS/canterbury/ptt5 $CORPUS/canterbury/kennedy.xls
python3 scramble.py && python3 signal.py && python3 foldscan.py
./run_all.sh                    # real files, null and planted controls (results/real)
python3 keylists.py             # section 5.1 (needs PUZZLE_CM3)
python3 movelist.py 256 && python3 movelist.py 512 xz,zstd      # section 5.2
g++ -O3 -march=native -std=c++20 -o work/blocklists blocklists.cpp && python3 blocklists.py && python3 relabel.py   # section 5.3
python3 regular.py test && python3 regular.py sweep && python3 regular.py 256 && python3 regular.py 512 xz,zstd && python3 regular.py excess   # section 5.4
python3 figures.py && python3 report.py     # these two need only results/
```

The random file is new on every run, so the counts for random blocks and the sizes on random bytes change
slightly; the results here were made with one such file, which is not kept.

