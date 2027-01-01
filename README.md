# Lossless compression of tables: formulas and numbers

Two studies of what a strong compressor misses in tables of numbers. Both add knowledge to a context mixer and leave the data as they are.

| | Question | Paper |
|---|---|---|
| **Formulas** | Many columns were computed from others. Can a program find the formulas, and how should it use them? | [paper/main.pdf](paper/main.pdf) |
| **Numbers** | A mixer reads `19.99` as five characters. What if it predicts the value, and recognises where long decimals come from? | [paper/numbers.pdf](paper/numbers.pdf) |

<img alt="Cost of each character of three long decimals. After the first digits the number model makes the rest free, while the mixer alone pays for every digit of floats and logarithms." src="paper/generated/line-digits.svg" width="640">

*What each character costs. A 32-bit float drawn uniformly from [0, 1) holds 25 bits, however many digits it is printed with: after eight digits the number model knows the rest.*

## Findings: numbers

The model turns a prediction of the value into probabilities for the next character, and stores nothing. It is the same code in our mixer CM3 and in
[paq8px](https://github.com/hxim/paq8px), a much stronger mixer that we did not write.

1. **It makes a strong mixer better on tables it has not seen.** One test, fixed in advance, on the 59 tables of two public benchmark suites (OpenML CC18 and CTR23, first 256 KiB), all archives decoded:

   | | Total | Mean | Smaller in | Worst table | Wilcoxon |
   |---|---:|---:|---:|---:|---:|
   | paq8px v217 + number model, against paq8px | −11.1% | −12.2% | 59 of 59 | −0.4% | p = 2 × 10⁻¹¹ |
   | CM3 + number model, against CM3 | −12.1% | −13.7% | 59 of 59 | −0.9% | p = 2 × 10⁻¹¹ |

   The 59 tables come from 53 sources (five are software metrics of NASA projects, three describe the same handwritten digits). Counted by source, the interval of the total is −15.3% to −7.6%, and all 53 sources get smaller; the median table gains 9.1% and the quartiles are 3.7% and 16.8%. Without the five tables that save most bytes the total is still −8.5%.
   The 18 of these tables that are longer than 2 MiB gain 6.2% at 2 MiB (18 of 18) and 5.6% at 256 KiB; per table the two gains differ by −0.4 points, with a 90% interval of −1.0 to +0.2. This second look was written down before it was run, the interval was added later.
   On two tables of 24 MiB, one archive each, the model saves 6.9% (household electricity) and 32.7% (forest cover) in paq8px. On the first 256 KiB of the 133 tables that the first study held out (same collection as the design tables, but never read for the design, and chosen because a formula was found), it saves 16.8%, in 133 of 133.
   On the 24 tables used for the design the gain in paq8px was 16.3%.
   **On files from elsewhere it holds again.** Sixteen files from sixteen publishers in five fields (exchange rates and trades, a star catalogue, earthquakes, particle collisions, sensors, population and health statistics, exports for machine learning) were fixed, with rules, expectations and hashes of the code, before any was opened; fifteen are eligible and are used as published. On their first 256 KiB paq8px with the model is 9.5% smaller in total, 14 of 15 tables get smaller and none larger (p = 0.001). At the middle and the end of the files it saves 7.8% and 9.2%, with the lines shuffled 8.6%, on the first 2 MiB of the ten long ones 6.6%; CM3 with the model saves 9.7% on the first 16 MiB of seven. Four of five expectations held. The one that failed: a file with decimal commas, which we expected not to change, gains 7.9%, because two thirds of its numeric cells are whole numbers. The gains range from nothing (two files written with exponents) to 54%.
2. **The neural network of paq8px does not find it by itself.** On the first 75 kB of the same 59 tables, paq8px at level 8 with its LSTM is 1.0% smaller than at level 6. The number model saves 10.8% on top of the LSTM, in 59 of 59 tables, and 11.6% without it. cmix 21, which has no number model, is within about one percent of paq8px on those bytes (0.9% larger than paq8px with its LSTM, where we had expected it to be smaller; we do not call the two equal, the interval of their ratio does not lie inside one percent); paq8px with the number model is 11.5% smaller than cmix, in 58 of 59 tables. On the first 256 KiB cmix is 0.9% smaller than paq8px, and paq8px with the number model 10.2% smaller than cmix, in 58 of 59. Put into cmix as well, the model saves 9.8% there (10.6% at 75 kB), in 59 of 59 tables at both sizes; cmix with the model ends 0.6% above paq8px with the model.
3. **It reaches the entropy where the entropy is known.** A 32-bit float drawn uniformly from [0, 1) holds 25 bits (not 32, and not the 50 bits of its 15 printed digits; a float from another source holds another amount). paq8px spends 50.4 bits on it and 25.1 with the model; on ten synthetic columns the archives
   stay within 1.6% of the entropy of the source.
4. **Most of the gain is the plain number line, and most of that is relations between numbers.** In paq8px the number line saves 9.0% by itself. Recognising the origin of long decimals (floats, fractions, logarithms, roots) adds 2.3% in total, from a few tables: one shrinks by 43%, most do not change, and 15 grow by up to 0.1% (in CM3: 21, by up to 1%).
   No single predictor is needed: leaving one out costs at most 0.73%. But with the cell above as its only predictor the model keeps 36% of its saving, where we had expected more than half, and without the two regressions and the nearest row the archives are 6.2% larger (in CM3, 59 tables).
5. **Formulas still help a little, and "smallest" has three answers.** On the same tables formula hints alone save 6.4%, and 2.5% on top of the number model (by source p = 0.13, so this is an observed difference and not an established one). Of the fourteen programs we ran on the 59 tables, CM3 with the model and the formula search has the smallest total, 2,156,355 bytes, 0.3% below paq8px with the model (2,162,801); cmix with the model has 2,174,629 and CM3 with the model alone 2,212,107. Among programs that need no formula search paq8px with the model has the smallest total, and it has the smallest archive in the most tables (39; CM3 with model and formulas 10, cmix with the model 9, CM3 with the model 1). We do not rank the first three. On forest cover at 24 MiB the two together reach 665,699 bytes in CM3, 20% below the model alone.
6. **It is not what a format for numbers would have given anyway.** A columnar file that stores each column as text, whole numbers or floats, whichever is smallest, with pcodec for the numbers, is 17.0% smaller than `xz -9e` on the same 59 tables.
   paq8px is 17.9% smaller than that file, and paq8px with the number model 27.0% smaller, in 59 of 59 tables (rules written before the run). At 2 MiB, on the 18 long tables: 21.6% smaller, in 18 of 18.


## Findings: formulas

All sizes are real archives, decoded and compared with the input. The baseline is CM3, already told the columns, without the number model, except in finding 2.

1. **Formulas can be found automatically.** On 191 held-out tables the search keeps at least one formula in 133. Most of the gain comes from
   columns that are exact functions of others. Over all 191 tables, with the 58 without a formula coded as they are, ranks make the CM3 archives 8.0% smaller and hints 8.9%; on the 133 alone, 10.9% and 12.1%. The median table gains 2.5% (ranks) or 3.8% (hints). Formulas are accepted by what they do to an xz archive: under CM3 the archive grows in 31 of the 133 tables with ranks and in 22 with hints.
2. **A stronger mixer needs them as much, until it has a model of numbers; then it needs the exact ones.** paq8px, which we did not write, is 8.8% smaller than CM3 on the first 256 KiB of the 133 tables with a formula. Given the same tables with ranks in place of the predicted cells, it saves a further 10.6%, against 11.8% for CM3 on the same bytes (comparison written before the run). The gain is in the exact formulas: 19.0% on 63 tables, 2.4% on the 70 with estimates only.
   With the number model of the second study inside paq8px the picture changes: the model alone saves 16.8%, in all 133 tables, and is ahead of the ranks alone, which we had not expected. On top of it the ranks add 3.5%, all of it from exact formulas (7.5% on those 63 tables); with estimates only, 49 of 70 tables get larger.
3. **How a formula is used matters on the larger tables.** The usual way replaces a cell by its distance from the prediction (a *rank*). We keep the cell and
   give the prediction to the compressor as a *hint*, which the decoder can compute too.

   | Held-out tables with a formula | Ranks | Hints | Hints smaller in | Wilcoxon |
   |---|---:|---:|---:|---:|
   | all 133, first 2 MiB | −10.9% | −12.1% | 76 | p = 0.15 |
   | the 20 longer than 2 MiB, up to 24 MiB | −10.3% | −14.7% | 16 | p = 0.001 |
   | the same 20, first 2 MiB (added afterwards) | −10.6% | −12.7% | 16 | p = 0.005 |

   The second comparison was fixed before the run. On the first line the test does not separate the two, which is not the same as equal: counted by package, the typical table differs by +0.1% with a 90% interval of −0.6% to +0.9% on the held-out part (−0.2% to +2.1% on the development part). The third line shows that these tables favour hints already when cut, so the runs do not show that length is the cause. One table (`flights`) weighs a lot in its total: without it, −7.8% and −9.9%.
4. **Where no formula made the data, searching returns coincidences.** They save about as many bits as it takes to name them. The hardest target we tried is the smallest archive of Wikipedia text on the benchmark list (cmix-max-flex 1.2, 87.9 MB), read as bytes: no tool we have makes its weights or its coded text smaller, and in all 343,240 windows of 2048 bits the best of five families of rules saves at most 2.3 bits after it is named, against 1.7 on random bytes. The three entries below it (eternal-sunshine 1.0, cmix-harbor 1.0, cmix-ma77e F3b), read whole two days later, give the same: every tool makes each archive longer, the only bytes that paq8px takes are from the programs at the front and their container (about 200 bytes; from eternal-sunshine 10,995 at the front, where its Python sources and decoder are, and 33 at the end, in a ZIP directory), and in 1,034,591 windows the best rule saves 2.6 bits, apart from 26.6 bits in the directory of a ZIP file. Each published file read as one number of up to 710 million bits and written as a power plus a remainder costs 54 to 65 bits more than the number.

What failed, including every attempt to find formulas in text or in already compressed files, is in [NEGATIVE-RESULTS.md](NEGATIVE-RESULTS.md).

## Use

Linux, Python 3.10 or later with NumPy, and a C++20 compiler (GCC 11 or later).

```sh
make                                            # builds build/cm3, the context mixer
python3 -m tabhints encode table.csv table.hn2  # searches formulas, keeps the smallest archive; includes the number model
python3 -m tabhints decode table.hn2 back.csv
python3 -m tabhints.formulas show table.csv     # only prints the formulas it finds
```

This is research code. The search takes about a minute per table and the mixer is slow in both directions. It needs about 0.5 GB of memory, or 2 GB for tables above 4 MiB. An archive must be decoded with the same binary on
the same type of processor; if something differs, the decoder says so and writes nothing.

To add the number model to paq8px, see [`paq8px/`](paq8px); to cmix, see [`cmix/`](cmix).

## Reproduce

```sh
make -j4 test   # round trips, known entropies derived twice, the equation of the number model against the code, awkward numbers, planted formulas, controls, damaged archives (a few minutes)
make check      # recomputes every number and table of both papers from results/ and compares (needs SciPy, Matplotlib)
make paper      # figures and PDFs (needs LaTeX too)
```

The tests need NumPy; `make check` needs NumPy, SciPy and Matplotlib; the searches that read whole files as numbers need gmpy2. Every archive was made and decoded on one machine (Intel Core Ultra 7 165U, Linux 7.3, g++ 16.2). The mixer is built with `-march=native` and with options that let the compiler reorder floating-point sums, so an archive is only known to decode with the binary that made it.

To run the experiments again, download the tables and follow the header of each script:

```sh
python3 -m experiments.population CSVDIR population.json    # Rdatasets at the pinned commit
python3 -m experiments.formulas search CSVDIR held-out formulas.jsonl 4
python3 -m experiments.hints CSVDIR formulas.jsonl hints.jsonl 4
python3 -m experiments.openml OPENMLDIR openml.json         # two benchmark suites of OpenML
python3 -m experiments.numbers tables OPENMLDIR numbers.jsonl 4
python3 -m experiments.columnar tables OPENMLDIR columnar.jsonl   # needs pcodec 1.1.0
python3 -m experiments.ablation tables OPENMLDIR ablation.jsonl 4  # the number model with predictors left out
python3 -m experiments.lstm tables OPENMLDIR lstm.jsonl 2          # paq8px with its LSTM, 1.6 GB per process
python3 -m experiments.landscape tables OPENMLDIR tools.jsonl 2    # zstd, bzip2, brotli, PPMd
python3 -m experiments.virtual tables OPENMLDIR virtual.jsonl      # Virtual (pip install virtual-parquet), typed columns only
SQUISH=db_compress/examples/sample python3 -m experiments.squish covtype.data covtype.config squish.jsonl   # Squish at tolerance 0 on forest cover, both files from its repository
python3 -m experiments.cmix tables OPENMLDIR cmix.jsonl            # cmix 21 named by CMIX, or with the model by CMIX_NUMBERS; 9 to 12 GB, one archive at a time (add 262144 for the first 256 KiB)
python3 -m experiments.stronger CSVDIR formulas.jsonl paq8px.jsonl 3   # the formulas under paq8px
python3 -m experiments.record tools RECORDDIR tools.jsonl         # the record archive of Wikipedia text, read as bytes
python3 -m experiments.record search RECORDDIR search.json
python3 -m experiments.record others-tools others-tools.jsonl 3 DIR...     # the three entries below it, files read whole
python3 -m experiments.record others-search others-search.json 4 RECORDDIR DIR...   # and every file as one number (needs gmpy2)
python3 -m experiments.whole_population CSVDIR formulas.jsonl none.jsonl 3   # the held-out tables without a formula, coded as they are
python3 -I experiments/external.py fetch EXTDIR                 # sixteen files from sixteen publishers (use 19 of the protocol)
python3 -I experiments/verify_external.py EXTDIR                # are they the files that were measured? (SHA-256 against results/external/manifest.json)
python3 -I experiments/external.py run EXTDIR external.jsonl 3 first places large long
python3 -m experiments.timing OPENMLDIR timing.jsonl 3 0 TABLE...   # coding and decoding timed apart on processor 0
python3 -m experiments.model_checks model-checks.json          # the figures the papers quote from the tests
```

| Folder | Content |
|---|---|
| [`tabhints/`](tabhints) | formula search, ranks, hints, recurrences, and the archive format |
| [`cm3/`](cm3) | the context mixer in C++; [`numbers.hpp`](cm3/numbers.hpp) and [`origins.hpp`](cm3/origins.hpp) are the number model |
| [`paq8px/`](paq8px) | the patch that adds the number model to paq8px |
| [`cmix/`](cmix) | the patch that adds the number model to cmix 21 |
| [`experiments/`](experiments) | one script per experiment, and what was frozen before the held-out runs |
| [`results/`](results) | the records those scripts wrote |
| [`paper/`](paper) | LaTeX sources, and the scripts that make every number, table and figure |
| [`PROTOCOL.md`](PROTOCOL.md) | what was fixed before each run, and how often the held-out tables were used |
| [`REVIEW.md`](REVIEW.md) | the review of both papers before publication: every issue, its evidence, what was changed, what remains |

## Limits

There is no comparison with Corra: its article names no code, the group that publishes Virtual has no repository for it, and a search of GitHub for its title finds none (31 December 2026). Squish was run on forest cover only, a long table of whole numbers: its type for decimals does not give the text back. With every tolerance at 0 it returns every row within the first 24 MiB, not in the order of the file, in 1,888,110 bytes; paq8px needs 1,229,694 and with the number model 827,340, and those keep the order (an arbitrary order would cost Squish at most 392,322 bytes more). Squish was built for rows in any order and for a tolerance, and this file is not shuffled, so this is a scale and not a ranking. Virtual was run on the 59 tables of the second study only: it read 56 of them, its functions between columns take 5.3% off its own Parquet columns, the file it writes is 3.7% larger than its plain one (a fixed cost for the functions and a schema, visible because the tables are cut to 256 KiB), and in 23 tables the numbers it reads back are not the same (in 7 by more than rounding; version 0.2.2 as installed, on files to which a line of names was added); its files hold typed columns, not the text. cmix was run only on the same 59 tables, so "smallest" always means smallest among the programs that were run, and finding 5 above says in which of three senses. Published results on forest cover (SPARTAN, Squish) are with a tolerance on its numerical columns, so there is no published size to compare with. The tables of the first study come from one collection, made for teaching, where computed columns are common, and its held-out part was used seven times; paq8px read only the first 256 KiB of them, and only ranks, since it takes no hints. The number model was tested
once on the first 256 KiB of each table; the same tables were then used for nine more runs (a columnar reference, a second look at 2 MiB, predictors left out, the LSTM on the first 75 kB, everyday tools, cmix at 75 kB, cmix at 256 KiB, cmix with the number model, Virtual), each time with the expectation written down first; two of those expectations failed and are reported. At 24 MiB there are two tables. Context mixers code a few kilobytes per second, so none of this is meant for a database. Neither relations between columns nor distributions over numbers are new in
compression; the papers cite the earlier work and say what differs.

## History and licence

The earlier research notebook is kept under the tag
[`notebook`](https://github.com/Liam-G/lossless-compression-lab/tree/notebook). Code is under the [MIT licence](LICENSE), except the patches in `paq8px/` and `cmix/`, which follow the licences of those programs (GNU GPL: version 2 or later for paq8px; the licence file of cmix is version 3); text, figures and records under
[CC BY 4.0](LICENSE-CC-BY-4.0.txt). The data tables belong to their owners and are not included.
