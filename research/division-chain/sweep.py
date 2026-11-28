"""Pipeline A, generalised: sweep the search radius R, the largest prime B and the rule that picks the step.

One step:   n_{i+1} = (n_i + delta_i) / D_i,   |delta_i| <= R,   D_i = prod_{p <= B} p^{e_p},  e_p <= 12
Inverse:    n_i = D_i * n_{i+1} - delta_i

Three ways to pick (delta, D) at each step:
    distinct  most distinct primes, then largest D, then smallest |delta|   (the original pipeline A)
    product   largest D (most bits removed), then smallest |delta|
    efficiency  fewest bits paid per bit removed: min (cost(delta) + cost(exponents)) / log2 D, with the
                decoder's own adaptive model. The total paid is sum(cost) while sum(log2 D) is fixed (the
                size of the number), so this greedy rule targets the total directly.

Honest size: every step is charged the adaptive (Krichevsky-Trofimov) code length of what the decoder
reads: the class of delta (bit length 0..k, adaptive), its sign and low bits (uniform), and for each prime
the exponent (adaptive over 0..12, one model per prime). Plus 64 bits for the final n and 32 for the length.
An arithmetic coder reaches this total within a few bits. Every chain is decoded and compared with the input.

Usage: python3 sweep.py <input> <out.json> [--bytes 2048]
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

MAX_EXP = 12


def primes_upto(b):
    return [p for p in range(2, b + 1) if all(p % q for q in range(2, int(p ** 0.5) + 1))]


class KT:
    """Adaptive model over a small alphabet: cost(x) = -log2((c_x + a_x) / (n + sum a)).
    a = 1/2 each (Krichevsky-Trofimov) unless a prior is given (fixed before seeing any data)."""

    def __init__(self, k, prior=None):
        self.c = np.zeros(k)
        self.a = np.full(k, 0.5) if prior is None else np.asarray(prior, float)
        self.n = 0.0

    def costs(self):
        return -np.log2((self.c + self.a) / (self.n + self.a.sum()))

    def add(self, x):
        self.c[x] += 1
        self.n += 1


class Chain:  # noqa: D101
    def __init__(self, bound, radius, rule):
        self.primes = primes_upto(bound)
        self.radius, self.rule = radius, rule
        self.mod = 1
        for p in self.primes:
            self.mod *= p ** MAX_EXP
        self.cls_bits = (2 * radius).bit_length() + 1
        deltas = np.arange(-radius, radius + 1, dtype=np.int64)
        mag = np.abs(deltas)
        self.deltas = deltas
        self.dclass = np.array([int(m).bit_length() for m in mag], np.int64)           # 0 for delta = 0
        self.dextra = np.where(self.dclass > 0, self.dclass, 0).astype(np.float64)    # sign + (class-1) bits
        # prior for the exponent of p in a random integer: P(e) = (1 - 1/p) p^-e, weight 2 pseudo-counts
        self.models = [KT(MAX_EXP + 1, prior=[2 * (1 - 1 / p) * p ** -e for e in range(MAX_EXP)] + [2 * p ** -MAX_EXP])
                       for p in self.primes]
        self.dmodel = KT(self.dclass.max() + 1)

    def candidates(self, residue):
        """For every delta: log2 D and the decoder's cost of the exponents (under current models)."""
        n = len(self.deltas)
        logd = np.zeros(n)
        tables = [m.costs() for m in self.models]
        cost = np.full(n, sum(c[0] for c in tables))
        r = self.radius
        for p, c in zip(self.primes, tables):
            q = p
            for e in range(1, MAX_EXP + 1):
                start = (-(residue % q) + r) % q
                logd[start::q] += math.log2(p)
                cost[start::q] += c[e] - c[e - 1]
                q *= p
        dcost = self.dmodel.costs()[self.dclass] + self.dextra
        return logd, cost, dcost

    def pick(self, residue):
        logd, cost, dcost = self.candidates(residue)
        mag = np.abs(self.deltas)
        if self.rule == "efficiency":
            with np.errstate(divide="ignore"):
                price = np.where(logd > 0, (cost + dcost) / np.maximum(logd, 1e-9), np.inf)
            i = int(np.lexsort((mag, price))[0])
        elif self.rule == "product":
            i = int(np.lexsort((mag, -logd))[0])
        else:  # distinct
            distinct = np.zeros(len(self.deltas), np.int32)
            for p in self.primes:
                distinct[(-(residue % p) + self.radius) % p::p] += 1
            i = int(np.lexsort((mag, -logd, -distinct))[0])
        return i, logd[i], cost[i], dcost[i]

    def exps_of(self, m):
        out = []
        for p in self.primes:
            e = 0
            while e < MAX_EXP and m % p == 0:
                m //= p
                e += 1
            out.append(e)
        return out

    def encode(self, data):
        n = int.from_bytes(data, "big")
        steps, removed, paid = [], 0.0, 0.0
        while n >= 1 << 64:
            i, logd, cost, dcost = self.pick(n % self.mod)
            d = int(self.deltas[i])
            exps = self.exps_of(n + d)
            D = 1
            for p, e in zip(self.primes, exps):
                D *= p ** e
            assert D > 1 and abs(math.log2(D) - logd) < 1e-6   # R >= 1: one of n-1, n, n+1 is even
            for m, e in zip(self.models, exps):
                m.add(e)
            self.dmodel.add(int(self.dclass[i]))
            steps.append((d, exps))
            removed += logd
            paid += cost + dcost
            n = (n + d) // D
        return steps, n, removed, paid

    def decode(self, steps, tail, length):
        n = tail
        for d, exps in reversed(steps):
            D = 1
            for p, e in zip(self.primes, exps):
                D *= p ** e
            n = D * n - d
        return n.to_bytes(length, "big")


def run(data, bound, radius, rule):
    c = Chain(bound, radius, rule)
    steps, tail, removed, paid = c.encode(data)
    assert c.decode(steps, tail, len(data)) == data, "chain does not reproduce the input"
    k = len(steps)
    total = paid + 64 + 32
    return {"bound": bound, "radius": radius, "rule": rule, "steps": k,
            "removed_per_step": round(removed / k, 3), "needed_per_step": round(paid / k, 3),
            "chain_bits": round(total, 1), "input_bits": 8 * len(data),
            "net_saving_bits": round(8 * len(data) - total, 1),
            "ratio": round(total / (8 * len(data)), 4), "verified": True}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("out")
    ap.add_argument("--bytes", type=int, default=2048)
    ap.add_argument("--radii", default="1,10,100,1000,10000,100000")
    ap.add_argument("--bounds", default="7,31,251,1021")
    ap.add_argument("--rules", default="distinct,product,efficiency")
    a = ap.parse_args()
    data = Path(a.input).read_bytes()[: a.bytes]
    out = Path(a.out)
    done = json.loads(out.read_text())["runs"] if out.exists() else []
    seen = {(r["bound"], r["radius"], r["rule"]) for r in done}
    for rule in a.rules.split(","):
        for bound in map(int, a.bounds.split(",")):
            for radius in map(int, a.radii.split(",")):
                if (bound, radius, rule) in seen:
                    continue
                r = run(data, bound, radius, rule)
                done.append(r)
                out.write_text(json.dumps({"input": Path(a.input).name, "bytes": len(data), "runs": done}, indent=1))
                print(json.dumps(r), flush=True)


if __name__ == "__main__":
    sys.set_int_max_str_digits(0)
    main()
