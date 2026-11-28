"""Where GF(2) matrices do win: the output of an XOR-based (linear) random generator.

xorshift32 updates a 32-bit state with shifts and XORs only, so every output bit is a GF(2)-linear function
of the seed. A grid of its output therefore has rank at most 32, whatever its size: M = U V exactly with
U (H x 32) and V (32 x W). xz sees random bytes. Usage: python3 linear.py
"""
import lzma

import numpy as np

from pipeline import gf2_rank, to_grid


def xorshift32(seed, n):
    x, out = seed, bytearray()
    for _ in range(n // 4):
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x ^= (x << 5) & 0xFFFFFFFF
        out += x.to_bytes(4, "big")
    return bytes(out)


if __name__ == "__main__":
    for name, data in (("xorshift32 output", xorshift32(2463534242, 65536)),
                       ("random bytes", np.random.default_rng(1).integers(0, 256, 65536, dtype=np.uint8).tobytes())):
        m, _ = to_grid(data)
        h, w = m.shape
        r = gf2_rank(m)
        print(f"{name}: grid {h} x {w}, GF(2) rank {r}, exact factors {r * (h + w) // 8:,} bytes, "
              f"xz -9e {len(lzma.compress(data, preset=9 | lzma.PRESET_EXTREME)):,} bytes, input {len(data):,}")
