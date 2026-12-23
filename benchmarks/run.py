"""Compare converted AtCoder or Library Checker submissions with PyPy."""

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import re
import subprocess
import sys
import tokenize
from tempfile import TemporaryDirectory

from benchmarks.boundaries import BOUNDARIES
from pypy_to_codon import build, codon_build_command, convert_with_locations, cpp_build_command, decode_source


ROOT = Path(__file__).resolve().parent
ANSI_ESCAPE = re.compile(rb"\x1b\[[0-9;]*m")


def run(command, data=b""):
    result = subprocess.run(command, input=data, capture_output=True, timeout=30, cwd=ROOT)
    if result.returncode:
        details = ANSI_ESCAPE.sub(b"", result.stderr + result.stdout).decode("utf-8", errors="replace")
        raise ValueError(f"{Path(command[0]).name}: exit {result.returncode}\n{details.rstrip()}")
    return result.stdout


def valid_majority_line(data, output):
    # ABC422 E picks random pairs. Different lines or multiples of the
    # same coefficients can all be correct for the same set of points.
    tokens = output.split()
    if len(tokens) != 4 or tokens[0] != b"Yes":
        return False
    a, b, c = map(int, tokens[1:])
    if (a == b == 0) or max(abs(a), abs(b), abs(c)) > 10**18:
        return False
    n, *coords = map(int, data.split())
    return 2 * sum(a * x + b * y + c == 0 for x, y in zip(coords[::2], coords[1::2])) > n


def check(task, original, cases, pypy, compiler, work, target):
    cpp = target == "cpp"
    language = "C++" if cpp else "Codon"
    with TemporaryDirectory(dir=work, prefix=f"{task}-") as directory:
        temporary = Path(directory)
        converted = temporary / (task + (".cpp" if cpp else ".py"))
        executable = temporary / "submission"
        source = decode_source(original.read_bytes(), keep_cookie=True)
        conversion = convert_with_locations(source, str(original), target=target)
        converted.write_bytes(conversion.source.encode("utf-8"))
        # The Codon submission using class SortedSet[T] requires Python
        # 3.12+ syntax, which the PyPy 3.11 reference cannot parse.
        reference = pypy
        if original.parent == ROOT / "yuuut" / "solutions" and any(
                getattr(stmt, "type_params", ()) for stmt in ast.parse(source).body):
            reference = sys.executable
        expected_outputs = []
        for number, (label, data, expected) in enumerate(cases, 1):
            actual = run([reference, str(original)], data)
            if expected is not None and actual.split() != expected.split():
                raise ValueError(f"{label} {number}: reference output {actual[:200]!r}, expected {expected[:200]!r}")
            expected_outputs.append(actual)
        command = (cpp_build_command if cpp else codon_build_command)(compiler, converted, executable)
        build(command, language, converted, ROOT, 30, conversion, original)
        for number, ((label, data, _), expected) in enumerate(zip(cases, expected_outputs), 1):
            actual = run([str(executable)], data)
            if task.startswith("abc422_e_") and expected.split() != [b"No"]:
                if valid_majority_line(data, expected) and valid_majority_line(data, actual):
                    continue
            elif actual == expected:
                continue
            raise ValueError(f"{label} {number}: {language} output {actual[:200]!r}, reference output {expected[:200]!r}")


def uses_excluded_heap(source):
    # Keep other solutions to the same problem, including newly added ones.
    data = source.read_bytes()
    if b"TupleHeap" not in data:
        return False
    try:
        tree = ast.parse(data, filename=str(source))
    except SyntaxError:
        return False  # Let check() report the original syntax error.
    return any(isinstance(node, ast.ClassDef) and node.name in {"TupleHeap", "PackedTupleHeap"}
               for node in ast.walk(tree))


def library_checker_tasks(directory):
    inputs = json.loads((ROOT / "library_checker_inputs.json").read_text(encoding="utf-8"))
    tasks = {}
    for source in sorted(directory.resolve().glob("*/*.test.py")):
        if uses_excluded_heap(source):
            continue
        with source.open(encoding="utf-8") as stream:
            header = stream.readline().strip()
        problem = header.removeprefix("# verification-helper: PROBLEM https://judge.yosupo.jp/problem/")
        task = source.name.removesuffix(".test.py")
        if task in tasks:
            raise ValueError(f"duplicate submission ID: {task}")
        if not inputs.get(problem):
            raise ValueError(f"{source}: missing Library Checker samples for {problem}")
        tasks[task] = source, [("example", data.encode(), None) for data in inputs[problem]]
    if not tasks:
        raise ValueError(f"{directory}: no */*.test.py submissions found")
    return tasks


def yuuut_tasks():
    directory = ROOT / "yuuut"
    rows = json.loads((directory / "submissions.json").read_text(encoding="utf-8"))
    inputs = json.loads((directory / "inputs.json").read_text(encoding="utf-8"))
    # Include locally added submissions even before their metadata is imported.
    solutions = directory / "solutions"
    names = {f"{row['problem_id']}_{row['id']}" for row in rows if row["language"].startswith("Python")}
    names.update(p.stem for p in solutions.glob("*.py") if re.fullmatch(r"\w+_\d+", p.stem))
    tasks = {}
    for task in sorted(names):
        problem = task.rsplit("_", 1)[0]
        source = solutions / f"{task}.py"
        if uses_excluded_heap(source):
            continue
        if not inputs.get(problem):
            raise ValueError(f"{source}: missing AtCoder samples for {problem}")
        label = {"abc466_c": "interactive replay", "ahc063_a": "smoke test"}.get(problem, "sample")
        tasks[task] = source, [(label, data.encode(), None) for data in inputs[problem]]
    return tasks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", nargs="*", help="task IDs to check, default is all tasks")
    parser.add_argument("-j", "--jobs", type=int, default=2, help="number of concurrent builds")
    parser.add_argument("--pypy", default="pypy3", help="PyPy executable")
    parser.add_argument("--target", choices=("codon", "cpp"), default="codon", help="translation target")
    parser.add_argument("--codon", default="codon", help="Codon executable")
    parser.add_argument("--cxx", default="g++", help="GNU C++20 compiler")
    suite = parser.add_mutually_exclusive_group()
    suite.add_argument("--library-checker", type=Path, metavar="DIR",
                       help="check submissions in library-checker-submitcode using official example inputs")
    suite.add_argument("--yuuut", action="store_true", help="check YuuuT's AtCoder Python submissions")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    if args.library_checker or args.yuuut:
        try:
            submissions = yuuut_tasks() if args.yuuut else library_checker_tasks(args.library_checker)
        except (ValueError, OSError) as error:
            parser.error(str(error))
    else:
        samples = json.loads((ROOT / "samples.json").read_text(encoding="utf-8"))
        submissions = {task: (ROOT / "solutions" / f"{task}.py",
                              [("sample", case["input"].encode(), case["output"].encode()) for case in cases])
                       for task, cases in samples.items()}
    tasks = list(dict.fromkeys(args.tasks or submissions))
    unknown = sorted(set(tasks) - submissions.keys())
    if unknown:
        parser.error(f"unknown tasks: {', '.join(unknown)}")
    if not tasks:
        parser.error("no tasks to check")
    pypy = str(Path(args.pypy).resolve()) if "/" in args.pypy else args.pypy
    compiler = args.cxx if args.target == "cpp" else args.codon
    if "/" in compiler:
        compiler = str(Path(compiler).resolve())
    passed_tasks = passed_cases = 0
    with TemporaryDirectory(prefix="pypy-codon-benchmark-") as work, ThreadPoolExecutor(args.jobs) as pool:
        futures = {}
        for task in tasks:
            original, cases = submissions[task]
            if not args.library_checker and not args.yuuut:
                boundary_input, boundary_output = BOUNDARIES[task]()
                cases.append(("boundary", boundary_input.encode(), boundary_output.encode()))
            future = pool.submit(check, task, original, cases, pypy, compiler, work, args.target)
            futures[future] = (task, len(cases))
        for future in as_completed(futures):
            task, count = futures[future]
            try:
                future.result()
            except (OSError, ValueError, SyntaxError, tokenize.TokenError, subprocess.TimeoutExpired) as error:
                print(f"FAIL {task}\n{error}", flush=True)
            else:
                passed_tasks += 1
                passed_cases += count
                print(f"PASS {task} ({count} cases)", flush=True)
    print(f"{passed_tasks}/{len(tasks)} tasks, {passed_cases} passing cases", flush=True)
    return int(passed_tasks != len(tasks))


if __name__ == "__main__":
    raise SystemExit(main())
