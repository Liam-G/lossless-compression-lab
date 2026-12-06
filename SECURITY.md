# Security policy

## What this repository is

Research code for measuring compression methods. It has no releases and no supported versions: only the latest
commit on `main` is maintained, and it is not meant for production use.

## Known limits

- **The decoders are not hardened.** They were written to decode archives the same code produced. A crafted
  archive may crash a decoder, make it run for a very long time, use a lot of memory, or write a very large
  output. Only decode archives you made yourself, or run the decoders in a sandbox.
- **Scripts run external programs** (xz, zstd, 7z, cjxl and others) with your permissions, and some download
  public data (for example `research/formula-search/tables.py`). Read a script before running it on a machine
  that matters.
- **Native code** (C and C++): the makefiles add no hardening flags.

## Reporting a problem

This project has no private reporting channel. Please open a
[public issue](https://github.com/Liam-G/lossless-compression-lab/issues/new/choose). Describe the affected file and what happens, but don't include a
working exploit for a problem that could hurt people who run this code: a description is enough to fix it.
