"""Convert independent AtCoder submissions and check them against judge samples."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from benchmarks.boundaries import BOUNDARIES


ROOT = Path(__file__).resolve().parent
ANSI_ESCAPE = re.compile(rb"\x1b\[[0-9;]*m")


def run(command, data=b""):
    result = subprocess.run(command, input=data, capture_output=True, timeout=30, cwd=ROOT)
    if result.returncode:
        details = ANSI_ESCAPE.sub(b"", result.stderr + result.stdout).decode("utf-8", errors="replace")
        raise ValueError(f"{Path(command[0]).name}: exit {result.returncode}\n{details.rstrip()}")
    return result.stdout


def check(task, cases, pypy, codon, work):
    original = ROOT / "solutions" / f"{task}.py"
    with TemporaryDirectory(dir=work, prefix=f"{task}-") as directory:
        temporary = Path(directory)
        converted = temporary / f"{task}.py"
        executable = temporary / "submission"
        run([sys.executable, "-B", str(ROOT.parent / "pypy_to_codon.py"), str(original), "-o", str(converted)])
        expected_outputs = []
        for number, (label, data, expected) in enumerate(cases, 1):
            actual = run([pypy, str(original)], data)
            if actual.split() != expected.split():
                raise ValueError(f"{label} {number}: PyPy output {actual[:200]!r}, expected {expected[:200]!r}")
            expected_outputs.append(actual)
        run([codon, "build", "--release", "--color=false", "-o", str(executable), str(converted)])
        for number, ((label, data, _), expected) in enumerate(zip(cases, expected_outputs), 1):
            actual = run([str(executable)], data)
            if actual != expected:
                raise ValueError(f"{label} {number}: Codon output {actual[:200]!r}, PyPy output {expected[:200]!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", nargs="*", help="task IDs to check, default is all tasks")
    parser.add_argument("-j", "--jobs", type=int, default=2, help="number of concurrent builds")
    parser.add_argument("--pypy", default="pypy3", help="PyPy executable")
    parser.add_argument("--codon", default="codon", help="Codon executable")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    samples = json.loads((ROOT / "samples.json").read_text(encoding="utf-8"))
    tasks = list(dict.fromkeys(args.tasks or samples))
    unknown = sorted(set(tasks) - samples.keys())
    if unknown:
        parser.error(f"unknown tasks: {', '.join(unknown)}")
    if not tasks:
        parser.error("no tasks to check")
    pypy = str(Path(args.pypy).resolve()) if "/" in args.pypy else args.pypy
    codon = str(Path(args.codon).resolve()) if "/" in args.codon else args.codon
    passed_tasks = passed_cases = 0
    with TemporaryDirectory(prefix="pypy-codon-benchmark-") as work, ThreadPoolExecutor(args.jobs) as pool:
        futures = {}
        for task in tasks:
            cases = [("sample", sample["input"].encode(), sample["output"].encode()) for sample in samples[task]]
            boundary_input, boundary_output = BOUNDARIES[task]()
            cases.append(("boundary", boundary_input.encode(), boundary_output.encode()))
            futures[pool.submit(check, task, cases, pypy, codon, work)] = (task, len(cases))
        for future in as_completed(futures):
            task, count = futures[future]
            try:
                future.result()
            except (OSError, ValueError, SyntaxError, subprocess.TimeoutExpired) as error:
                print(f"FAIL {task}\n{error}", flush=True)
            else:
                passed_tasks += 1
                passed_cases += count
                print(f"PASS {task} ({count} cases)", flush=True)
    print(f"{passed_tasks}/{len(tasks)} tasks, {passed_cases} passing cases", flush=True)
    return int(passed_tasks != len(tasks))


if __name__ == "__main__":
    raise SystemExit(main())
