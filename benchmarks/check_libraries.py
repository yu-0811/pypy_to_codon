"""Compile and compare submissions that use the bundled library implementations."""
import subprocess
import sys

from benchmarks.run import yuuut_tasks
from pypy_ir import Program


def main():
    tasks = yuuut_tasks()
    for target in ("cpp", "codon"):
        selected = []
        for task, (source, _) in tasks.items():
            plan = Program(source.read_text(encoding="utf-8"), str(source), target=target).libraries
            if not (plan.classes or plan.functions):
                continue
            # These function-only submissions also fail without substitution:
            # ternary_search_float has defaults and vec_mul takes a nested list.
            if target == "cpp" and not plan.classes and task in {"abc426_e_71581898", "abc458_f_80360275"}:
                print(f"SKIP {task} (unsupported C++ function parameters)", flush=True)
                continue
            selected.append(task)
        if not selected:
            raise SystemExit(f"No library submissions recognized for {target}")
        subprocess.run([sys.executable, "-m", "benchmarks.run", "--yuuut", "--target", target,
                        "-j", "2", *selected], check=True)


if __name__ == "__main__":
    main()
