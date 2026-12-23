"""Time generated executables on large inputs, checking every run against PyPy."""

import argparse
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from pypy_to_codon import codon_build_command, cpp_build_command


ROOT = Path(__file__).resolve().parent


def cases():
    pairs = "".join(f"{i * 123457 % 10**9} {i * 987611 % 10**9}\n" for i in range(10_000))
    data = "600000\n" + pairs * 60
    yield "rows", """import sys
def input(): return sys.stdin.readline().rstrip()
def li(): return list(map(int, input().split()))
n = int(input())
rows = [li() for _ in range(n)]
total = 0
for a, b in rows:
    total += a - b
print(total)
""", data
    yield "unpack", """n = int(input())
total = 0
for _ in range(n):
    a, b = map(int, input().split())
    total += a - b
print(total)
""", data
    yield "max", """n = int(input())
total = 0
for _ in range(n):
    total += max(map(int, input().split()))
print(total)
""", data
    solutions = ROOT / "yuuut" / "solutions"
    yield "abc466_d", (solutions / "abc466_d_77386517.py").read_text(), "1000000000 250000\n" + pairs * 25
    yield "abc465_e", (solutions / "abc465_e_77202614.py").read_text(), "73924" * 16 + "\n"


def build(directory, target, source, exe):
    cpp = target == "cpp"
    output = exe.with_suffix(".cpp" if cpp else ".py")
    subprocess.run([sys.executable, directory / "pypy_to_codon.py", source, "--target", target, "-o", output],
                   check=True)
    command = cpp_build_command("g++", output, exe) if cpp else codon_build_command("codon", output, exe)
    subprocess.run(command, check=True, timeout=60)


def measure(work, target, versions, repeat, name, source, data):
    original = work / "original.py"
    original.write_text(source)
    path = work / "input.txt"
    path.write_text(data)
    with path.open("rb") as stream:
        expected = subprocess.check_output(["pypy3", original], stdin=stream, timeout=30)
    times = {}
    for label, directory in versions.items():
        exe = work / label
        build(directory, target, original, exe)
        times[exe] = []
    # Warm up once, then alternate the order so neither version always goes first.
    for trial in range(repeat + 1):
        for exe in (reversed(times) if trial % 2 else times):
            with path.open("rb") as stream:
                start = perf_counter()
                actual = subprocess.check_output([exe], stdin=stream, timeout=30)
                elapsed = perf_counter() - start
            if actual != expected:
                raise SystemExit(f"{name} ({exe.name}) output {actual!r}, expected {expected!r}")
            if trial:
                times[exe].append(elapsed * 1000)
    results = [f"{exe.name} {median(samples):.1f} ms" for exe, samples in times.items()]
    print(f"{target} {name:10} " + "  ".join(results), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=("codon", "cpp"), default="codon")
    parser.add_argument("--baseline", type=Path, help="directory containing another version of the converter")
    parser.add_argument("--repeat", type=int, default=5)
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be positive")
    versions = {"baseline": args.baseline} if args.baseline else {}
    versions["current"] = ROOT.parent
    with TemporaryDirectory() as directory:
        for case in cases():
            measure(Path(directory), args.target, versions, args.repeat, *case)


if __name__ == "__main__":
    main()
