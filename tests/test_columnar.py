"""The columnar file of experiments/columnar.py gives every table back byte for byte, and stores numbers as numbers. Skipped without pcodec."""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    import pcodec  # noqa: F401
except ImportError:
    print("columnar: skipped, pcodec is not installed")
    sys.exit(0)
from experiments import columnar as C  # noqa: E402

rng = random.Random(5)
rows = []
for i in range(600):
    x = rng.gauss(20, 3)
    rows.append([str(1000 + i), f"{x:.2f}", repr(x / 7), rng.choice(["a", "b", "NA"]), str(rng.randrange(-50, 50)), f"{rng.randrange(10 ** 6) / 1000:g}"])
plain = ("id,price,ratio,kind,delta,trimmed\n" + "\n".join(",".join(r) for r in rows) + "\n").encode()
awkward = [plain,
           plain.replace(b",", b", "),                                           # a space after every comma
           plain.replace(b",2", b",-0.0", 9).replace(b",1", b",+1", 9),          # a negative zero, a plus sign
           plain.replace(b",a,", b',"a,b",', 5),                                 # lines with another number of fields
           plain.replace(b"\n", b"\r\n"), plain[:-1], plain.replace(b",", b"\t"),
           ("v\n" + "\n".join(["007", "1e5", "0.50", "5.", ".5", "nan", "-0", "12345678901234567890", "1.0000000000000000001", ""] * 30) + "\n").encode(),
           b"", b"a,b\n", b"no table here\n" * 40, bytes(range(256)) * 8]
for data in awkward:
    assert C.decode(C.encode(data)) == data, data[:60]
row = C.measure("planted", plain)
assert row["size"] < len(plain) / 3 and row["whole"] >= 3 and row["floating"] >= 1, row
assert C.spell_whole(-5, 0, 1) == "-0.5" and C.spell_whole(1200, 2, 0) == "12" and C.spell_float(5.0, 1) == "5"
print(f"columnar: {len(awkward)} round trips, numbers stored as numbers OK")
