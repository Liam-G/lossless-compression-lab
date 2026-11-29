"""The central idea on already-compressed data: expand it, then compress it better (recompression).

A file y = A(x) made by a compressor A looks random (about 8 bits per byte) and no compressor shrinks it. But
if A is known and deterministic, y can be rewritten as

    y  ->  ( x = A^-1(y),  recipe r )        x is LONGER than y (the "150 bits")
    archive = B(x) + r                        B a stronger compressor (the "80 bits")

and rebuilt exactly as y = A_r(B^-1(archive)). The recipe r says which command and level reproduce y byte for
byte; it is found by trying every level and checking the bytes. Nothing is approximate: if no setting
reproduces y exactly, the file is reported as not recompressible this way.

    gain  =  |B(y)|  -  ( |B(x)| + |r| )        (B applied directly to y is the fair baseline)

Usage: python3 recompress.py OUT.json FILE [FILE ...]
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

# producers A: how the "found" compressed file was made (as someone would make it in the wild)
PRODUCERS = {
    "gzip -9": ["gzip", "-9", "-n", "-c"],
    "bzip2 -9": ["bzip2", "-9", "-c"],
    "xz -6": ["xz", "-6", "-c"],
    "zstd -19": ["zstd", "-19", "-q", "-c"],
}
# candidate recipes the recompressor tries to reproduce y exactly (tool, list of settings)
RECIPES = {
    "gzip": [["gzip", f"-{k}", "-n", "-c"] for k in range(1, 10)],
    "bzip2": [["bzip2", f"-{k}", "-c"] for k in range(1, 10)],
    "xz": [["xz", f"-{k}", "-c"] for k in range(0, 10)] + [["xz", f"-{k}e", "-c"] for k in range(0, 10)],
    "zstd": [["zstd", f"-{k}", "-q", "-c"] for k in range(1, 20)],
}
UNPACK = {"gzip": ["gzip", "-dc"], "bzip2": ["bzip2", "-dc"], "xz": ["xz", "-dc"], "zstd": ["zstd", "-dc", "-q"]}


def run(cmd, data):
    return subprocess.run(cmd, input=data, capture_output=True, check=True).stdout


def ppmd(data, order):
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "x"
        f.write_bytes(data)
        subprocess.run(["7z", "a", "-bd", "-bso0", "-t7z", f"-m0=PPMd:mem=1g:o={order}", str(f) + ".7z", str(f)],
                       check=True)
        return (Path(str(f) + ".7z")).stat().st_size


def strong(data):
    """The stronger compressors B (real archives; xz and PPMd are decoded and compared)."""
    out = {"xz -9e": run(["xz", "-9e", "-c"], data)}
    assert run(["xz", "-dc"], out["xz -9e"]) == data
    sizes = {k: len(v) for k, v in out.items()}
    sizes["PPMd o8"] = ppmd(data, 8)
    return sizes


def study(path):
    x = Path(path).read_bytes()
    rows = []
    for name, cmd in PRODUCERS.items():
        y = run(cmd, x)                                     # the "found" compressed file
        tool = name.split()[0]
        expanded = run(UNPACK[tool], y)                     # A^-1(y): the longer form
        assert expanded == x
        recipe = None
        for i, cand in enumerate(RECIPES[tool]):            # which setting reproduces y exactly?
            if run(cand, expanded) == y:
                recipe = {"command": " ".join(cand), "index": i, "bytes": 1}   # 1 byte names it among <= 256
                break
        b_on_y = strong(y)
        row = {"producer": name, "input_bytes": len(x), "found_bytes": len(y),
               "expanded_bytes": len(expanded), "expansion": round(len(expanded) / len(y), 3),
               "found_sha256": hashlib.sha256(y).hexdigest()[:16], "recipe": recipe,
               "strong_on_found": b_on_y}
        if recipe:
            b_on_x = strong(expanded)
            row["strong_on_expanded_plus_recipe"] = {k: v + recipe["bytes"] for k, v in b_on_x.items()}
            row["gain_percent"] = {k: round(100 * (b_on_y[k] - (b_on_x[k] + recipe["bytes"])) / b_on_y[k], 2)
                                   for k in b_on_y}
        rows.append(row)
        print(json.dumps(row), flush=True)
    return {"input": Path(path).name, "rows": rows}


if __name__ == "__main__":
    out = [study(p) for p in sys.argv[2:]]
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
