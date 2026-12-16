"""Planted recurrences, round trips, and shuffled rows."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tabhints import recurrences as R  # noqa: E402

rng = random.Random(3)
rows, balance, count, x = [], 1000.0, 0, 500
for i in range(700):
    paid = rng.randrange(1, 900) / 100
    balance = round(balance * 1.0 + paid, 2)
    count += 1 + (rng.random() < .05)
    x = (x * 37 + 11 + rng.randrange(3)) % 5003
    rows.append(f"{count},{paid:.2f},{balance:.2f},{x},{rng.choice('abc')}")
data = ("id,paid,balance,x,s\n" + "\n".join(rows) + "\n").encode()
out, info = R.encode(data)
assert R.decode(out) == data
text = [f["text"] for f in info["formulas"]]
assert any(t.startswith("balance =") and "prev(balance)" in t and "paid" in t for t in text), text
body = rows[:]
rng.shuffle(body)
mixed = ("id,paid,balance,x,s\n" + "\n".join(body) + "\n").encode()
out, info2 = R.encode(mixed)
assert R.decode(out) == mixed and not any(f["lag"] for f in info2["formulas"]), info2
odd = data.replace(b"a\n", b"a,7\n", 3).replace(b",1", b",x1", 5) + b"1,2\n\n"
for d in (b"", b"a,b\n", odd, bytes(range(256)) * 20, data.replace(b",", b"\t")):
    out, _ = R.encode(d)
    assert R.decode(out) == d
print("recurrences: planted running total, shuffled rows, round trips OK")
