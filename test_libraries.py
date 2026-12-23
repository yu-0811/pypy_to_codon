import ast
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from pypy_to_codon import convert_with_locations


def submission(task):
    return (Path(__file__).parent / "benchmarks/yuuut/solutions" / (task + ".py")).read_text(encoding="utf-8")


def definition(task, name):
    source = submission(task)
    cls = next(n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name == name)
    return ast.get_source_segment(source, cls) + "\n"


UNION = definition("abc177_d_76889045", "UnionFind")
SEG = definition("abc435_f_71516021", "segtree")


class LibraryTest(unittest.TestCase):
    def test_reviewed_definition_and_source_mapping(self):
        source = "# 日本語\n" + UNION + "uf = UnionFind(4)\nprint(uf.union(1, 2))\n"
        for target in ("codon", "cpp"):
            with self.subTest(target=target):
                result = convert_with_locations(source, target=target)
                lines = result.source.split("\n")
                self.assertEqual(len(lines), len(result.line_map))
                self.assertIn("competitive-programming-library", result.source)
                self.assertIn("class UnionFind()", result.source)  # original source comment
                generated = "v_uf.union_" if target == "cpp" else "print(uf.union"
                index = next(i for i, line in enumerate(lines)
                             if generated in line and not line.startswith(("#", "//")))
                self.assertEqual(result.line_map[index], len(source.splitlines()))
                self.assertEqual(result.original_lines, source.split("\n"))

    def test_edited_class_is_not_replaced(self):
        source = UNION.replace("return self.parents[x]", "return 123") + "uf = UnionFind(3)\n"
        result = convert_with_locations(source)
        self.assertNotIn("competitive-programming-library", result.source)
        self.assertTrue(any("登録版" in d.message for d in result.diagnostics))
        with self.assertRaises(SyntaxError):
            convert_with_locations(source, target="cpp")

    def test_unused_and_rebound_classes(self):
        for target in ("codon", "cpp"):
            result = convert_with_locations(SEG + "print(1)\n", target=target)
            self.assertNotIn("competitive-programming-library", result.source)
        for suffix in ("UnionFind = int\n", "alias = UnionFind\n", "print(globals())\n"):
            self.assertNotIn("competitive-programming-library", convert_with_locations(UNION + suffix).source)
        source = UNION + "uf = UnionFind(4)\nprint(uf.parents)\n"
        self.assertNotIn("competitive-programming-library", convert_with_locations(source).source)

    def test_sorted_dependencies_are_inlined_once(self):
        source = """import math
from bisect import bisect_left, bisect_right
from typing import Generic, Iterable, Iterator, TypeVar
T = TypeVar('T')
""" + definition("abc441_e_72547273", "SortedMultiset") + """
T = TypeVar('T')
""" + definition("abc449_e_74103152", "SortedSet") + """
s = SortedSet([2, 1, 1])
m = SortedMultiset([2, 1, 1])
print(s[-1], m.index_right(1), 1 in s)
"""
        result = convert_with_locations(source, target="cpp")
        self.assertEqual(result.source.count("struct SortedMultiset "), 1)
        self.assertEqual(result.source.count("struct SortedSet "), 1)
        self.assertIn("v_m.index_right", result.source)
        self.assertNotIn('#include "', result.source)
        self.assertIn("v_s.contains", result.source)

    def test_codon_dependencies_and_columns(self):
        result = convert_with_locations(submission("abc438_d_72019320"))
        self.assertEqual(result.source.count("def _p2c_library_bit_length("), 1)
        result = convert_with_locations(submission("abc483_c_80725586"))
        self.assertIn("_tuple_segtree_static", result.source)
        self.assertNotIn("\nCOLUMN_TYPES =", result.source)

    def test_standalone_program(self):
        source = UNION + SEG + """
uf = UnionFind(4)
uf.union(0, 2)
def plus(x, y): return x + y
s = segtree([1, 3, 5], plus, 0)
s.set(1, uf.size(2))
print(s.prod(0, 3), uf.isSame(0, 2), s.get(1))
"""
        with TemporaryDirectory() as folder:
            for target, compiler, flags in (("cpp", "g++", ["-std=gnu++20", "-O2"]),
                                             ("codon", "codon", ["build", "--release"])):
                with self.subTest(target=target):
                    if not shutil.which(compiler):
                        self.skipTest(f"requires {compiler}")
                    path = Path(folder) / ("test.cpp" if target == "cpp" else "test.py")
                    path.write_text(convert_with_locations(source, target=target).source, encoding="utf-8")
                    exe = Path(folder) / target
                    subprocess.run([compiler, *flags, path, "-o", exe], check=True, capture_output=True)
                    self.assertEqual(subprocess.check_output([exe]), b"8 True 2\n")
