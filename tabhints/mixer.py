"""Runs CM3 (../cm3/cm3.cpp) with the settings of the paper. CM3_* variables of the caller's environment are ignored."""
import os
import subprocess
from pathlib import Path

CM3 = Path(os.environ.get("TABHINTS_CM3", Path(__file__).resolve().parents[1] / "build/cm3"))
CLEAN = {k: v for k, v in os.environ.items() if not k.startswith("CM3_")}
TEXT = "w1o2,s24,st1"                                    # extra text contexts, in every arm
COLUMNS = "cf,cfp,cfa,cfl,cfn,cra"                       # the field, its neighbours to the left and above
HINTS = ("", ",h,hf,ho", ",h,hf,ho,hb,hbf,hbo")          # by number of hints per cell
PLAIN = {"CM3_ADD": TEXT}
TOLD = {"CM3_ADD": f"{TEXT},{COLUMNS}", "CM3_COLMIX": "1"}   # the mixer is told the columns
NUMBERS = {**TOLD, "CM3_NUMBERS": "7"}                   # and predicts numbers as numbers (../cm3/numbers.hpp)


def size_class(n):
    """log2 of the buckets per context: 2^18 up to 4 MiB, 2^20 above."""
    return 18 if n <= 4 << 20 else 20


def settings(bits, arm=TOLD, hints=0):
    return {**CLEAN, **arm, "CM3_ADD": arm["CM3_ADD"] + HINTS[hints], "CM3_BITS": str(bits)}


def run(mode, source, target, env):
    p = subprocess.run([CM3, mode, source, target], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if p.returncode:
        raise ValueError(p.stderr.strip() or "the mixer failed")


def archive(data, bits, work, arm=TOLD):
    """Size of a real archive, after decoding it and comparing with the input."""
    a, b, c = work / "stream", work / "archive", work / "back"
    a.write_bytes(data)
    run("c", a, b, settings(bits, arm))
    run("d", b, c, settings(bits, arm))
    if c.read_bytes() != data:
        raise ValueError("round trip failed")
    return b.stat().st_size
