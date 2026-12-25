# Lossless compression of tables: formulas and numbers

Two studies of what a strong compressor misses in tables of numbers. Both add knowledge to a context mixer and leave the data as they are.

| | Question | Paper |
|---|---|---|
| **Formulas** | Many columns were computed from others. Can a program find the formulas, and how should it use them? | [paper/main.pdf](paper/main.pdf) |
| **Numbers** | A mixer reads `19.99` as five characters. What if it predicts the value, and recognises where long decimals come from? | [paper/numbers.pdf](paper/numbers.pdf) |

<img alt="Cost of each character of three long decimals. After the first digits the number model makes the rest free, while the mixer alone pays for every digit of floats and logarithms." src="paper/generated/line-digits.svg" width="640">

*What each character costs. A 32-bit float printed with 15 digits holds 25 bits: after eight digits the number model knows the rest.*

## Findings: numbers

The model turns a prediction of the value into probabilities for the next character, and stores nothing. It is the same code in our mixer CM3 and in
[paq8px](https://github.com/hxim/paq8px), a much stronger mixer that we did not write.

1. **It makes a strong mixer better on tables it has not seen.** One test, fixed in advance, on the 59 tables of two public benchmark suites (OpenML CC18 and CTR23, first 256 KiB), all archives decoded:

   | | Total | Mean | Smaller in | Worst table | Wilcoxon |
   |---|---:|---:|---:|---:|---:|
   | paq8px v217 + number model, against paq8px | −11.1% | −12.2% | 59 of 59 | −0.4% | p = 2 × 10⁻¹¹ |
   | CM3 + number model, against CM3 | −12.1% | −13.7% | 59 of 59 | −0.9% | p = 2 × 10⁻¹¹ |

   On the 24 tables used for the design the gain in paq8px was 16.3%. The LSTM of paq8px does not find this by itself: on 8 development tables it changes the size by −0.3%, the number model by −27.9%.
2. **It reaches the entropy where the entropy is known.** A 32-bit float printed with 15 digits holds 25 bits. paq8px spends 50.4 bits on it and 25.1 with the model; on ten synthetic columns the archives
   stay within 1.6% of the entropy of the source.
3. **Most of the gain is the plain number line.** Recognising the origin of long decimals (floats, fractions, logarithms, roots) adds 2.3% in total, from a few tables: one shrinks by 43%, most do not change, and 21 grow by up to 1%.
4. **Formulas still help a little.** On the same tables formula hints alone save 6.4%, and 2.5% on top of the number model.


## Findings: formulas

All sizes are real archives, decoded and compared with the input. The baseline is always CM3, already told the columns, without the number model.

1. **Formulas can be found automatically.** On 191 held-out tables the search keeps at least one formula in 133. Most of the gain comes from
   columns that are exact functions of others.
2. **How a formula is used matters on the larger tables.** The usual way replaces a cell by its distance from the prediction (a *rank*). We keep the cell and
   give the prediction to the compressor as a *hint*, which the decoder can compute too.

   | Held-out tables with a formula | Ranks | Hints | Hints smaller in | Wilcoxon |
   |---|---:|---:|---:|---:|
   | all 133, first 2 MiB | −10.9% | −12.1% | 76 | p = 0.15 |
   | the 20 longer than 2 MiB, up to 24 MiB | −10.3% | −14.7% | 16 | p = 0.001 |
   | the same 20, first 2 MiB (added afterwards) | −10.6% | −12.7% | 16 | p = 0.005 |

   The second comparison was fixed before the run. The third shows that length itself explains only part of the advantage: these tables favour hints already when cut. One table (`flights`) weighs a lot in its total: without it, −7.8% and −9.9%.
3. **Where no formula made the data, searching returns coincidences.** They save about as many bits as it takes to name them.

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

To add the number model to paq8px, see [`paq8px/`](paq8px).

## Reproduce

```sh
make -j4 test   # round trips, known entropies, planted formulas, controls, damaged archives (a few minutes)
make check      # recomputes every number and table of both papers from results/ and compares (needs SciPy, Matplotlib)
make paper      # figures and PDFs (needs LaTeX too)
```

To run the experiments again, download the tables and follow the header of each script:

```sh
python3 -m experiments.population CSVDIR population.json    # Rdatasets at the pinned commit
python3 -m experiments.formulas search CSVDIR held-out formulas.jsonl 4
python3 -m experiments.hints CSVDIR formulas.jsonl hints.jsonl 4
python3 -m experiments.openml OPENMLDIR openml.json         # two benchmark suites of OpenML
python3 -m experiments.numbers tables OPENMLDIR numbers.jsonl 4
```

| Folder | Content |
|---|---|
| [`tabhints/`](tabhints) | formula search, ranks, hints, recurrences, and the archive format |
| [`cm3/`](cm3) | the context mixer in C++; [`numbers.hpp`](cm3/numbers.hpp) and [`origins.hpp`](cm3/origins.hpp) are the number model |
| [`paq8px/`](paq8px) | the patch that adds the number model to paq8px |
| [`experiments/`](experiments) | one script per experiment, and what was frozen before the held-out runs |
| [`results/`](results) | the records those scripts wrote |
| [`paper/`](paper) | LaTeX sources, and the scripts that make every number, table and figure |
| [`PROTOCOL.md`](PROTOCOL.md) | what was fixed before each run, and how often the held-out tables were used |

## Limits

There is no comparison with cmix, Squish or Virtual. The tables of the first study come from one collection, made for teaching, where computed columns are common, and its held-out part was used five times. The number model was tested
on the first 256 KiB of each table, once. Context mixers code a few kilobytes per second, so none of this is meant for a database. Neither relations between columns nor distributions over numbers are new in
compression; the papers cite the earlier work and say what differs.

## History and licence

The earlier research notebook is kept under the tag
[`notebook`](https://github.com/Liam-G/lossless-compression-lab/tree/notebook). Code is under the [MIT licence](LICENSE), except the patch in `paq8px/`, which follows the licence of paq8px (GNU GPL, version 2 or later); text, figures and records under
[CC BY 4.0](LICENSE-CC-BY-4.0.txt). The data tables belong to their owners and are not included.
