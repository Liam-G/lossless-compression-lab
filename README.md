# Formulas as side information for lossless table compression

Many columns of real tables were computed from other columns. This program finds the formulas by itself and uses them to compress the table without loss. It is the
code, the data records and the paper of one study: **[paper/main.pdf](paper/main.pdf)**.

<img alt="Twenty held-out tables longer than 2 MiB, one line each. Predictions given as hints make the archive smaller than cells replaced by ranks in 16 of them." src="paper/generated/full-length.svg" width="760">

*Twenty tables that did not guide the design. Both methods use the same formulas and the same context mixer, which already knows the columns; 0 is that mixer without formulas.*

## Findings

All sizes are real archives, decoded and compared with the input. The baseline is always our own context mixer, already told the columns.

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

Linux, Python 3.10 or later with NumPy, and a C++20 compiler.

```sh
make                                            # builds build/cm3, the context mixer
python3 -m tabhints encode table.csv table.hn1  # searches formulas, keeps the smallest archive
python3 -m tabhints decode table.hn1 back.csv
python3 -m tabhints.formulas show table.csv     # only prints the formulas it finds
```

This is research code: the search takes about a minute per table, the mixer is slow in both directions, and an archive must be decoded with the same binary on
the same type of processor.

## Reproduce

```sh
make test     # round trips, planted formulas, controls (a few minutes)
make check    # recomputes every number and table of the paper from results/ and compares
make paper    # figures and PDF (needs SciPy, Matplotlib, LaTeX)
```

To run the experiments again, download the tables and follow the header of each script:

```sh
python3 -m experiments.population CSVDIR population.json    # downloads Rdatasets at the pinned commit
python3 -m experiments.formulas search CSVDIR held-out formulas.jsonl 4
python3 -m experiments.hints CSVDIR formulas.jsonl hints.jsonl 4
```

| Folder | Content |
|---|---|
| [`tabhints/`](tabhints) | the method: formula search, ranks, hints, recurrences |
| [`cm3/`](cm3) | the context mixer, 765 lines of C++ |
| [`experiments/`](experiments) | one script per experiment, and the analysis scripts frozen before the held-out runs |
| [`results/`](results) | the records those scripts wrote |
| [`paper/`](paper) | LaTeX source, and `analysis.py`, which makes every number, table and figure |
| [`PROTOCOL.md`](PROTOCOL.md) | what was fixed before each run, and how often the held-out tables were used |

## Limits

There is no comparison with paq8px, cmix, Squish or Virtual on these tables. The tables come from one collection, made for teaching, where computed columns are common.
The held-out tables were used five times. Finding relations between columns for compression is not new; the paper cites the earlier systems and says what differs.

## History and licence

The earlier research notebook is kept under the tag
[`notebook`](https://github.com/Liam-G/lossless-compression-lab/tree/notebook). Code is under the [MIT licence](LICENSE); text, figures and records under
[CC BY 4.0](LICENSE-CC-BY-4.0.txt). The data tables belong to their owners and are not included.
