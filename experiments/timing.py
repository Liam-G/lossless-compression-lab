"""Time and memory of coding and of decoding, each measured on its own (use 20 of PROTOCOL.md).

    python3 -m experiments.timing DIR OUT.jsonl REPEATS CPU TABLE [TABLE ...]

For the first 256 KiB of every named table of DIR, and for CM3 told the columns and paq8px at level 6, each without and with the number model:
the compressor is run REPEATS times and the decompressor REPEATS times, one process at a time, bound to the processor CPU. A record holds the
seconds on the clock, the seconds of processor time (user and system) and the largest resident memory of that process, as the kernel reports
them when the process ends. The decoded file is compared with the input every time. The first record describes the machine.
"""
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from tabhints import mixer as M
from . import numbers as N

ARMS = ("cm3", "numbers", "paq8px", "paq8px + numbers")


def measured(cmd, env, cpu):
    t0 = time.perf_counter()
    p = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=lambda: os.sched_setaffinity(0, {cpu}))
    _, status, r = os.wait4(p.pid, 0)
    p.returncode = os.waitstatus_to_exitcode(status)
    if p.returncode:
        raise ValueError(f"exit {p.returncode}")
    return {"clock": round(time.perf_counter() - t0, 3), "processor": round(r.ru_utime + r.ru_stime, 3), "memory KiB": r.ru_maxrss}


def commands(arm, a, b, c, n):
    if arm in N.PAQ:
        binary = Path(os.environ[N.PAQ[arm]]).resolve()
        return [binary, "-6", a, b], [binary, "-d", b, c], dict(os.environ)
    env = M.settings(M.size_class(n), N.CM3[arm])
    return [M.CM3, "c", a, b], [M.CM3, "d", b, c], env


def machine():
    cpu = next((x.split(":", 1)[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name")), "")
    out = lambda *c: subprocess.run(c, capture_output=True, text=True).stdout.strip().splitlines()[0]  # noqa: E731
    return {"machine": {"processor": cpu, "processors": os.cpu_count(), "kernel": platform.release(), "python": platform.python_version(),
                        "compiler": out(os.environ.get("CXX", "g++"), "--version"), "memory kB": int(open("/proc/meminfo").readline().split()[1]),
                        "load at the start": os.getloadavg()[0], "CM3 built with": os.environ.get("CM3_FLAGS", "see Makefile")}}


def main():
    where, out, repeats, cpu = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    with out.open("a") as o, TemporaryDirectory() as td:
        print(json.dumps(machine()), file=o, flush=True)
        a, b, c = (Path(td) / x for x in ("table", "archive", "back"))
        for name in sys.argv[5:]:
            data = N.cut((where / f"{name}.csv").read_bytes(), N.CAP)
            a.write_bytes(data)
            for arm in ARMS:
                code, decode, env = commands(arm, a, b, c, len(data))
                for repeat in range(repeats):
                    row = {"table": name, "arm": arm, "bytes": len(data), "repeat": repeat, "load": round(os.getloadavg()[0], 2)}
                    row["coding"] = measured(code, env, cpu)
                    row["size"] = b.stat().st_size
                    row["decoding"] = measured(decode, env, cpu)
                    assert c.read_bytes() == data, "round trip failed"
                    print(json.dumps(row), file=o, flush=True)


if __name__ == "__main__":
    main()
