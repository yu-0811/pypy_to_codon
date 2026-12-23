"""Compile and compare submissions that use the bundled library implementations."""
import subprocess
import sys

from benchmarks.run import yuuut_tasks
from pypy_ir import Program


def main():
    tasks = yuuut_tasks()
    for target in ("cpp", "codon"):
        selected = [task for task, (source, _) in tasks.items()
                    if Program(source.read_text(encoding="utf-8"), str(source), target=target).libraries.classes]
        if not selected:
            raise SystemExit(f"No library submissions recognized for {target}")
        subprocess.run([sys.executable, "-m", "benchmarks.run", "--yuuut", "--target", target,
                        "-j", "2", *selected], check=True)


if __name__ == "__main__":
    main()
