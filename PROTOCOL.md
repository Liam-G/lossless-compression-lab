# Protocol

What was fixed, when, and what was looked at before. Dates are 2026 unless a year is given.

## Population (fixed before any table was opened)

Every table of the [Rdatasets](https://github.com/vincentarelbundock/Rdatasets) collection, at a pinned commit, with at least 500 rows, 3 numeric
columns and 20,000 cells and at most 200 columns, identical files once: 389 tables. The parity of a hash of the name splits them into 198
development and 191 held-out tables ([`experiments/population.json`](experiments/population.json)). At most the first 2 MiB of each table is used,
unless an experiment says otherwise.

## Rules for every number

1. An archive counts all of its bytes: headers, formulas, number formats, parameters. The program is not counted, as is usual for a general tool.
2. An archive is decoded, and the result compared byte for byte with the input, before its size is recorded. Controls that cannot be decoded
   are marked.
3. Every table of an experiment is reported, also when it gets larger.
4. Code and summary script are committed before the held-out tables are run (use 6: fixed by the hashes of the files instead, and committed later). What was
   added afterwards is called *post hoc*.

## Uses of the held-out tables

| Use | Experiment | Frozen before? |
|---|---|---|
| 1 | Formula search, December 1–2 | code and summary |
| 2 | Recurrences | code and summary; the results of use 1 were known |
| 3 | Shared factors (not included here, see [NEGATIVE-RESULTS.md](NEGATIVE-RESULTS.md)) | code and summary |
| 4 | Hints | code and summary; formulas taken from use 1 |
| 5 | Full-length tables, December 16 | this file and [`experiments/full_length.py`](experiments/full_length.py) |
| 12 | The formulas under paq8px, December 30, first 256 KiB | this file and [`experiments/stronger.py`](experiments/stronger.py); formulas taken from use 1, results in CM3 known |
| 18 | The 58 tables without a formula coded once, and every record read again by package, 1 January 2027 | this file; nothing is compared on the 58 tables, and the analysis by package is *post hoc* |

The number model ([second paper](paper/numbers.pdf)) did not use the held-out tables at all. It was designed on 24 of the development tables, cut to 75 kB, and is evaluated
on a second population (use 6; a second look at it, use 7; the same tables as a columnar file, use 8; predictors left out, use 10; the LSTM
of paq8px, use 11; everyday tools for scale, use 13; cmix, use 14; the number model inside cmix, use 15; Virtual, use 16; the records read again by source, use 18; time and memory, use 20), on two long tables of the first paper (use 9; Squish on one of them, use 17), and on tables from outside every collection used before (use 19).

So "held-out" means *not used to design the method*, not *seen once*. The comparison of hints with ranks reuses the formulas of use 1.

## Use 5: full-length tables (written before the run)

*Question.* On the two long tables measured so far, hints kept their gain and ranks lost it. Both tables had been looked at before. Does this hold on
long tables that nobody chose?

*Tables.* All tables of the population with at least one kept formula whose file is longer than 2 MiB: 20 held-out (primary) and 18 development
(secondary, run only if time allows). The first 24 MiB in whole lines. The formulas are those found in the first 2 MiB.

*Primary comparison.* Two hints against ranks, both relative to the table as it is, on the 20 held-out tables: total size, number of tables where hints
are smaller, and a two-sided Wilcoxon signed-rank test on the log ratio of the two sizes. *Expectation:* hints smaller.

*Secondary.* The arm with the columns moved and no hints; the same tables at 2 MiB (use 4) next to their full length.

*Settings.* Those of use 4; 2^18 buckets per context up to 4 MiB and 2^20 above, the rule already in the codec.

### What happened (written after the run)

The 20 held-out tables were run once, without errors, and all are reported (`results/full-length/held-out.jsonl`). Hints were smaller in 16 of 20, p = 0.001, as expected. The 18
development tables were not run. Added afterwards: the bootstrap interval, the total without the longest table, and the test that compares the advantage at 2 MiB and at full length.

In the same session 30 of the 133 tables of use 4, drawn with a fixed seed, were compressed again with the cleaned-up mixer: 163 of 210 sizes are identical and the others differ by 1 byte.

## Use 6: the number model on a second population (written before the run)

*Question.* Does predicting numbers as numbers make a strong context mixer better on tables that neither the author nor the design has seen, and does it
do so in a mixer that the author did not write?

*Tables.* The tables of two benchmark suites of OpenML that others put together, CC18 (72 data sets for classification) and CTR23 (35 for regression),
under the size rule of the first population: at least 500 rows, 3 numeric columns and 20,000 cells, at most 200 columns, identical files once, no sparse
files. 59 tables are left; [`experiments/openml.json`](experiments/openml.json) lists them with their hashes, and the 48 left out with the reason. The
text after the `@data` line is used byte for byte, so how a number is written (`5.0`, `0.1000000015`) is the choice of whoever uploaded the file. They
were downloaded and hashed before the model was finished; only names, sizes and counts of columns were looked at.

*Size.* The first 256 KiB of each table in whole lines, because paq8px codes about 2 kB per second.

*Arms.* Those of [`experiments/numbers.py`](experiments/numbers.py): xz, CM3 with the settings of the paper, CM3 in three steps (cells, values, origins), CM3
with formulas and with both, paq8px v217 at level 6 and the same program with the number model added
([`paq8px/number-line.patch`](paq8px/number-line.patch)). Real archives, decoded and compared.

*Primary comparison.* paq8px with the number model against paq8px as published: total size, number of tables where it is smaller, two-sided Wilcoxon
signed-rank test on the log ratio of the sizes. *Expectation:* smaller; on the 24 development tables, at 75 kB, the total
fell by 16.3% and every table got smaller.

*Secondary.* CM3 with against CM3 without the number model; CM3 with it against paq8px; what each step adds; whether formulas still help.
[`experiments/frozen/summary_numbers.py`](experiments/frozen/summary_numbers.py) computes all of them.

*Frozen.* SHA-256 of the code before the run, in [`experiments/frozen/numbers.sha256`](experiments/frozen/numbers.sha256). The tables are run once; an arm that
fails is reported as an error and not repaired.

### What happened (written after the run)

The 59 tables were run once, on December 24: 531 archives, all decoded and compared, no errors (`results/numbers/openml.jsonl`, summary in
`results/numbers/openml-summary.json`). The expectation held: paq8px with the number model is 11.1% smaller in total than paq8px (2,162,801 against 2,431,923 bytes),
12.2% on geometric average (95% interval 9.6% to 15.0%), smaller in 59 of 59 tables, p = 2 × 10⁻¹¹. The gain is smaller than on the development tables (16.3%).

Secondary: CM3 gains 12.1% (59 of 59). Of its steps, the number line gives 10.0%, the origins 2.3% in total but with no difference per table (smaller in 10, larger in 21 by at
most 1.0%, p = 0.84), and cells in quotes nothing, because no table has a delimiter inside quotes. Formulas alone save 6.4%, and 2.5% on top of the number model.

Deviations, none of which changed the code or the data of the run:

- The shell that started the run stops its jobs after two hours. The run was stopped after 254 archives, among them all 118 of paq8px, and resumed from a copy of the frozen
  files, checked against the hashes, with five workers instead of four. Finished archives were not run again.
- Partial results were read during the run: the first eight records, to see that it worked, and the frozen summary on the 254 archives of the first part, which held the whole
  primary comparison. Nothing was changed on either occasion.
- During the first part, `Makefile` and `cm3/enwik8.config` were edited in the working tree (the paper target; settings that the mixer no longer accepts). The binaries had been
  built before, the running code was already loaded, and the second part used the frozen copy. `sha256sum -c` therefore fails on these two files at the commit that holds the results, and passes on the commit before it.

Changed after the run (25 December 2026), so `sha256sum -c` also fails on `cm3/origins.hpp`, `tabhints/hints.py` and `experiments/openml.py` from that commit on:

- `cm3/origins.hpp`: the search for the numerator of a quotient did not end when the numerator was above 2^53, where adding 1 to a double changes nothing. A table with a quotient of two
  cells and one very large value made the program run forever. Such numerators are now skipped (`tests/test_numbers.py`, "quotients above 2^53").
- `tabhints/hints.py`: an archive header is accepted only with the two table sizes the encoder writes; other values made the decoder ask for much more memory.
- `experiments/openml.py`: the name of a table, which comes from the server, is reduced to letters, digits, dot, dash and underscore before it becomes a file name, and only web
  addresses are fetched. None of the 107 names listed in `experiments/openml.json` changes.

The arms *numbers* and *numbers + formulas* were run again on the 59 tables with the changed code: all 118 archives have the size recorded in `results/numbers/openml.jsonl`.

Added afterwards (post hoc): the total without a family of five related tables, the comparison of the best CM3 arm with the best paq8px arm, the development tables at 256 KiB and
with the LSTM of paq8px, ten columns of known entropy, text files without tables, the cost of each digit, and one table at 24 MiB in CM3 (`results/numbers/`).

## Use 7: the second population again, after the correction and at 2 MiB (written before the run, 29 December 2026)

The 59 tables of use 6 are used a second time. Their results at 256 KiB are known, so nothing here is a first look; what is fixed in advance is the
tables, the arms and what is compared.

*Programs.* The code as published at commit `36b7e0d`, that is with the three changes listed above. paq8px with the number model is built as
[`paq8px/README.md`](paq8px/README.md) says (binary `2f9aa5c61c37a7f6…`); CM3 with `make` (`cd4425a33973cdfd…`); paq8px without the model is the binary of use 6
(`55c75e9d37796bc4…`). `experiments/numbers.py` gets a command `long` and an arm *paq8px + values*; its cut at 256 KiB gives the same bytes as before
(14,296,830 in 59 tables).

*Part A: the primary comparison with the published code.* The arm *paq8px + numbers* on the 59 tables at 256 KiB. The 59 archives of use 6 were made
before the correction of `cm3/origins.hpp`, and only the CM3 arms were made again after it. *Expectation:* 59 sizes equal to those of use 6. Whatever
comes out, the paper reports both.

*Part B: the two parts of the model in paq8px.* The same patch without the origins (*paq8px + values*, one changed line, binary `2cf78a799ac3bda8…`)
on the 59 tables at 256 KiB. In use 6 the two parts were separated in CM3 only. *Expectation:* as in CM3, where the number line gave 10.0% and the
origins 2.3% in total, the latter from a few tables.

*Part C: 2 MiB.* All tables whose file is longer than 2 MiB, 18 of the 59, the first 2 MiB in whole lines (37,746,183 bytes together). Arms: xz, CM3,
CM3 with the number model, paq8px, paq8px with the number model. *Primary comparison:* paq8px with the model against paq8px, total size, tables that
get smaller, two-sided Wilcoxon signed-rank test on the log ratio. *Expectation:* smaller in every table. *Secondary, without an expectation:* whether
the gain on these 18 tables is larger or smaller at 2 MiB than it was at 256 KiB. On eight development tables it was slightly smaller at 256 KiB
(22.2% in total) than at 75 kB (25.0%), so we do not predict the direction.

Every size is a real archive, decoded and compared. The machine is shared with other work, so the times are not a measurement of speed. Results go to
`results/numbers/openml-after.jsonl` (parts A and B) and `results/numbers/openml-2mib.jsonl` (part C).

### What happened (written after the run)

*Part A.* 59 archives, all decoded and compared, no errors. All 59 have the size recorded in use 6 (`results/numbers/openml-after.jsonl`).

*Part B.* 59 archives, no errors. The expectation held. Without the origins the patch saves 9.0% in total (2,213,547 bytes against 2,431,923) and every table gets
smaller; the origins add 2.3% (2,162,801 bytes), with 12 tables smaller, 15 larger by at most 0.1%, and no difference per table (p = 0.22). One table, `space_ga`,
holds 68% of the bytes that the origins save. Part B ran beside part C with two workers, from a second script, to save time. It had ended when the first
script reached its own part B, which found all 59 archives made and made none; no table and arm appears twice in the records.

*Part C.* 90 archives of the 18 tables, no errors (`results/numbers/openml-2mib.jsonl`). The expectation held: paq8px with the number model is smaller in all 18
tables, 6.2% in total (4,977,658 bytes against 5,309,246), 8.4% on geometric average, p = 8 × 10⁻⁶. On the first 256 KiB of the same 18 tables the gain is 5.6%. The
secondary question has no clear answer: the gain of a table is larger at 2 MiB in 9 tables and smaller in 9 (p = 0.47). In CM3: 7.1% at 2 MiB, 6.8% at 256 KiB,
larger in 10 and smaller in 8 (p = 0.61). The run shared the machine with other runs of this project, so its times are not used.

`experiments/numbers.py` was changed for this use, as said above, so `sha256sum -c` of the frozen list of use 6 fails on it as well from the commit that holds these results.

## Use 8: the same tables as a columnar file with a numeric codec (written before the run, 30 December 2026)

Every arm so far compresses the table as text. The usual way to store numbers is another one: parse them and give them to a codec for numbers. This
use asks what the 59 tables of use 6 take that way, at the same 256 KiB. It adds one arm and changes none of the others.

*The arm.* `experiments/columnar.py` writes a file that holds the table column by column and gives back the text byte for byte. For each column it
keeps the smallest of: the cells as text; the cells as whole numbers (the digits without the point, brought to the same number of decimals) coded by
pcodec 1.1.0 at level 8 or 12; the cells as 64-bit floating-point numbers coded by pcodec at level 8 or 12. A cell that the numeric form would not
give back exactly (a header, a missing value, another spelling) is kept as text beside the numbers, with one bit for each cell to say where; the
number of decimals of each cell is kept when it varies. All text of a table (text columns, exceptions, the bits, the decimals, lines with another
number of fields) goes through one LZMA2 stream at the setting of `xz -9e`, without the container of xz. The choice of each column costs one byte and
each stream of pcodec four bytes for its length; all of it is counted. The file is made to favour this route: it has no names, types or statistics as
a Parquet file has, and each column gets the best of five forms.

*Development.* The program is written and corrected on the development tables only (`dev`, `dev256` of the number study), then run once on the 59.
A table that does not come back byte for byte is an error and is reported as such.

*Comparisons.* Against the sizes of use 6 for the same bytes. *Primary:* the columnar file against paq8px with the number model: total size, tables
in which each is smaller, two-sided Wilcoxon signed-rank test on the log ratio. *Expectation:* the columnar file is larger in at least 50 of the 59
tables. *Secondary:* against `xz -9e` on the text (*expectation:* smaller in total), against CM3 with the number model and against paq8px without it
(no expectation). Results go to `results/numbers/openml-columnar.jsonl`.

### What happened (written after the run)

The program was written on the 24 development tables at 75 kB and the 8 at 256 KiB, where every table came back and the file was 26.9% and 32.3% smaller
than `xz -9e`. It was then run once on the 59 tables (`experiments/columnar.py` with SHA-256 `b25202766ea1bba4…`). All 59 came back byte for byte. 75% of
the 1,933 columns were stored as numbers.

| | Bytes | Against the columnar file | Smaller in |
|---|---:|---:|---:|
| `xz -9e` on the text | 3,571,636 | the columnar file is 17.0% smaller | columnar in 54 of 59 |
| columnar file | 2,963,419 | | |
| paq8px | 2,431,923 | −17.9% | 59 of 59 |
| **paq8px with the number model** | 2,162,801 | −27.0% | 59 of 59 |
| CM3 with the number model | 2,212,107 | −25.4% | 58 of 59 |

The expectation of the primary comparison held: the columnar file is larger in all 59 tables, by 5.6% where the two are closest. So did the secondary one.

Added afterwards (post hoc): the streams of pcodec alone, 2,558,445 bytes, against the whole archives of paq8px with the number model; they are larger in 45 of the 59 tables.

## Use 8, second part: the columnar file at 2 MiB (written before the run, 30 December 2026)

The first part leaves a doubt. At 256 KiB a column holds a few hundred to a few thousand values, and what pcodec writes once for each column is not
spread over many: the table with the most columns (119) is the one where the columnar file is largest against xz. The same program, unchanged (same
SHA-256), is therefore run on the first 2 MiB of the 18 tables of use 7, part C, and on no other table, so that it reads no bytes that were not
used already. Part C was still running when this was written; none of its sizes had been looked at.

*Comparison.* The columnar file against paq8px with the number model on the same bytes (part C): total size, tables in which each is smaller,
two-sided Wilcoxon signed-rank test on the log ratio. *Expectation:* the columnar file is larger in at least 15 of the 18 tables. *Secondary
expectation:* against `xz -9e`, the columnar file saves more in total at 2 MiB than at 256 KiB on these 18 tables. Results go to
`results/numbers/openml-columnar-2mib.jsonl`.

### What happened (written after the run)

All 18 tables came back byte for byte: 6,349,396 bytes for 37,746,183. The expectation held: paq8px with the number model is smaller than the columnar file in all 18
tables, by 21.6% in total, against 20.5% on the first 256 KiB of the same tables. The secondary expectation held by little: against `xz -9e` the columnar file saves
18.1% at 2 MiB and 17.6% at 256 KiB, and is smaller in 15 of 18 tables against 16.

## Use 9: two long tables at 24 MiB, in paq8px and in CM3 (written before the run, 30 December 2026)

The second paper says that at many megabytes it has one measurement in CM3 and none in paq8px. This use fills that gap with the two long tables
of the first paper, forest cover and household electricity, at the 24 MiB of use 5. Neither is among the 59 tables of use 6 and neither guided
the design of the number model, but they are not blind either. Known before the run: on household electricity CM3 goes from 1,016,791 to 909,808
bytes with the number model (10.5% smaller), and a trial on its first 256 KiB, made today to see that paq8px reads the table and to measure the
time, gave 12,935 bytes without the model and 11,642 with it. Forest cover has given no result with the number model at any length: a run of 24 December did not end and left no record.

*Arms.* `paq8px` and `paq8px + numbers` at level 6 on both tables, with the programs of use 7 (SHA-256 `55c75e9d…` and `2f9aa5c6…`); in CM3,
`numbers` and `numbers, two hints` on forest cover and `numbers, two hints` on household electricity, with the program that made the row we
have (`bebe6585…`). Every archive is decoded and compared. These are single tables: the results are reported as such and enter no population
statistic.

*Expectations.* (i) paq8px with the number model is smaller than without on both tables; on household electricity by 5% to 12%. (ii) On
forest cover the gain is smaller than on household electricity, in both programs: its 55 columns are whole numbers of at most four digits, 44
of them 0 or 1, and the long decimals that the model was made for do not occur. (iii) In CM3 the number model with the two hints is smaller
than either alone on both tables. Results go to `results/numbers/long.jsonl`.

### What happened (written after the run)

The four archives of paq8px and the archive of CM3 with the number model on forest cover decoded. Expectation (i) held: with the model
paq8px goes from 942,413 to 877,470 bytes on household electricity (6.9% smaller) and from 1,229,694 to 827,340 on forest cover (32.7%).
Expectation (ii) failed, in both programs: forest cover gains far more than household electricity, 32.7% against 6.9% in paq8px and 25.8%
(835,598 against 1,126,897 bytes) against 10.5% in CM3. Its ten measured columns are tied to each other and to the row above, which we had
not weighed. *Post hoc*, to see whether that is the reason: the first 2 MiB of forest cover in CM3 with the switch of use 10
(`results/numbers/forest-ablation.jsonl`). There the model saves 14.6%, keeps 24% of that with the cell above as its only predictor, and
loses 3.4% without the nearest row alone. The 14.6% and the 25.8% do not measure what length does: the 2 MiB are the first rows of a
file that is not shuffled, coded by a later build of CM3 with a smaller table of contexts. Without the model, paq8px is larger than CM3 told the columns on forest cover.

Each of the four paq8px archives took between four and a half and seven and a half hours to make and decode. The two arms with the number
model and the hints together in CM3 ended last, because the person whose machine this is asked for fewer processes while these ran.
Expectation (iii) held on both tables: 665,699 bytes on forest cover, 20.3% below the model alone (835,598) and 25.5% below the hints alone
(894,037); 909,134 on household electricity, 0.1% below the model alone (909,808) and 4.4% below the hints alone (950,948).

## Use 10: the number model with predictors left out (written before the run, 30 December 2026)

The second paper names nine predictors and does not say which of them carry the gain. CM3 gets a switch (`CM3_NUMBERS_WITHOUT`, one bit for
each predictor) that leaves a predictor out of the mixture; without the switch the program writes the same archives as before, byte for byte,
which was checked on nine tables. `experiments/ablation.py` (SHA-256 `4b517373…`, with CM3 `8e4c9697…`) then codes the first 256 KiB of the 59 tables of use 6
sixteen times: without the number model, without the origins, with all predictors, with each of eight predictors left out in turn (the ninth,
the formula hint, is absent in these arms anyway), without both regressions, without the regressions and the nearest row, without both groups,
with only the cell above, and with only the two regressions. Nothing is chosen from the result: the model stays as it is. This is the third
use of these tables after the main run (uses 7 and 8 came before).

*Files changed for this use.* `cm3/numbers.hpp` and `cm3/cm3.cpp` got the switch, so `sha256sum -c` of the frozen list of use 6 fails on
them too from the commit that holds these results. The patch for paq8px includes the same header; the program used in uses 7, 9, 11 and 12
was built before the change, and with the switch unset the header does what it did: built again afterwards with the changed header, the
patched paq8px wrote the same archives, byte for byte, as the old program on four development tables.

*Known before the run.* A trial of the switch on the first 75 kB of six development tables and of three of these tables (GesturePhase,
MiceProtein, abalone) with three settings: leaving out the cell above or the slow regression changed the archives by less than 0.3%, and
keeping only the cell above made them 0.6% to 10.7% larger.

*Check.* The arms `no number model`, `without the origins` and `all predictors` must give the sizes of `cm3`, `values` and `numbers` in
`results/numbers/openml.jsonl` in all 59 tables.

*Expectations.* (i) No single predictor, left out, makes the total more than 1% larger: the others take its place. (ii) With only the cell
above, the total is at least 2% larger than with all predictors, and the model still keeps more than half of its saving against CM3 without
it: most of the saving comes from coding digits from a density, less from where the density is centred. (iii) Leaving out both regressions
costs more than leaving out both groups. Results go to `results/numbers/openml-ablation.jsonl`.

### What happened (written after the run)

All 944 archives decoded. The check held: the three arms that existed before have the sizes on record in all 59 tables. Expectation (i) held:
the single predictor whose absence costs most is the nearest row, 0.73% in total, and the cell above costs 0.06%. Expectation (iii) held:
without both regressions the total is 3.04% larger, without both groups 0.28%. Expectation (ii) held in its first half and failed in its
second. With only the cell above the total is 8.74% larger than with all predictors, and the model then keeps 36% of what it saves against
CM3 without it, not more than half: where the density is centred matters more than we thought. The two regressions alone keep 88%.

Partial results were read during the run, the first time on the four tables that were complete, to see that the check held; nothing was
changed. Afterwards the header of `experiments/ablation.py` was corrected (SHA-256 now `08fa2cbd…`): it said that a predictor
left out still learns, but its histogram of errors is not updated; the regressions are still fitted. The code is the same. A second run
on the development tables, started after this one, was stopped unfinished to free the machine and is not reported.

## Use 11: the second population with the LSTM of paq8px (written before the run, 30 December 2026)

The second paper compares the number model with the LSTM of paq8px on eight development tables only. `experiments/lstm.py` (SHA-256
`9d8f3e65…`) runs paq8px at level 8 with the LSTM (`-8L`), with and without the number model, on all 59 tables of use 6, and at level 6 on the
same bytes, so that each table has four archives. The programs are those of use 7 (SHA-256 `55c75e9d…` and `2f9aa5c6…`). No subset of the
tables is taken. This is the fourth use of these tables after the main run; nothing is chosen from the result.

*Changed before any archive was made.* The first plan was the first 256 KiB, the cut of use 6. The other runs of this day showed what that
costs on this machine, which is short of memory and shared: paq8px at level 6 needed two and a half hours to code 24 MiB, three times our
estimate, and the LSTM is some ten times slower. The cut is therefore the first 75,000 bytes in whole lines, the cut of the development
tables, which also makes the two sets of tables comparable. No archive of this use existed when the plan was changed.

*Known before the run.* On the eight development tables at 75 kB the model saved about as much on top of the LSTM as at level 6. The
program was tried on one of those tables and gave the sizes on record (292 and 204 bytes).

*Comparison.* With the model against without it, both at level 8 with the LSTM: total size, geometric mean with a bootstrap interval, tables
in which each is smaller, two-sided Wilcoxon signed-rank test. *Expectations.* (i) The model makes the total at least 7% smaller and is
smaller in at least 55 of the 59 tables. (ii) Its total saving on top of the LSTM is within two percentage points of its saving at level 6
on the same bytes. (iii) Without the model, level 8 with the LSTM saves less against level 6 than the model saves at level 6: the network
does not replace it. Results go to `results/numbers/openml-lstm.jsonl`.

### What happened (written after the run)

All 236 archives decoded. The three expectations held. (i) With the LSTM the model makes the total 10.8% smaller (684,796 against 767,856
bytes) and is smaller in all 59 tables. (ii) At level 6 on the same bytes it saves 11.6%, 0.8 points more. (iii) Without the model, level 8
with the LSTM is 1.0% smaller than level 6. Not expected: with the model in place the LSTM saves 0.2% instead of 1.0%, and the model gains
less with the LSTM than without in 55 of the 59 tables. The two overlap by that 0.8 points.

Partial results were read during the run, the first time on 30 tables; nothing was changed.

## Use 12: the formulas under paq8px, on the held-out tables of the first paper (written before the run, 30 December 2026)

The first paper lists as its first limitation that paq8px was never run on its tables, so that its gains hold relative to CM3 only.
`experiments/stronger.py` (SHA-256 `7e9ec143…`) takes the 133 held-out tables in which the search kept a formula, with the stored formulas and
nothing searched again, and gives each to paq8px at level 6 in two forms: the table as it is, and the stream of the formula experiment (the
formulas, then the table with the predicted cells replaced by ranks). Both are also given to paq8px with the number model of the second
paper, and to CM3 told the columns. The programs are those of use 7 (SHA-256 `55c75e9d…` and `2f9aa5c6…`) and the CM3 of use 10. Hints
cannot be tested this way: they need a mixer that is told which bytes are hints, and paq8px is not changed for that here.

*Changed before any archive was finished.* The first plan was the tables at the 2 MiB of the first paper. That run was started and stopped
after two hours, in which no table had finished and no size had been written or read: on this machine it would have taken days. The tables
are therefore cut to their first 256 KiB in whole lines (90 of the 133 are longer), and CM3 is run again on the same bytes, so that all six
archives of a table hold the same rows. The formulas stay those found on the 2 MiB.

*Known before the run.* Everything the first paper reports on these tables at 2 MiB: with CM3 told the columns the stream is 10.9% smaller
than the table in total (7,660,093 against 8,594,359 bytes) and the hints 12.1%; with xz and PPMd the sizes are on record too. On the 59
tables of use 6, CM3 is 3.5% larger than paq8px and the number model saves 11.1% in paq8px. paq8px has not read any of these 133 tables.
The program was tried on one development table (`openintro/mlbbat10`, 73 kB): 13,251 bytes as it is, 11,826 as a stream, 11,469 with the
number model, 11,053 with both; in CM3 14,002 and 12,306.

*Comparisons*, each with total size, geometric mean with a bootstrap interval, tables in which each is smaller, and a two-sided Wilcoxon
signed-rank test: the stream against the table in paq8px; the same with the number model in both; the number model against the stream.
*Expectations.* (i) In paq8px the stream is smaller than the table in total, by at least half of what it saves in CM3 on the same bytes.
(ii) With the number model in both, the stream still saves, but less than without it: the regression of the model finds the linear formulas
by itself. (iii) On these tables, chosen because a formula was found, the stream saves more in total than the number model alone. Results
go to `results/formulas/paq8px-held-out.jsonl`. The arms without the number model are run first; if time runs out before the others end,
that is said and expectations (ii) and (iii) stay open.

### What happened (written after the run)

All 798 archives decoded, in 29 hours of processor time for paq8px. The arms with the number model ended too. Partial results were read
during the run, the first time on 63 tables; nothing was changed.

Expectation (i) held. In paq8px the stream is 10.6% smaller than the table in total (2,636,911 against 2,948,846 bytes; 93 tables smaller,
40 larger), in CM3 on the same bytes 11.8%: nine tenths of the saving are left, where we had asked for half. The gain is in the 63 tables
with an exact formula (19.0%); in the 70 with estimates it is 2.4% and not significant per table (p = 0.19). On the tables as they are
paq8px is 8.8% smaller than CM3, in 132 of 133.

Expectation (ii) held in total and not per table. With the number model in both, the stream saves 3.5% (2,366,158 against 2,453,348), less
than without it, but 73 tables get larger and 60 smaller (p = 0.21). The exact formulas still save 7.5% (39 of 63 tables smaller); the
tables with estimates change by 0.4% in total and 49 of the 70 get larger.

Expectation (iii) failed. The number model alone makes the tables 16.8% smaller, all 133 of them, and is 7.0% smaller than the stream alone,
in 114 tables. On tables chosen because a formula was found, a regression that the mixer learns by itself is worth more than the formulas
given as ranks; what it does not replace is the exact formulas.

## Use 13: everyday tools on the second population, for scale (written before the run, 30 December 2026)

The second paper places its archives against xz alone. `experiments/landscape.py` (SHA-256 `48690717…`) adds four tools on the same first
256 KiB of the 59 tables of use 6, with the settings of `experiments/record.py`: zstd at level 19 with a long window, bzip2 at level 9,
brotli at quality 11, and PPMd of 7-Zip at order 16. Nothing is chosen from the result; it is a scale for the reader, and the fifth use of these
tables after the main run. *Expectations:* each of the four is larger in total than paq8px without the number model, and PPMd is the smallest of the
four. Results go to `results/numbers/openml-tools.jsonl`.

### What happened (written after the run)

All 236 archives decoded. Both expectations held: zstd 3,679,669 bytes, brotli 3,509,251, bzip2 3,430,963 and PPMd 3,340,410, against
3,571,636 for xz and 2,431,923 for paq8px.

## Use 14: cmix on the second population (written before the run, 30 December 2026)

Neither paper has an archive of cmix, and the first draft of the second paper gave memory as the reason: cmix 21 took 31 GB on the benchmark
for text. That is not the reason on small files. Built here from its source (`cmix-v21.tar.gz`, SHA-256 `c0ff50f2…`, with clang 23,
`-Ofast -march=native` and `-include cstdint`, which the compiler needs; binary `2d90e511…`), cmix coded and decoded the first 74,989 bytes
of one development table (`Lahman__FieldingOFsplit`) in ten minutes with 9 GB of memory: 6,781 bytes, against 6,313 for paq8px with the
number model at level 6. That one table is all we have seen of cmix on a table.

`experiments/cmix.py` (SHA-256 `61845244…`) codes and decodes the first 75,000 bytes of the 59 tables of use 6, the bytes of use 11, with
cmix 21 and no dictionary, one archive at a time. It is the sixth use of these tables after the main run, and nothing is chosen from the
result. The number model is not put into cmix. The 256 KiB of the main run would take more than a day on this machine, so the cut of use 11
is used, where each table already has four archives of paq8px.

*Expectations.* (i) In total cmix is smaller than paq8px at level 8 with its LSTM and without the number model, by less than 5%. (ii) paq8px
at level 6 with the number model is smaller than cmix in total and in at least 45 of the 59 tables. (iii) So is paq8px at level 8 with the
LSTM and the number model. Results go to `results/numbers/openml-cmix.jsonl`.

### What happened (written after the run)

All 59 archives decoded, in 2.9 hours. Expectation (i) failed: cmix needs 774,834 bytes, 0.9% more than paq8px at level 8 with its LSTM
(767,856), and is smaller in 6 of the 59 tables; against paq8px at level 6 (775,679) it is 0.1% smaller, in 22 tables. Expectations (ii) and
(iii) held: paq8px with the number model is 11.5% smaller than cmix at level 6 (685,910 bytes, 58 of 59 tables) and 11.6% smaller with the
LSTM (684,796, 59 of 59). In no table is cmix the smallest of the five archives. The first row was read ten minutes into the run, and the
count of rows with the last row (`nomao`, 2,204 bytes) when 33 tables were done; nothing was changed.

## Use 14, second part: cmix at 256 KiB (written before the run, 31 December 2026)

The first part chose 75 kB because 256 KiB "would take more than a day". That estimate came from a busy machine. With the machine idle,
cmix coded and decoded the first 256 KiB of one development table (`Lahman__FieldingOFsplit`) in under seven minutes with 12.4 GB of
memory, so the 59 tables need about six hours. The same script and program now code the first 256 KiB of each table, the bytes of the main
run (use 6), so that cmix stands in the main comparison. This is the seventh use of these tables after the main run; nothing is chosen
from the result. The result of the first part is known, so what follows is not a blind prediction.

*Expectations.* (i) paq8px with the number model (2,162,801 bytes in use 6) is at least 8% smaller than cmix in total, and smaller in at
least 50 of the 59 tables. (ii) cmix is within 2% of paq8px without the model (2,431,923 bytes) in total. Results go to
`results/numbers/openml-cmix-256k.jsonl`.

### What happened (written after the run)

All 59 archives decoded, in 5.3 hours. Both expectations held. cmix needs 2,409,779 bytes: paq8px with the number model (2,162,801) is
10.2% smaller, in 58 of the 59 tables, and at most 0.5% larger in the one where cmix is ahead (`kin8nm`); cmix is 0.9% smaller than paq8px
without the model, in 35 tables (p = 0.09). The count of rows was read twice during the run, and no size before the end.

## Use 15: the number model inside cmix (written before the run, 31 December 2026)

Use 14 left one thing unmeasured: what the number model adds to cmix. [`cmix/number-line.patch`](cmix/number-line.patch) (SHA-256
`075cca45…`) puts it there: the three headers of the model as they are (`numbers.hpp` `be600f82…`, `origins.hpp` `6f118a03…`, `cells.hpp`
`61909f0d…`), one model that gives the mixers the eleven predictions of the next bit, and two mixers, one in each of the first two layers,
that choose their weights by the place in the table. The program is cmix 21 with that patch, built as in [`cmix/README.md`](cmix/README.md)
(binary `910b6423…`; built twice, once from the published source and the patch file, with the same binary). With `CMIX_WITHOUT_NUMBERS` set
it wrote the archive of cmix 21, byte for byte, on 20,000 bytes of a development table.

*What was seen before.* Eight development tables of the 24, every third by name, cut to 75 kB: cmix 67,628 bytes, with the model 55,454
(18.0% smaller, all eight smaller). One variant was tried on the same eight, which also hands the mixture of the model to the later
layers; the rule, decided before its run but not written down then, was to keep it only if it saved more than 0.5%. It saved 0.2% (55,353) and was dropped. On the four
of these tables that have archives of paq8px at level 8 with its LSTM and the number model, those are smaller than the ones of cmix with
the model, and the model gains a little less in cmix. Nothing else was tried, and no table of the second population was read by the
changed program.

`experiments/cmix.py` (now SHA-256 `c58b5a32…`; the change gives it a second arm, named by `CMIX_NUMBERS`) codes and decodes the first
75,000 bytes of the 59 tables of use 6 and then their first 256 KiB, the bytes of the two parts of use 14, one archive at a time. Both
sizes are run whatever the first shows. It is the eighth use of these tables after the main run.

*Expectations.* They are not blind: the gain of the model in paq8px on these tables, the sizes of cmix without the model and the eight
development tables are known. (i) *Primary.* At 256 KiB cmix with the model is at least 8% smaller in total than cmix (2,409,779 bytes), and smaller
in at least 50 of the 59 tables; the same at 75 kB (774,834 bytes). (ii) In points of the total, the model gains less in cmix than in
paq8px at both sizes (11.1% at 256 KiB, 11.6% at 75 kB at level 6). (iii) cmix with the model and paq8px with the model (2,162,801 bytes
at 256 KiB; 684,796 at 75 kB with the LSTM) are within 3% of each other in total at both sizes; we do not predict which is smaller.
Results go to `results/numbers/openml-cmix-numbers.jsonl` and `results/numbers/openml-cmix-numbers-256k.jsonl`.

### What happened (written after the run)

All 118 archives decoded, in 1.8 hours at 75 kB and 8.3 at 256 KiB, on a machine busier than during use 14, so the hours do not compare
the two programs. All three expectations held. (i) With the model cmix needs 2,174,629
bytes at 256 KiB, 9.8% less than without, and 693,062 at 75 kB, 10.6% less; every one of the 59 tables is smaller at both sizes. (ii) The
gain is below that in paq8px at both sizes (11.1% and 11.6%). (iii) cmix with the model is 0.6% larger than paq8px with the model at
256 KiB (smaller in 9 tables) and 1.2% larger than paq8px with its LSTM and the model at 75 kB (smaller in none). The results at 75 kB
were computed while the part at 256 KiB ran, and the count of rows was read four times; nothing was changed.


## Use 16: Virtual, a format that uses relations between columns (written before the run, 31 December 2026)

Both papers name the relational compressors as missing. Of the three, Corra has no public code that we found, Squish has public code
that we have not tried, and Virtual is a public package (`virtual-parquet` 0.2.2) that reads a CSV file by
itself. `experiments/virtual.py` (SHA-256 `4d5e8e04…`) gives it the first 256 KiB of the 59 tables of use 6 and records the two Parquet
files it writes through the same steps, one plain and one with the functions it found: with snappy as it writes them, and written again
by us with zstd at level 19; for the file with functions, before and after Virtual adds the functions and the schema that it needs to read
the file back. The table read back is compared with the plain one, value by value. These files hold typed columns and not the text of the
CSV, so they are set beside each other and not beside our archives as equals. It is the ninth use of these tables after the main run;
nothing is chosen from the result.

*What was seen before.* The 24 development tables at 75 kB, three times while the script was written: Virtual failed on one; on the 23
others the columns with functions are 3.6% smaller than the plain ones (535,391 against 555,653 bytes with snappy, 3.7% with zstd), the
file as Virtual writes it is 24% larger because of the functions and the schema it stores, and two tables come back with numbers that
differ in the last places (by 2e-9 and 7e-15).

*Expectations.* (i) Without what Virtual stores to read the file back, its files with functions are smaller than its plain files in
total by less than 6%, with snappy and with zstd. (ii) As Virtual writes them, they are larger in total than the plain ones. (iii) With
zstd and without that overhead they are still larger in total than our columnar file (2,963,419 bytes). (iv) At least one table does not
come back with the same numbers. Results go to `results/numbers/openml-virtual.jsonl`.

*Changed after a first run that does not count.* The 59 files have no line of names, which we had not checked: Virtual took the first row
of each for the names, failed on ten tables whose first row has a negative number or a quote, and misread the rest. We saw the totals of
that run (49 tables, columns with functions 3.2% smaller than plain). The script now puts a line of names in front where the reader that
Virtual uses finds none (SHA-256 now `5420274f…`, after one more run that failed on every table for a wrong call of ours and wrote no size); nothing else is changed, and the expectations stand. The records of the first run
are not kept in `results/`.

### What happened (written after the run)

Virtual read 56 of the 59 tables; on three its reader stopped at a single quote, and on three others its reader took the first row for
names, so our script added none and those are measured without that row. All four expectations held. (i) On the 56 tables its columns with
functions need 6,088,450 bytes against 6,430,645 plain, 5.3% less, and 5.0% less when both are written again with zstd (5,254,034 against
5,528,483); it found 181 functions in 31 tables. (ii) As Virtual writes it, the file is 3.7% larger than the plain one (6,667,190).
(iii) Our columnar file needs 2,809,865 bytes for the same 56 tables; a Parquet file carries footers and statistics that ours does not, so
this says little about Virtual. (iv) In 23 tables the numbers read back are not the same: in 16 by
less than 1e-8, in 7 by more, up to 288. We looked closer at two of those (`fifa`, `pc3`), also with nothing but the two documented calls
(`to_format`, `from_format`) and against the values that pandas reads from the CSV: a column that Virtual had stored as a function of
other columns came back wrong in most rows. This is virtual-parquet 0.2.2 as pip installed it on 31 December 2026, with DuckDB 2.0.1,
pandas 3.1.2 and pyarrow 27.0.0, on files to which we had added a line of names; with other versions it may not happen.

## Use 17: Squish on forest cover without loss (written before the run, 31 December 2026)

Squish is the one relational compressor with public code that we had not run. Its source (`db_compress`, the archive of the master branch
as GitHub gave it on 31 December 2026, SHA-256 `374518dd…`) built here with its own makefiles and g++ 16.2.1, and its example program
`sample` runs without network in a folder of its own. The source comes with forest cover (`examples/covtype.data`, whose first
25,165,824 bytes are the file of use 9, byte for byte) and with a description of its 55 columns (`examples/covtype.config`), in which six
of the ten measured columns have a tolerance above 0 and the first line asks for the rows to be sorted by the first column.
`experiments/squish.py` (SHA-256 `924889ab…`) gives Squish the whole lines within the first 24 MiB of that file, with every tolerance
set to 0, in three arms: the columns as that description gives them with its `SORT` line (`shipped`), the same without that line
(`shipped, unsorted`), and every column as `INTEGER` with no `SORT` line (`whole numbers`). It is the second use of this file with the
number model in view, after use 9; nothing is chosen from the result.

*What was seen before.* Only a made-up table of four columns and the 24 development tables at 75 kB, with a script of ours that is not
in the repository. Squish reads cells between commas and knows no quotes; 20 of the 24 tables are plain enough for that. With the columns of whole numbers given as
`INTEGER` at tolerance 0 and every other column as `STRING`, Squish gave back every row of all 20, in the order of the file in 4 tables and
in another order in 16: it puts the rows into blocks by the first bits of their code, so the order of the rows is not kept, with or
without a `SORT` line. With the columns of whole numbers from 0 to 255 given as `ENUM` instead, which we tried on three tables, one
(`wooldridge__recid`) came back with a wrong value in 6 of its 1,308 rows, in a column of 82 values. Its type `DOUBLE` writes numbers
back with six decimals, so decimals can go through without loss as `STRING` only, and for text Squish has a simple model: the 20 tables
take 613,518 bytes in that way, against 235,020 with xz. That is why the 59 tables of use 6, which are mostly decimals, are not given to
Squish, and forest cover, which holds whole numbers only, is.

*What is compared.* The output is compared with the input as a bag of rows. For the arms that give back every row, the size of the
archive is reported beside the archives of use 9, which keep the order, in two ways: as it is, and with the cost of an arbitrary order
added, log2(n!/∏m!) bits for n rows where m counts how often each distinct row occurs. The second is the most the order can cost, so
the two bracket what Squish would need to keep the file. It is one table and enters no statistic.

*Expectations.* (i) The arm `whole numbers` gives back every row; no arm gives them back in the order of the file. (ii) At least one of
the two `shipped` arms does not give back every row. (iii) The smallest archive that holds every row is larger than paq8px with the
number model (827,340 bytes) before anything is added for the order. If (iii) fails against any of our four archives of use 9, we will
also run CM3 with the number model on the rows sorted as text, to compare like with like, and say so here. Results go to
`results/numbers/forest-squish.jsonl`.

### What happened (written after the run)

Squish read the 194,609 whole rows within the first 24 MiB (25,165,792 bytes). Expectation (i) held: with every column as a whole number
it gave back every row, and no arm gave the rows back in the order of the file. Expectation (ii) failed: both arms with the columns as its
own description gives them also gave back every row, so the wrong values seen with `ENUM` on a development table did not occur here.
Expectation (iii) held, and by more than it asks: the smallest archive, the description of Squish without its `SORT` line, is 1,888,110
bytes (1,915,810 with that line, 2,168,828 with every column as a whole number). That is 2.3 times paq8px with the number model
(827,340), 1.5 times paq8px without it (1,229,694), 1.7 times CM3 told the columns (1,126,897) and 2.8 times CM3 with the model and the
two hints (665,699), before anything is added for the order of the rows; an arbitrary order of these rows would cost 3,138,571 bits,
392,322 bytes more. So the run on sorted rows that we had kept in reserve was not needed. One arm took about a minute to code and decode.

This does not rank Squish. It was built for rows in any order and for a tolerance; forest cover is not shuffled, its neighbouring rows
are alike, and every archive of use 9 comes from a program that reads the rows in order and uses the row above. It is one table, at
tolerance 0, with the description that comes with Squish and no tuning of ours.

*Corra, looked for on the same day.* The article (arXiv 2403.17229, second version) names no place for its code, only one for a data
set; the group on GitHub that publishes Virtual has 29 public repositories and none of them is Corra; a search of GitHub for the title of
the article finds no repository. So "no public code that we found" stands, and means these three places.

## Use 18: the records read again by family, and the whole population of the first paper (written before anything was computed, 1 January 2027)

A review of both papers before publication asked four things of the records that exist: tables that come from one source are not
independent and the intervals ignore that; a difference that a test does not find is reported in places as "level" or "the same"; the
saving of the formulas is stated over the tables where a formula was found and not over all tables that were searched; and the most
influential tables are named in one place only. This entry fixes how they are answered. No archive of a comparison is made again; every
number below comes from records that were already in `results/`, and everything computed here is *post hoc* and is called so in the text.

*Families, fixed here.* In the second population (use 6) two groups of tables share a source: the five tables of software metrics of
NASA projects (`jm1`, `kc1`, `pc1`, `pc3`, `pc4`) and the three tables that describe the same 2,000 handwritten digits (`mfeat-fourier`,
`mfeat-karhunen`, `mfeat-zernike`). Every other table is a family of its own: 53 families for 59 tables. We did not look for further
groups after seeing any number of this entry. In the first population a family is the R package that a table comes from (the part of its
name before the slash).

*What is computed, for every comparison of the lists below.* (a) The change in total bytes and in the geometric mean, with a 95%
interval from 10,000 resamples of *families* with replacement (all tables of a drawn family enter together; seed 1), beside the interval
over tables that the papers print. (b) The median, the two quartiles and the standard deviation of the change per table. (c) A two-sided
Wilcoxon signed-rank test on one value per family, the mean log ratio of its tables. (d) The same change with each family left out in
turn: the smallest and the largest value and the family that moves it most, and the change without the one, three and five tables that
contribute most bytes to it. (e) Holm's correction over all p-values that a paper prints from its population, with the number of them.

*Comparisons, second paper.* At 256 KiB: paq8px with the model against paq8px (the primary comparison of use 6); its two parts (values,
origins); CM3 with the model against CM3; formulas on top of the model; cmix with the model against cmix; paq8px with the model against
cmix; cmix against paq8px; paq8px with the model against the columnar file. At 75 kB: the model with the LSTM, and cmix against paq8px at
level 6. On the long tables: the gain at 2 MiB minus the gain at 256 KiB, per table.

*Comparisons, first paper.* On the held-out tables with a formula, at 2 MiB: ranks against the table, both hints against the table, both
hints against ranks (in CM3); ranks against the table in paq8px. On the full-length tables: hints against ranks.

*Statements of equality.* Where a paper says that two things are level, the same, or that a gain does not change, the statement is kept
only if the 90% interval of (a) for the ratio of the geometric means lies inside 0.99 to 1.01 (for a difference of two gains: inside
−1 to +1 percentage points). Otherwise the text gives the interval and says that no difference was found, not that there is none. The
margin of one percent is chosen now, with all these results known; it is the figure the text had used ("within one percent of each
other").

*The whole population of the first paper.* The search kept a formula in 133 of the 191 held-out tables, and the savings under CM3 are
stated for those 133. For the other 58 the archive with formulas is the archive without, so their saving is 0 by construction; what is
missing is their size, to state the saving over all 191. `experiments/whole_population.py` codes each of the 58 once with CM3 told the
columns, as the table alone and in the container of the hints without hints, decodes both and compares them with the table. Results go
to `results/formulas/cm3-held-out-none.jsonl`. Nothing is compared on these tables and no expectation is at stake: the saving over 191
tables can only be smaller than over 133, by the share of bytes that the 58 hold.

### What happened (written afterwards)

Everything was computed from the records, by [`paper/robust.py`](paper/robust.py) and the two analysis scripts, and nothing was changed after a
number was seen except what is listed here.

*Second paper.* With 53 sources for 59 tables the primary comparison is unchanged in substance: total −11.1% with an interval of
[−15.3, −7.6] over sources, all 53 sources smaller, and the total without
the one, three and five tables that save most bytes −9.9%, −9.1% and −8.5%. Two results are weaker than the papers had said. Origins:
11 of 53 sources gain and the test by source gives p = 0.08. The formula search on top of the model: p = 0.13 by source. The analysis
makes 83 tests; 67 are below 0.05 and 59 remain so under Holm's correction. The eight that do not are named in the paper. Three
statements of equality failed the rule above and were reworded: cmix against paq8px at 75 kB (90% interval of the ratio of geometric
means [−0.12, +1.50]%) and at 256 KiB ([−1.17, +1.08]%), and the gain of CM3 at 2 MiB against 256 KiB ([−1.1, +0.8] points). One
passed: the gain of paq8px at 2 MiB against 256 KiB ([−1.0, +0.2] points). Added while doing this, and not listed above: a count of
the tables in which each of the fourteen programs has the smallest archive, with a rule for ties (where the formula search keeps
nothing, its arm is the arm without it and the table counts for that one), because the text had called two different programs
"the smallest"; and a table of every archive of the 59 tables for the appendix.

*First paper.* The 58 tables were coded once, without errors, and decoded. Over all 191 held-out tables ranks save 8.0% and both
hints 8.9% (10.9% and 12.1% over the 133); the 58 hold 26% of the bytes. By package (37 packages): ranks [−16.9, −5.4], hints
[−18.0, −6.9], hints against ranks −1.4% in total [−2.2, −0.7] and +0.1% in the geometric mean with a 90% interval of [−0.6, +0.9],
inside the margin; on the development tables [−0.2, +2.1], not inside it. The section title that said "level" was changed and the
text gives both intervals. The analysis makes 29 tests; 20 are below 0.05 and 14 remain so. The test fixed before use 5 remains.
Added while doing this, and not listed above: how the change under xz, by which formulas are accepted, compares with the change under
CM3 on the same tables (rank correlation 0.81; the CM3 archive grows in 31 of 133 tables with ranks), and the time of the search over
all held-out tables (5.0 hours, 136 seconds per megabyte).

*Checks of the model, same day.* The review also asked whether the equation of the second paper holds in the code.
[`tests/number_values.cpp`](tests/number_values.cpp) multiplies the character probabilities of the model along the text of a value and
compares the product with the mass the model gives to the value. They agree to rounding for padded columns and whole numbers. In a
trimmed column a cell with a zero inside its decimals loses up to 0.17 bits: the end of the cell after such a zero keeps the mass of
the shorter value. **This flaw was left in the model**, because every archive in `results/` was made with it; it is stated in the
paper. The weights of the origins do not keep the mass they replace (between 0.78 and 2.4 times, median 1.00), which the paper now
says. [`tests/test_entropy.py`](tests/test_entropy.py) derives the ten entropies of the synthetic columns a second time: all agree to
0.002 bits. The value 25 bits for a 32-bit float is right for the column it is printed for (floats drawn uniformly from [0, 1)); the
general sentence "a 32-bit float holds 25 bits" in the paper and the README was wrong and is corrected.

## Use 19: tables from outside every collection used so far (written before any of them was opened, 1 January 2027)

Every table the number model has met comes from three places: Rdatasets, two suites of OpenML, and two files of the UCI repository. The
review asked for a test on data that had no part in any of that: other publishers, other fields, longer files, other places in a file
than its start, rows in another order, and other ways to write a number. This entry fixes that test. It is a new experiment and stands
apart from everything before it; nothing in the papers is replaced by it.

*Candidates, fixed here.* Sixteen files from sixteen publishers, in five fields, chosen by what they are and not by what is in them.
Before this entry was written we asked the servers only whether each address answers and how long the file is; no file was downloaded or
opened, and none of them occurs anywhere in this project (searched by name in the repository and in the laboratory folders).

| Name | Field | Publisher and content |
|---|---|---|
| `ecb-rates` | finance | European Central Bank, euro reference rates since 1999 |
| `binance-trades` | finance | Binance, every BTC/USDT trade of 15 January 2024 |
| `treasury-yields` | finance | US Treasury, daily yield curve, all years |
| `hyg-stars` | science | HYG star catalogue 4.1 |
| `usgs-earthquakes` | science | US Geological Survey, earthquakes of January 2024 from magnitude 1 |
| `cern-dimuon` | science | CERN Open Data, 100,000 dimuon events of CMS |
| `noaa-co2` | science | NOAA, daily CO2 at Mauna Loa |
| `intel-lab` | sensors | Intel Berkeley Research Lab, readings of 54 sensors |
| `air-quality` | sensors | UCI, Air Quality (decimal commas, semicolons) |
| `appliances` | sensors | UCI, Appliances Energy Prediction |
| `census-counties` | administration | US Census Bureau, county population estimates 2020 to 2023 |
| `eurostat-population` | administration | Eurostat, population on 1 January by age and sex (`demo_pjan`) |
| `owid-covid` | administration | Our World in Data, COVID-19 compact table |
| `higgs` | exports | UCI, HIGGS (numbers with exponents) |
| `year-prediction` | exports | UCI, YearPredictionMSD |
| `miniboone` | exports | UCI, MiniBooNE particle identification |

The addresses are in `experiments/external.py`. None of the sixteen is in OpenML-CC18, OpenML-CTR23 or Rdatasets under its name; the UCI
repository was used before for two other files (forest cover and household electricity).

*As found.* A file is used as it was published: no line dropped, no header removed, no number written differently. Only a zip or gzip
container is taken off (from a zip with several files, the largest, or the one named in the script). A file longer than 100 MiB is cut
to its first 100 MiB in whole lines; of `higgs` and `year-prediction`, whose containers are too large to fetch whole, only that much
is downloaded.

*Exclusion, fixed here.* A candidate is left out, and listed as left out with the reason, if its download fails twice, if it is not
text in lines, if it has fewer than 500 lines or less than 256 KiB, or if the eleventh line has fewer than three cells with a digit in
them. Nothing else excludes a table, and no table is added.

*Programs.* `xz -9e`; CM3 told the columns, without and with the number model; paq8px v217 at level 6 without and with it. The
programs are those of use 7 (SHA-256 `55c75e9d…` and `2f9aa5c6…` for paq8px, `8e4c9697…` for CM3); `cm3/`, `tabhints/`,
`experiments/numbers.py`, `experiments/external.py` and `experiments/frozen/summary_external.py` are fixed by the hashes in
[`experiments/frozen/external.sha256`](experiments/frozen/external.sha256), written before the download. cmix is not run: at a
quarter of an hour and 12 GB for 256 KiB it does not fit beside the rest.

*Four stages.* (1) `first`: the first 256 KiB of every table, all five programs: this is the cut of use 6, and the **primary
comparison** is paq8px with the model against paq8px on it. (2) `places`: the middle 256 KiB and the last 256 KiB of every table of
at least 1 MiB, and the lines of the first 256 KiB in another order (the first line in its place, the rest shuffled with a fixed
seed), all five programs. (3) `large`: the first 16 MiB of every table of at least 16 MiB, CM3 without and with the model and xz;
paq8px would need about three hours for each archive. (4) `long`: the first 2 MiB of every table of at least 2 MiB, all five
programs. Stage 4 is run last and only if the machine is free for it; if it is not run, or not for every table, it is reported as
pending and no number of it is used. Every table of a stage that was run is reported, also when the archive gets larger or a program
fails.

*Expectations.* Three of the sixteen write numbers in a way the model does not read: `higgs` and `miniboone` with exponents,
`air-quality` with decimal commas. (i) Primary: on the first 256 KiB, paq8px with the model is smaller than paq8px in total over all
eligible tables, and smaller in at least three quarters of those that are not among the three. We state no expectation about the size
of the saving: the 11.1% of use 6 come from suites made for machine learning. (ii) On each of the three, the model changes the archive
of paq8px by less than 1% in either direction. (iii) With the lines shuffled the model still saves in total, and less than in the
order of the file. (iv) At the middle and at the end of the files the model saves in total, as at the start; we do not say where it
saves more. (v) At 16 MiB, CM3 with the model is smaller than CM3 without in total. A failed expectation is reported as failed.

*What is reported.* The summary of `experiments/frozen/summary_external.py`: for every place the totals, the geometric means with
their intervals, the tables that get smaller and larger, the worst table, the signed-rank test, and every table by name. Each table
has its own publisher, so tables are resampled one by one. Results go to `results/external/`, with the manifest of the downloads
(sizes, SHA-256, what was taken from each container, and why a candidate was left out).

### What happened (written after the run)

*Download.* All sixteen files were fetched on 1 January 2027, after the hashes were written at 19:27 and before the run began at 19:31; addresses, sizes and SHA-256 are in
[`results/external/manifest.json`](results/external/manifest.json). One address of the list was replaced before this entry was written
(Our World in Data had moved the file). `noaa-co2` was left out by the rule: its eleventh line is a comment and has no cell with a
digit. Fifteen tables remained, 689 MB.

*Run.* All four stages were run once, from 19:31 to 23:09, with three and then four processes: 351 archives, none failed, every one
decoded to its input. The summary is [`results/external/summary.json`](results/external/summary.json), written by the frozen script.

*Two departures from "fixed and untouched".* (1) `sha256sum -c experiments/frozen/external.sha256` passes for every file except the
`Makefile`. Two lines of it were changed while the run was going, to make `paper/robust.py` a prerequisite of the generated files of
the papers, and after the run its list of tests gained one name (`verify`). They do not concern the build of the mixer, which was not rebuilt: `build/cm3` has the SHA-256 `8e4c9697…` named above
and the date of 30 December. (2) The stages were read as each ended and not all at the end: `first` at about 19:55, `places` at
20:35, `large` at 22:10, `long` at 23:09. No program, rule or script of this entry was changed after any of them was read; the
analysis script of the paper, which formats what the frozen summary computes, was written while the first stage was known.

*Primary comparison and expectations.*

| | Result | |
|---|---|---|
| (i) first 256 KiB, paq8px with the model / paq8px | −9.5% in total (640,066 to 579,489 bytes), geometric mean −14.0% [−23.1, −6.5], 14 of 15 smaller, none larger, p = 0.001; of the 12 tables whose numbers the model reads, 12 smaller | **held** |
| (ii) the three tables named as unread change by less than 1% | `higgs` 0.0%, `miniboone` 0.0%, `air-quality` −7.9% | **failed** |
| (iii) lines shuffled: still a saving, and a smaller one | −8.6%, 14 of 15 smaller; smaller gain than in file order in 10 tables, larger in 4 (p = 0.16) | **held** |
| (iv) middle and last 256 KiB: a saving | −7.8% (12 of 13, one larger by less than 0.05%) and −9.2% (12 of 13, none larger) | **held** |
| (v) 16 MiB, CM3 with the model / CM3 | −9.7% in total (17,473,064 to 15,783,547 bytes), 6 of 7 smaller, `higgs` +0.1% | **held** |

Stage `long`, the first 2 MiB of the ten tables of that length, for which no expectation was written: paq8px with the model −6.6%,
9 of 10 smaller and none larger; the gain is smaller than on the first 256 KiB in 6 tables and larger in 3 (p = 0.36). CM3 on the
first 256 KiB: −12.6%, 14 of 15.

*Why (ii) failed.* The expectation was written without seeing the file, from the description "decimal commas". In its first 256 KiB
26,105 of 53,397 cells are whole numbers, which the model reads; 14,728 have a decimal comma and are text to it. The statement in
the paper is about cells, not tables.

*A check made afterwards, not part of the run.* `miniboone`, all of whose cells have exponents, does not change in paq8px and gets
2.6% smaller in CM3 on the first 256 KiB (4.1% at 16 MiB). Coding that cut with the four arms of CM3 gives 48,452 bytes for CM3,
47,174 with the reader of cells alone, and 47,184 with the number model as well: the gain is the reader of cells, which the arm of
CM3 includes and which here finds the spaces between the cells; the number model adds ten bytes.

*A check added afterwards.* `experiments/external.py fetch` records the SHA-256 of what it downloads and does not compare it with
an earlier record. `experiments/verify_external.py`, which is not among the frozen files, compares a download with the manifest of
this run: the tables, and the downloaded files wherever the manifest has their hash (14 of the 16; the two read as streams have
none). It fails when a hash differs and when one that the manifest has cannot be compared; `tests/test_verify.py` holds it to
that. On the files that were measured it finds no difference.

*A second figure computed afterwards.* Leaving one table out of the first stage moves the total saving in paq8px between 7.7% and
10.5%; `census-counties` holds 29% of the bytes saved. The frozen summary does not compute this; `paper/analysis_numbers.py` does,
from the same records.

## Use 20: time and memory, measured apart (written before the run, 1 January 2027)

The times in the papers are sums of coding and decoding from runs that shared the machine. `experiments/timing.py` measures them
apart on three of the 59 tables of use 6, taken by a rule that does not look at results: the first, the twenty-first and the
forty-first in the order of their names (`GesturePhaseSegmentationProcessed-4538`, `health_insurance-44993`, `phoneme-1489`), their
first 256 KiB. For CM3 and for paq8px at level 6, without and with the number model, the compressor and the decompressor are each
run three times, one process at a time, bound to one performance core of the machine. Recorded: seconds on the clock, seconds of
processor time, and the largest resident memory of the process, as the kernel reports them. The machine is a laptop (Intel Core
Ultra 7 165U, 2 performance and 10 efficiency cores, 30 GB) that is not free of other work: while this runs, the runs of uses 18 and
19 are kept to the efficiency cores. So the numbers say what the model costs beside the mixer on one machine, and are not a benchmark.
Results go to `results/numbers/timing.jsonl`. Nothing is compared with an expectation.

### What happened (written after the run)

The run was made once, without errors: 4 programs, 3 tables, 3 repeats, 72 processes, every decoded file equal to its input and
every archive of an arm the same size in all three repeats. Processor seconds per megabyte, coding and decoding: CM3 10.9 and 11.1, with
the model 16.8 and 16.9; paq8px 121.5 and 123.3, with the model 137.6 and 136.1. Largest resident memory: 529, 539, 777 and 808 MiB.
The three repeats of an arm differ by at most 18% in processor time. The load of the machine was between 4.2 and
5.4 during the run, from the runs of use 19 on the other cores.
