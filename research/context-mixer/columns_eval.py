"""Column contexts of CM3 against the same model without them, with ordinary extra contexts, and on the transformed file.

Every size is a real archive that was decoded and compared with its input. Inherited CM3_* settings are cleared.

  small  held-out 2 MiB samples, 2^18 buckets per context
  uncapped  forest-cover routed by all its fields x 16 positions (the ladder's transform stops at 8 fields), with an
         inverse that is run and compared
  large  the three 24 MiB record tables of the ladder, 2^20 buckets, with the ladder's own transforms. The stream
         hashes, and the ladder's CM3 costs (anchor), must match report/data/ladder.jsonl before anything is measured

Usage, from the repository root (rows already in OUT.jsonl are skipped):
  python3 research/context-mixer/columns_eval.py small RAWDIR CORPUS WORKDIR OUT.jsonl
  python3 research/context-mixer/columns_eval.py large RAWDIR CORPUS WORKDIR OUT.jsonl
  python3 research/context-mixer/columns_eval.py uncapped RAWDIR CORPUS WORKDIR OUT.jsonl
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CM3 = HERE.parent / "build/cm3"
CLEAN = {k: v for k, v in os.environ.items() if not k.startswith("CM3_")}
STRONG = dict(CM3_SLOT="4", CM3_LSTM="0", CM3_MCAND="32", CM3_M2="1", CM3_L2="6", CM3_L2LR="0.00015")
BASE = "w1o2,s24,st1"
ARMS = {"base": dict(CM3_ADD=BASE),
        "control": dict(CM3_ADD=BASE + ",o10,h20,o3w,st2"),
        "columns": dict(CM3_ADD=BASE + ",cf,cfp,cfa,cfl,cfn,cra", CM3_COLMIX="1")}
MIB = 1 << 20
SMALL = [("covertype, 16 MiB in", "raw/covertype-prefix", 16 * MIB), ("noaa-2020", "raw/noaa-2020-prefix", 0),
         ("noaa-2020, 16 MiB in", "raw/noaa-2020-prefix", 16 * MIB), ("kennedy.xls", "corpus/canterbury/kennedy.xls", 0),
         ("nci", "corpus/silesia/nci", 8 * MIB), ("osdb", "corpus/silesia/osdb", 0), ("sao", "corpus/silesia/sao", 0),
         ("xml", "corpus/silesia/xml", 0), ("samba", "corpus/silesia/samba", 4 * MIB),
         ("webster", "corpus/silesia/webster", 4 * MIB), ("enwik8", "corpus/enwik8/enwik8", 50_000_000),
         ("mozilla", "corpus/silesia/mozilla", 8 * MIB)]
LARGE = [("noaa-2020-prefix", "lattice-rows-fields"), ("covertype-prefix", "lattice-rows-field-positions"),
         ("noaa-1990-prefix", "lattice-rows-fields")]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def archive(path, env, work):
    """Size of a real archive, after decoding it and comparing with the input."""
    a, b = work / "a", work / "b"
    for f in (a, b):
        f.unlink(missing_ok=True)
    for args in (("c", path, a), ("d", a, b)):
        subprocess.run([CM3, *args], env={**CLEAN, **env}, check=True, stdout=subprocess.DEVNULL)
    if b.read_bytes() != Path(path).read_bytes():
        raise ValueError(f"round trip failed: {path}")
    return a.stat().st_size


def cost(path, env):
    out = subprocess.run([CM3, path], env={**CLEAN, **env}, check=True, capture_output=True, text=True).stdout
    return int(re.search(r"(\d+) bytes\s+[0-9.]+ bits/byte", out).group(1))


FIELDS, POSITIONS = 64, 16


def step(f, c, b):
    if b == 10:
        return 0, 0
    if b == 44:
        return min(FIELDS - 1, f + 1), 0
    return f, min(POSITIONS - 1, c + 1)


def route(data):
    """Every byte goes to the lane (field, position) fixed by the bytes before it; header: one length per lane."""
    lanes = [bytearray() for _ in range(FIELDS * POSITIONS)]
    f = c = 0
    for b in data:
        lanes[f * POSITIONS + c].append(b)
        f, c = step(f, c, b)
    return b"".join(len(x).to_bytes(4, "little") for x in lanes) + b"".join(lanes)


def unroute(stream):
    k, pos, head = FIELDS * POSITIONS, [], 4 * FIELDS * POSITIONS
    for i in range(k):
        pos.append(head)
        head += int.from_bytes(stream[4 * i:4 * i + 4], "little")
    out, f, c = bytearray(), 0, 0
    for _ in range(len(stream) - 4 * k):
        q = f * POSITIONS + c
        b = stream[pos[q]]
        pos[q] += 1
        out.append(b)
        f, c = step(f, c, b)
    return bytes(out)


def main():
    mode, raw, corpus, work, out = sys.argv[1], *map(Path, sys.argv[2:6])
    work.mkdir(parents=True, exist_ok=True)
    done = {json.loads(x)["file"] for x in out.open()} if out.exists() else set()
    binary = sha(CM3)[:16]

    def emit(row):
        row["cm3_binary_sha256"] = binary
        for k in ("control", "transformed", "columns"):
            if k in row:
                row[k + "_percent"] = round(100 * (row[k] - row["base"]) / row["base"], 2)
        with out.open("a") as f:
            print(json.dumps(row), file=f)
        print(json.dumps(row), flush=True)

    with TemporaryDirectory(dir=work) as td:
        tmp = Path(td)
        if mode == "small":
            for name, rel, off in SMALL:
                if name in done:
                    continue
                kind, rest = rel.split("/", 1)
                with ((raw if kind == "raw" else corpus) / rest).open("rb") as h:
                    h.seek(off)
                    data = h.read(2 * MIB)
                src = tmp / "input"
                src.write_bytes(data)
                emit({"file": name, "bytes": len(data), "sha256": sha(src)[:16], "buckets": "2^18",
                      **{k: archive(src, {**STRONG, "CM3_BITS": "18", **e}, tmp) for k, e in ARMS.items()}})
            return
        if mode == "uncapped":
            src, view = raw / "covertype-prefix", tmp / "routed"
            view.write_bytes(route(src.read_bytes()))
            if unroute(view.read_bytes()) != src.read_bytes():
                raise ValueError("route did not invert")
            env = {**STRONG, "CM3_BITS": "20", **ARMS["base"]}
            emit({"file": "covertype-prefix routed 64x16", "bytes": src.stat().st_size, "stream_bytes": view.stat().st_size,
                  "buckets": "2^20", "base": archive(src, env, tmp), "transformed": archive(view, env, tmp)})
            return
        sys.path.insert(0, str(HERE.parent / "large-scale"))
        from preprocess import prepare
        ladder = {(r["dataset"], r["profile"]): r for r in map(json.loads, (HERE.parents[1] / "report/data/ladder.jsonl").open())}
        for name, profile in LARGE:
            if name in done:
                continue
            src, view = raw / name, tmp / "transformed"
            with TemporaryDirectory(dir=tmp) as p:
                view.write_bytes(prepare(src, profile, Path(p)))
            anchor = {}
            for f, prof in ((src, "raw"), (view, profile)):
                r = ladder[name, prof]
                assert sha(f) == r["stream_sha256"], (name, prof)
                anchor[prof] = cost(f, {"CM3_BITS": "20"})
                print(name, prof, "anchor", anchor[prof], "ladder", r["sizes"]["cm3-cost"], flush=True)
                assert anchor[prof] == r["sizes"]["cm3-cost"], (name, prof)
            big = {**STRONG, "CM3_BITS": "20"}
            emit({"file": name, "bytes": src.stat().st_size, "sha256": sha(src)[:16], "buckets": "2^20", "transform": profile,
                  "ladder_anchor_cost": anchor, "base": archive(src, {**big, **ARMS["base"]}, tmp),
                  "transformed": archive(view, {**big, **ARMS["base"]}, tmp),
                  "control": archive(src, {**big, **ARMS["control"]}, tmp),
                  "columns": archive(src, {**big, **ARMS["columns"]}, tmp)})


if __name__ == "__main__":
    main()
