import ast
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from pypy_to_codon import convert_source


CLI = Path(__file__).with_name("pypy_to_codon.py")


class ConversionTest(unittest.TestCase):
    def test_preserves_comments_and_utf8_offsets(self):
        original = '''#!/usr/bin/env pypy3
"""提出用"""
from sys import (
    stdin as source,  # 入力
    setrecursionlimit as limit,
)
名前 = "点数"; read = source.readline  # 一行読む
limit(1000000)
'''
        converted, warnings = convert_source(original)
        self.assertEqual(ast.get_docstring(ast.parse(converted)), "提出用")
        self.assertTrue(converted.startswith("#!/usr/bin/env pypy3\n"))
        self.assertIn("# 入力\nfrom sys import stdin as source", converted)
        self.assertIn('名前 = "点数"; read = (lambda', converted)
        self.assertIn("# 一行読む", converted)
        self.assertEqual([warning.line for warning in warnings], [5])

    def test_does_not_rewrite_ambiguous_module_names(self):
        originals = (
            "import math\ndef f(math):\n    return math.isqrt(9)\n",
            "import math\nmath.isqrt = abs\nprint(math.isqrt(-4))\n",
        )
        for source in originals:
            with self.subTest(source=source):
                self.assertEqual(convert_source(source), (source, []))

    def test_inserts_helpers_after_a_docstring_with_a_semicolon(self):
        converted, _ = convert_source('"docs"; from math import isqrt\nprint(isqrt(9))\n')
        tree = ast.parse(converted)
        self.assertEqual(ast.get_docstring(tree), "docs")
        self.assertIsInstance(tree.body[1], ast.FunctionDef)

    def test_reports_large_powers_and_shifts_in_original_source(self):
        original = "a = 10**100\nb = -(1 << 63)\nc = 1 << 500\n"
        converted, warnings = convert_source(original)
        self.assertEqual(converted, original)
        self.assertEqual([warning.line for warning in warnings], [1, 3])

    def test_keeps_cache_decorators_that_expose_cache_methods(self):
        source = "from functools import cache\n@cache\ndef f(x):\n    return x\nf.cache_clear()\n"
        converted, warnings = convert_source(source)
        self.assertEqual(converted, source)
        self.assertEqual([warning.line for warning in warnings], [1])

    def test_discards_only_unreferenced_defaultdict_list(self):
        original = "from collections import defaultdict as d\nprev = d(list)  # old scratch variable\nprint(5)\n"
        converted, warnings = convert_source(original)
        self.assertIn("pass  # old scratch variable", converted)
        self.assertEqual([warning.line for warning in warnings], [2])
        for use in ("print(prev)", 'print(globals()["prev"])'):
            used = original + use + "\n"
            self.assertEqual(convert_source(used), (used, []))

    def test_relaxes_a_string_annotation_when_an_input_helper_returns_a_list(self):
        original = "def li(): return list(map(int, input().split()))\ndef first(S: str): return S[0]\nA = li()\nprint(first(A))\n"
        converted, warnings = convert_source(original)
        self.assertIn("def first(S): return S[0]", converted)
        self.assertEqual([warning.line for warning in warnings], [2])

    def test_keeps_string_annotations_for_strings_and_ambiguous_list_factories(self):
        original = "def first(S: str): return S[0]\n"
        for use in ('print(first("abc"))\n',
                    'def values(): return list((yield "a"))\nprint(first(values()))\n',
                    'list = str\nprint(first(list("abc")))\n'):
            source = original + use
            with self.subTest(source=source):
                self.assertEqual(convert_source(source), (source, []))


@unittest.skipUnless(shutil.which("codon") and shutil.which("pypy3"), "requires Codon and PyPy")
class VerificationTest(unittest.TestCase):
    def run_cli(self, source, *samples):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            original = root / "original.py"
            original.write_text(source, encoding="utf-8")
            generated = root / "converted.py"
            command = [sys.executable, str(CLI), str(original), "-o", str(generated)]
            for i, data in enumerate(samples):
                case = root / f"sample{i}.in"
                case.write_bytes(data)
                command.extend(("--test-input", str(case)))
            result = subprocess.run(command, capture_output=True, text=True, timeout=60)
            self.assertEqual(original.read_text(encoding="utf-8"), source)
            self.assertTrue(generated.is_file())
            return result

    def test_pipe_input_and_repeated_comparison(self):
        source = '''from sys import stdin
from itertools import pairwise
from math import comb, isqrt, perm
input = stdin.buffer.readline
first = input(1).decode()
rest = input().strip().decode("utf-8")
print(first, rest, sum(map(int, stdin.buffer.read().split())))
print(repr(stdin.readline()), list(pairwise([1, 2, 3])))
print(comb(66, 33), isqrt(9223372036854775807), perm(5, 2))
x = -9223372036854775807 - 1
print(x.bit_count(), x.bit_length())
'''
        result = self.run_cli(source, b"hello\n1 2 3", b"foo\n" + b"42 " * 24000)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr.count("標準出力が一致"), 2)

    def test_mismatch_fails_with_generated_source_available(self):
        result = self.run_cli('print(b"abc"[0])\n', b"")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("標準出力が不一致", result.stderr)

    def test_run_length_compression_with_lists_and_strings(self):
        source = '''def li(): return list(map(int, input().split()))
def rle(S: str):
    result = []
    previous = S[0]
    count = 1
    it = iter(S)
    next(it)
    for value in it:
        if value == previous:
            count += 1
        else:
            result.append((previous, count))
            previous = value
            count = 1
    result.append((previous, count))
    return result
A = li()
print(rle(A))
print(rle("aaabc"))
'''
        result = self.run_cli(source, b"1\n", b"1 1 2 2 1 3 3\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr.count("標準出力が一致"), 2)

    def test_unpack_checks_length_and_iterator_print_preserves_order(self):
        source = '''from functools import lru_cache as memo
import sys

@memo(
    maxsize=None
)
def ways(n, k):
    if n == 0: return k
    return ways(n - 1, k) + ways(n - 1, k)

def values(n):
    for i in range(n):
        print(i, end="")
        yield i

n, k = map(int, input().split())
try:
    a, b = map(int, values(n))
except ValueError:
    print("length")
else:
    print(*(a, "tag"), sep=":", file=sys.stdout)
    print(*range(0), end=None, sep=None, file=None)
    print(*map(int, values(k)), sep=":")
    print(ways(n, k))
'''
        result = self.run_cli(source, b"1 4\n", b"2 4\n", b"200 4\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr.count("標準出力が一致"), 3)


if __name__ == "__main__":
    unittest.main()
