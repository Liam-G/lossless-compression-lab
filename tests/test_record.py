"""The searches of experiments/record.py: a window made by a rule of each family is found, and bytes that no rule made give nothing."""
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments import record as R  # noqa: E402

planted = R.planted()
noise = R.windows(R.random_bytes(1 << 16, "test"), 64)

# seeds: the inverse of the generator, and a planted seed
for seed in (1, 77, 0x5EED1234, 0xFFFFFFFF):
    assert R.seed_of(int(R.xorshift(np.array([seed], np.uint32))[0])) == seed
got = R.search_seeds(noise + [planted["seeds"]])
assert got[-1] == R.BITS and 32 <= max(got[:-1]) < 60, got

# roots: found among 2^16 candidates, and only that one
got = R.search_roots(noise + [R.root_bits(40001)], 1 << 16)
assert got[-1] == R.BITS and max(got[:-1]) < 48, got
assert R.root_bits(2, 16) == bytes([0x6A, 0x09])          # sqrt(2) = 1.0110 1010 0000 1001 ... in binary

# recurrences: the length of the shortest one against a search over all of them, on short strings
rng = random.Random(1)
for _ in range(200):
    bits = [rng.getrandbits(1) for _ in range(16)]
    brute = next(n for n in range(17) for taps in range(1 << n)
                 if all(bits[i] == sum(bits[i - j - 1] for j in range(n) if taps >> j & 1) % 2 for i in range(n, 16)))
    assert R.linear_complexity(int("".join(map(str, bits)), 2).to_bytes(2, "big")) == brute
got = R.search_recurrence(noise + [planted["recurrence"]])
assert got[-1] == R.BITS - 2 * 64 - R.LENGTH and max(got[:-1]) < 8, got

# fractions and powers
got = R.search_fraction(noise + [planted["fraction"]])
assert got[-1] > 1800 and max(got[:-1]) < 16, got
for k in (2, 3, 7):
    for n in (0, 1, 2 ** 64 - 1, 10 ** 40, 3 ** 200):
        r = R.kth_root(n, k)
        assert r ** k <= n < (r + 1) ** k
got = R.search_power(noise + [planted["power"]])
assert got[-1] > 1400 and max(got[:-1]) < 0, got

# a whole file as one number: with gmpy2, where it is installed, the same as without
for size in (64, 1000, 5000):
    d = R.random_bytes(size, "number")
    assert abs(R.number_saving(d) - R.power_saving(int.from_bytes(d, "big") | 1 << 8 * size, 8 * size, 5)) < 1e-9 and R.number_saving(d) < 0

# the bytes as a table of numbers, and the statistics on uniform bytes
assert R.as_table(bytes(range(16))) == b"0,1,2,3,4,5,6,7\n8,9,10,11,12,13,14,15\n"
s = R.statistics(R.random_bytes(1 << 18, "stat"))
assert all(abs(s[k]) < 4 for k in s if k.endswith("z")), s
print("record: planted seed, root, recurrence, fraction and power found; nothing in 64 windows of other bytes OK")
