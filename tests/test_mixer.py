"""Round trips of CM3 and of the column layout, on tables, text and odd inputs."""
import random
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tabhints import layout as L  # noqa: E402
from tabhints import mixer as M  # noqa: E402

rng = random.Random(5)
table = "\n".join(f"{i},{rng.randint(0, 9) * 7},{rng.random():.3f},{rng.choice(('north', 'south'))}" for i in range(3000)).encode() + b"\n"
text = " ".join(rng.choice(("the", "[[table]]", "compression", "of", "&amp;", "columns", "1998", "==Title==\n")) for _ in range(4000)).encode()
odd = (b"", b"\n", b"x", b",,,\n" * 50, bytes(range(256)) * 20, rng.randbytes(5000))
with TemporaryDirectory() as td:
    work = Path(td)
    for data in (table, text, *odd):
        for arm in (M.PLAIN, M.TOLD, {**M.TOLD, "CM3_LSTM": "16"}):
            M.archive(data, 12, work, arm)                # raises when the archive does not decode to the input
        stream, _ = L.encode(data)
        assert L.decode(stream) == data
    told, plain = M.archive(table, 12, work), M.archive(table, 12, work, M.PLAIN)
    assert told < plain, (told, plain)
print("mixer: round trips OK")
