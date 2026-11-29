"""Round-trip checks for reflate (run: python3 research/recompression/test_reflate.py, after make -C research).

Every stream made by Python's zlib at every level, on text, binary, random, tiny and empty inputs, must be
rebuilt byte for byte from its content and recipe. When Python's zlib is classic zlib (not zlib-ng), streams at
levels 4-9 must also need no corrections and no stored headers.
"""
import json
import random
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

REFLATE = Path(__file__).resolve().parents[1] / "build" / "reflate"


def check(data, level, td):
    c = zlib.compressobj(level, zlib.DEFLATED, -15, 8, 0)
    raw = c.compress(data) + c.flush()
    s, body, rec, back = (td / n for n in ("s", "c", "r", "b"))
    s.write_bytes(raw)
    info = json.loads(subprocess.run([REFLATE, "split", s, body, rec], check=True, capture_output=True, text=True).stdout)
    subprocess.run([REFLATE, "join", body, rec, back], check=True)
    assert body.read_bytes() == data and back.read_bytes() == raw
    return info


def main():
    rnd = random.Random(7)
    text = b"".join(rnd.choice([b"the ", b"compression ", b"of ", b"data ", b"is ", b"a ", b"model\n"]) for _ in range(40000))
    cases = {"text": text, "binary": bytes(rnd.randrange(16) * 17 for _ in range(150000)),
             "random": rnd.randbytes(100000), "mixed": text[:30000] + rnd.randbytes(70000) + text[30000:60000],
             "runs": b"a" * 70000 + b"ab" * 3000, "tiny": b"abc", "empty": b""}
    classic = "ng" not in zlib.ZLIB_RUNTIME_VERSION
    n = 0
    with tempfile.TemporaryDirectory() as t:
        td = Path(t)
        for name, data in cases.items():
            for level in range(0, 10):
                info = check(data, level, td)
                if classic and level >= 4:
                    assert info["corrections"] == 0, (name, level, info)
                    assert info["headers_predicted"] == info["dynamic_blocks"], (name, level, info)
                n += 1
    print(f"{n} streams rebuilt byte for byte (zlib {zlib.ZLIB_RUNTIME_VERSION}"
          f"{', exact prediction checked' if classic else ', zlib-ng: prediction not checked'})")


if __name__ == "__main__":
    sys.exit(main())
