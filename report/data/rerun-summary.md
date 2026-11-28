# Rerun of every published benchmark receipt

For this report every receipt in [`archives.jsonl`](../../research/large-scale/results/archives.jsonl) was run again from scratch with [`rerun_all.py`](../../research/large-scale/rerun_all.py): encode, decode in a separate process, compare every byte, then compare the new archive with the published one.

| Outcome | Receipts |
|---|---:|
| Identical archive (same size and SHA-256) | 691 |
| Same size, different bytes | 0 |
| Different size | 0 |
| Failed (encoder, decoder or comparison) | 6 |
| Not rerun (enwik9 inputs; this report tests on enwik8) | 5 |
| Still running when this page was generated | 72 |

## Receipts that did not reproduce identically

| Input | Codec | Published bytes | New bytes | Outcome | Note |
|---|---|---:|---:|---|---|
| repdigit-witnesses | `witnessapp-generic` | 29,100 | — | failed | codec exited with an error |
| manual-library | `integer-modular-adjusted` | 24,209,213 | — | failed | codec exited with an error |
| uniform | `integer-modular-adjusted` | 25,165,838 | — | failed | codec exited with an error |
| cofattore-Q.base256 | `integer-floor` | 96,994,288 | — | failed | codec exited with an error |
| uniform | `integer-composite-adjusted` | 25,165,841 | — | failed | codec exited with an error |
| cofattore-Q.base256 | `integer-nearest` | 96,994,277 | — | failed | codec exited with an error |
