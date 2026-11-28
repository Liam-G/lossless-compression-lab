"""Entropy ladder: how much more compressible does a reversible transform make the data, for weak and strong models?

For every input x and every transform T selected below, this measures on x and on T(x):

  H0..H2   plug-in conditional entropy of the next byte given the previous k bytes, in bits per ORIGINAL byte
           (stream entropy x stream length / original length), so raw and transformed rows are comparable
  KT0..KT3 adaptive order-k code length (Krichevsky-Trofimov), achievable by a real decoder
  sizes    gzip -9, zstd -19 --long, bzip2 -9, xz -9e, PPMd order 10 (each with a round trip), and
           CM3 (our context mixer, cost only, 2^20 buckets per context, no LSTM) as a practical stand-in for K(x)

A transform "makes data more compressible" for a back end when size(T(x)) < size(x) with that back end.
Theory says the gain must shrink as the back end gets stronger: K(x) <= K(T(x)) + K(T^-1) + O(1).

Usage: python3 research/large-scale/entropy_ladder.py runs/large/raw runs/ladder.jsonl [--jobs 2] [--workspace ..]
Resumable: (dataset, profile, side) rows already in the output are skipped.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading

import numpy as np

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
sys.path.insert(0, str(HERE))
from baseline_panel import run_ppmd, run_stream  # noqa: E402
from preprocess import prepare  # noqa: E402

LADDER = {
    "gzip-9": (["gzip", "-9", "-n", "-c"], ["gzip", "-dc"]),
    "zstd-19-long": (["zstd", "-19", "--long=27", "-T1", "-q", "-c"], ["zstd", "-d", "--long=27", "-q", "-c"]),
    "bzip2-9": (["bzip2", "-9", "-c"], ["bzip2", "-dc"]),
    "xz-9e": (["xz", "-9e", "-T1", "-c"], ["xz", "-dc"]),
}
EXTERNAL = {  # high-entropy targets of the original mission (third-party, not redistributed; see chapter 1)
    "cofattore-Q.base256": "runs/external/q.bin",
    "neif-archive9": "runs/external/neif-archive9",
    "fx2-archive9": "runs/external/fx2-archive9.bin",
}
SKIP = {("uniform", f) for f in ("checker-bitmap-direct", "checker-bitmap-orbit", "checker-bitmap-xor", "four",
                                  "modular")}
SKIP |= {(d, f) for d in ("manual-library", "manual-transfer", "manual-valgrind", "rotated-stamps", "evolved-stamps")
         for f in ("checker-bitmap-direct", "checker-bitmap-select")}
TEXT_VIEWS = ["caps", "words", "bwt", "words+bwt"]  # applied to the first 10 MB of enwik8 with arena views


def family(profile):
    if profile.startswith("checker-bitmap"):
        return "-".join(profile.split("-")[:3])
    if profile.startswith("lattice-rows"):
        return "lattice-rows"
    return profile.split("-")[0]


def entropies(data, n_original):
    """Plug-in empirical H(X_i | X_{i-k..i-1}) for k = 0..2, in bits per original byte. Optimistic: it ignores the
    cost of describing the model, which matters when there are many contexts (see adaptive_costs)."""
    a = np.frombuffer(data, np.uint8).astype(np.uint32)
    n = len(a)
    if n == 0:
        return [0.0] * 4

    def block(k):  # entropy (bits) of the multiset of (k)-grams, k >= 1
        if k == 0:
            return 0.0
        code = np.zeros(n - k + 1, np.uint32)
        for j in range(k):
            code = (code << 8) | a[j:n - k + 1 + j]
        _, counts = np.unique(code, return_counts=True)
        p = counts / counts.sum()
        return float(-(counts * np.log2(p)).sum())

    blocks = [block(k) for k in range(4)]
    out = []
    for k in range(3):
        # bits per symbol of the conditional entropy ~ (H_{k+1} - H_k) / count, measured as totals
        hk = (blocks[k + 1] / (n - k) - (blocks[k] / (n - k + 1) if k else 0.0))
        out.append(hk * n / n_original)
    return out


def adaptive_costs(data, n_original, alpha=0.5):
    """Code length (bits per original byte) of an adaptive order-k model with a Krichevsky-Trofimov estimator,
    k = 0..3. Unlike the plug-in entropy it pays for learning the statistics, so it is achievable by a real
    decoder: for each context, -log2 P = log2 G(N+256a)/G(256a) - sum_s log2 G(n_s+a)/G(a)."""
    from scipy.special import gammaln
    a = np.frombuffer(data, np.uint8).astype(np.uint64)
    n = len(a)
    out = []
    for k in range(4):
        if n <= k:
            out.append(8.0 * n / n_original)
            continue
        code = np.zeros(n - k, np.uint64)
        for j in range(k + 1):
            code = (code << np.uint64(8)) | a[j:n - k + j]
        pairs, pc = np.unique(code, return_counts=True)
        ctx_ids = pairs >> np.uint64(8)
        uniq, inv = np.unique(ctx_ids, return_inverse=True)
        totals = np.bincount(inv, weights=pc)
        nats = (gammaln(totals + 256 * alpha) - gammaln(256 * alpha)).sum() - (gammaln(pc + alpha) - gammaln(alpha)).sum()
        bits = nats / np.log(2) + 8 * k
        out.append(bits / n_original)
    return out


def cm3_cost(path):
    env = {k: v for k, v in os.environ.items() if not k.startswith("CM3_")}
    env["CM3_BITS"] = "20"
    out = subprocess.run([RESEARCH / "build/cm3", str(path)], env=env, capture_output=True, text=True, check=True)
    m = re.search(r"(\d+) bytes\s+[0-9.]+ bits/byte", out.stdout + out.stderr)
    return int(m.group(1))


def sizes(path, tmp, known=None):
    res = dict(known or {})
    for tool in list(LADDER) + ["ppmd-o10"]:
        if res.get(tool):
            continue
        with tempfile.TemporaryDirectory(dir=tmp) as t2:
            t2 = Path(t2)
            if tool == "ppmd-o10":
                arc, out, _, _ = run_ppmd(path, t2)
            else:
                enc, dec = LADDER[tool]
                arc, out = t2 / "a", t2 / "b"
                with open(arc, "wb") as f:
                    subprocess.run(enc + [str(path)], stdout=f, check=True)
                with open(out, "wb") as f:
                    subprocess.run(dec + [str(arc)], stdout=f, check=True)
            ok = subprocess.run(["cmp", "-s", str(path), str(out)]).returncode == 0
            res[tool] = arc.stat().st_size if ok else None
    res["cm3-cost"] = cm3_cost(path)
    return res


def text_view(view, src, dst, tmp):
    """Apply an arena view chain (reversible) and check the inverse."""
    sys.path.insert(0, str(RESEARCH / "reshape-tournament"))
    import arena  # noqa: E402
    cur = src
    steps = view.split("+")
    for i, v in enumerate(steps):
        nxt = tmp / f"s{i}"
        arena.view("enc", v, str(cur), str(nxt))
        cur = nxt
    back = cur
    for i, v in enumerate(reversed(steps)):
        out = tmp / f"b{i}"
        arena.view("dec", v, str(back), str(out))
        back = out
    if Path(back).read_bytes() != Path(src).read_bytes():
        raise ValueError(f"view {view} did not invert")
    os.replace(cur, dst)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--workspace", type=Path, default=Path(".."))
    p.add_argument("--text", type=Path, help="first 10 MB of enwik8 for the text-view rungs")
    p.add_argument("--panel", type=Path, help="baseline_panel.py output: reuse raw-input sizes")
    p.add_argument("--only", nargs="*", help="datasets to include, one best transform each (default: all)")
    a = p.parse_args()
    best = {}
    for line in (HERE / "results/preprocessing.jsonl").open():
        r = json.loads(line)
        k = (r["dataset"], family(r["profile"]))
        if k in SKIP:
            continue
        s = r["backends"]["xz-6"]["prepared"]["bytes"]
        if k not in best or s < best[k][0]:
            best[k] = (s, r["profile"])
    if a.only:
        per = {}
        for (d, f), (sz, prof) in best.items():
            if d in a.only and (d not in per or sz < per[d][0]):
                per[d] = (sz, prof)
        best = {(d, family(prof)): (sz, prof) for d, (sz, prof) in per.items()}
    known = {}
    if a.panel and a.panel.exists():
        for line in a.panel.open():
            r = json.loads(line)
            if r["verified"]:
                known.setdefault(r["dataset"], {})[r["tool"]] = r["archive_bytes"]
    jobs = []
    datasets = sorted({d for d, _ in best})
    for d in datasets:
        jobs.append((d, "raw", a.raw / d))
    for name, rel in EXTERNAL.items():
        if Path(rel).exists():
            jobs.append((name, "raw", Path(rel)))
    for (d, _), (_, profile) in sorted(best.items()):
        jobs.append((d, profile, a.raw / d))
    if a.text:
        jobs.append(("e10m", "raw", a.text))
        jobs += [("e10m", "view-" + v, a.text) for v in TEXT_VIEWS]
    done = set()
    if a.output.exists():
        done = {(json.loads(x)["dataset"], json.loads(x)["profile"]) for x in a.output.open()}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    work = a.output.parent / "ladder-work"
    work.mkdir(exist_ok=True)
    lock = threading.Lock()

    def one(job):
        dataset, profile, src = job
        if (dataset, profile) in done:
            return
        with tempfile.TemporaryDirectory(dir=work) as td:
            tmp = Path(td)
            n = src.stat().st_size
            if profile == "raw":
                path, inverse = src, True
            elif profile.startswith("view-"):
                path = tmp / "view"
                text_view(profile[5:], src, path, tmp)
                inverse = True
            else:
                data = prepare(src, profile, tmp)
                path = tmp / "prepared"
                path.write_bytes(data)
                back = tmp / "restored"
                subprocess.run([sys.executable, HERE / "preprocess.py", "restore", path, back], check=True)
                inverse = back.read_bytes() == src.read_bytes()
            data = path.read_bytes()
            row = dict(dataset=dataset, profile=profile, original_bytes=n, stream_bytes=len(data),
                       stream_sha256=hashlib.sha256(data).hexdigest(), inverse_verified=inverse,
                       h=[round(x, 5) for x in entropies(data, n)],
                       kt=[round(x, 5) for x in adaptive_costs(data, n)],
                       sizes=sizes(path, tmp, known.get(dataset) if profile == "raw" else None))
        with lock, a.output.open("a") as f:
            print(json.dumps(row), file=f, flush=True)
            print(f"{dataset:22} {profile:32} H0..H2 {row['h']} KT0..3 {row['kt']} sizes {row['sizes']}", flush=True)

    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(one, jobs))


if __name__ == "__main__":
    main()
