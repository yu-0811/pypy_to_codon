import ast
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import update_libraries
from pypy_libraries import catalog, fingerprint

from pypy_to_codon import convert_with_locations


def submission(task):
    return (Path(__file__).parent / "benchmarks/yuuut/solutions" / (task + ".py")).read_text(encoding="utf-8")


def definition(task, name):
    source = submission(task)
    cls = next(n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name == name)
    return ast.get_source_segment(source, cls) + "\n"


def library_source(name):
    return (Path(__file__).parent / "benchmarks/libraries" / (name + ".py")).read_text(encoding="utf-8")


UNION = library_source("UnionFind")
SEG = definition("abc478_f_81231182", "segtree")
HASH = definition("abc484_c_81391515", "RollingHash")
MUTABLE_HASH = library_source("changeable_RollingHash")


class LibraryTest(unittest.TestCase):
    def test_reviewed_definition_and_source_mapping(self):
        source = "# 日本語\n" + UNION + "uf = UnionFind(4)\nprint(uf.union(1, 2))\n"
        for target in ("codon", "cpp"):
            with self.subTest(target=target):
                result = convert_with_locations(source, target=target)
                lines = result.source.split("\n")
                self.assertEqual(len(lines), len(result.line_map))
                self.assertIn("competitive-programming-library @", result.source)
                self.assertIn("class UnionFind:", result.source)  # original source comment
                generated = "v_uf.union_" if target == "cpp" else "print(uf.union"
                index = next(i for i, line in enumerate(lines)
                             if generated in line and not line.startswith(("#", "//")))
                self.assertEqual(result.line_map[index], len(source.splitlines()))
                self.assertEqual(result.original_lines, source.split("\n"))

    def test_edited_class_is_not_replaced(self):
        source = UNION.replace("return s._count", "return 123") + "uf = UnionFind(3)\n"
        result = convert_with_locations(source)
        self.assertNotIn("competitive-programming-library @", result.source)
        self.assertTrue(any("登録版" in d.message for d in result.diagnostics))
        with self.assertRaises(SyntaxError):
            convert_with_locations(source, target="cpp")

    def test_unused_and_rebound_classes(self):
        for target in ("codon", "cpp"):
            result = convert_with_locations(SEG + "print(1)\n", target=target)
            self.assertNotIn("competitive-programming-library @", result.source)
        for suffix in ("UnionFind = int\n", "alias = UnionFind\n", "print(globals())\n"):
            self.assertNotIn("competitive-programming-library @", convert_with_locations(UNION + suffix).source)
        source = UNION + "uf = UnionFind(4)\nprint(uf.p)\n"
        self.assertNotIn("competitive-programming-library @", convert_with_locations(source).source)

    def test_sorted_dependencies_are_inlined_once(self):
        source = library_source("SortedMultiset") + library_source("SortedSet") + """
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
        result = convert_with_locations(library_source("LazySegtree") + """
def add(x, y): return x + y
seg = lazy_segtree([0], add, 0, add, add, 0)
""")
        self.assertEqual(result.source.count("def _p2c_library_bit_length("), 1)
        result = convert_with_locations(library_source("TupleSegtree") + """
def op(a, b): return (a[0] + b[0], a[1] + b[1])
seg = TupleSegtree([(1, 2)], op, (0, 0), Columns2)
""")
        self.assertIn("_tuple_segtree_static", result.source)
        self.assertEqual(result.source.count("\nclass Columns2:"), 1)

    def test_rolling_hash_modulus_selection(self):
        for name, library in (("RollingHash", HASH), ("changeable_RollingHash", MUTABLE_HASH)):
            for args in ('"abc"', '"abc", 17', 'S="abc", mod=(1 << 61) - 1',
                         '"abc", 17, 2**61 - 1', '"abc", mod=MOD', '"abc", mod=mod', '"abc", mod=2305843009213693951'):
                with self.subTest(name=name, args=args):
                    source = library + f'\nMOD = (1 << 61) - 1\nmod = 2**61 - 1\nh = {name}({args})\nprint(h.get_hash(0, 3))\n'
                    result = convert_with_locations(source)
                    self.assertEqual(result.source.count("\ndef _rolling_hash_mul_add("), 1)
                    self.assertEqual(len(result.source.split("\n")), len(result.line_map))
            for args in ('"abc", 17, 998244353', '"abc", mod=int(input())', '"abc", mod=MOD', '*args'):
                with self.subTest(name=name, args=args):
                    source = library + f'\nMOD = 998244353\nh = {name}({args})\n'
                    self.assertNotIn("\ndef _rolling_hash_mul_add(", convert_with_locations(source).source)

    @unittest.skipUnless(shutil.which("codon"), "requires Codon")
    def test_rolling_hash_shared_helpers_and_custom_modulus(self):
        source = MUTABLE_HASH + "\n" + HASH + """
text = "$A012abcxyz"
a = RollingHash(text)
b = changeable_RollingHash(text, mod=2**61-1)
custom = RollingHash(text, 567, 998244353)
for i in range(len(text)):
    print(a.get_hash(i, len(text)), b.get_hash(i, len(text)), custom.get_hash(i, len(text)))
b.change(3, "!")
print(b.get_hash(1, 8))
print(RollingHash(S=text, base=17).get_hash(0, 8))
"""
        converted = convert_with_locations(source)
        self.assertEqual(converted.source.count("\ndef _rolling_hash_mul_add("), 1)
        self.assertIn('a = _p2c_RollingHash(text)', converted.source)
        self.assertIn('custom = RollingHash(text, 567, 998244353)', converted.source)
        self.assertNotIn("\nfrom algorithm_library", converted.source)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "hash.py"
            path.write_text(converted.source, encoding="utf-8")
            original = source.replace("from algorithm_library.python.data_structure.Segtree import segtree", SEG)
            expected = subprocess.check_output([sys.executable, "-c", original])
            self.assertEqual(subprocess.check_output(["codon", "run", path]), expected)

    def test_tuple_lazy_segtree(self):
        library = library_source("TupleLazySegtree")
        source = library + """
def op(a, b):
    return (a[0]+b[0], a[1]+b[1], 0, 0, 0)
def mp(f, a):
    return (a[0], a[1]+f*a[0], 0, 0, 0)
def comp(f, g):
    return f + g
v = [(1, i, 0, 0, 0) for i in range(4)]
seg = TupleLazySegtree(v, op, (0,0,0,0,0), mp, comp, 0, Columns5)
seg.apply(0, 4, 3)
seg.apply(1, 3, 2)
print(seg.prod(1, 4)[1])
"""
        result = convert_with_locations(source)
        self.assertIn("\nclass TupleLazySegtree:", result.source)
        self.assertNotIn("\nclass Columns", result.source)
        self.assertIn("mp, comp, 0, 5)", result.source)
        for arg in ("columns=Columns5", "None, Columns6", "lazy_columns=Columns2"):
            converted = convert_with_locations(source.replace(", Columns5)", ", " + arg + ")"))
            self.assertIn("_p2c_library_bit_length", converted.source)
        for changed in (source.replace("s.e = [e[4]]", "s.e = [e[0]]"),
                        source + "alias = Columns5\n", source + "print(seg.pend)\n"):
            self.assertNotIn("_p2c_library_bit_length", convert_with_locations(changed).source)
        cpp = convert_with_locations(source, target="cpp").source
        self.assertIn("struct TupleLazySegtree", cpp)
        self.assertNotIn('#include "', cpp)
        self.check_program(source.replace("print(seg.prod(1, 4)[1])", """
idx = 1
print(seg.prod(1, 4)[idx])

def add(x, y): return x + y
def scale(f, x): return f[0] * x
def compose(f, g): return (f[0] * g[0], 0)
s = TupleLazySegtree([1, 2, 3], add, 0, scale, compose, (1, 0), lazy_columns=Columns2)
s.apply(0, 3, (3, 0))
s.apply_point(2, (2, 0))
print(s.prod(1, 3))
"""), b"19\n24\n")

    def test_comb_and_small_comb(self):
        source = library_source("modComb") + """
a = Comb(4, 35)
b = SmallComb(4, 35)
print(a.C(4, 2), a.H(2, 3), b.nCk(9, 3))
c = Comb(40, 4294967291)
d = SmallComb(10, 4294967291)
print(c.C(40, 20), d.nCk(4000000000, 10), d.nCk(3, 4))
"""
        codon = convert_with_locations(source).source
        self.assertEqual(codon.count("def _comb_mul("), 1)
        self.assertIn("class SmallComb:", codon)
        cpp = convert_with_locations(source, target="cpp").source
        self.assertEqual(cpp.count("struct Comb {"), 1)
        self.check_program(source, subprocess.check_output([sys.executable, "-c", source]))

    def test_discovery_and_target_specific_replacement(self):
        # Neither the module name nor the public names occur in the converter.
        source = """class CounterBox:
    def __init__(self, x):
        self.value = x
    def read(self):
        return self.value

def increment(n):
    return n + 1
"""
        codon = source.replace("return n + 1", "return _next(n)") + """
def _next(n):
    return n + 1
print("example")
"""
        cpp = """#include "../common/increment.cpp"
struct CounterBox {
    long long value;
    explicit CounterBox(long long x) : value(x) {}
    long long read() const { return value; }
};
long long increment(long long n) { return bump(n); }
"""
        with TemporaryDirectory() as folder:
            repo = Path(folder)
            files = {"python/ds/boxes.py": source, "codon/ds/boxes.py": codon,
                     "cpp-from-py/ds/boxes.cpp": cpp,
                     "cpp-from-py/common/increment.cpp": "long long bump(long long v) { return v+1; }",
                     "python/nested/only.py": "def twice(x): return 2*x",
                     "codon/nested/only.py": "def twice(x): return x+x",
                     "python/unpaired.py": "class Missing: pass"}
            # Only definitions in this checkout may enter the catalog.
            for path, name in (("graph/UnionFind", "UnionFind"), ("math/modComb", "Comb"),
                               ("data_structure/TupleLazySegtree", "TupleLazySegtree")):
                for lang in ("python", "codon"):
                    files[f"{lang}/{path}.py"] = f"class {name}: pass"
            for file, content in files.items():
                path = repo / "algorithm_library" / file
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            for args in (["init", "-q"], ["add", "algorithm_library"],
                         ["-c", "user.name=test", "-c", "user.email=test@example.org", "commit", "-qm", "fixture"]):
                subprocess.run(["git", "-C", repo, *args], check=True)
            catalog_path = repo / "catalog.json"
            with patch.object(update_libraries, "CATALOG", catalog_path):
                update_libraries.generate(repo, latest=True)
                expected = catalog_path.read_bytes()
                update_libraries.generate(repo)
                self.assertEqual(catalog_path.read_bytes(), expected)
            data = json.loads(expected)
            for name in ("UnionFind", "Comb", "TupleLazySegtree"):
                node = ast.parse(f"class {name}: pass").body[0]
                self.assertEqual(data["classes"][name]["versions"], [fingerprint(node)])
            self.assertNotIn("Columns2", data["classes"])
            self.assertNotIn("Missing", data["classes"])
            self.assertNotIn("file", data["functions"]["twice"])
            self.assertIn("module", data["functions"]["twice"])
            with patch("pypy_libraries.catalog", return_value=data), patch("pypy_to_cpp.catalog", return_value=data):
                program = source + "\nb = CounterBox(8)\nprint(increment(b.read()))\n"
                for target in ("codon", "cpp"):
                    result = convert_with_locations(program, target=target)
                    if target == "codon":
                        self.assertIn("def _next(n):", result.source)
                        self.assertNotIn('print("example")', result.source)
                    else:
                        self.assertEqual(result.source.count("long long bump("), 1)
                        self.assertNotIn('#include "', result.source)
                    self.assertEqual(len(result.line_map), len(result.source.split("\n")))
                changed = source.replace("return n + 1", "return n - 1") + "print(increment(1))\n"
                self.assertNotIn("def _next(n):", convert_with_locations(changed).source)

    def test_discovered_graph_and_tree_implementations(self):
        data = catalog()
        for name in ("BIT", "LCA", "WaveletMatrix", "PotentialUnionFind"):
            self.assertIn("module", data["classes"][name])
            self.assertIn("file", data["classes"][name])
        self.assertIn("module", data["functions"]["scc_dag"])
        self.assertIn("file", data["functions"]["scc_dag"])
        for name in ("Comb", "SmallComb", "TupleLazySegtree"):
            self.assertIn("module", data["classes"][name])
            self.assertIn("file", data["classes"][name])

    @unittest.skipUnless(shutil.which("codon"), "requires Codon")
    def test_codon_lca_edge_iterables(self):
        source = "\n".join(catalog()["codon"]["graph/LCA/LCA"]) + """
edges = (map(int, row.split()) for row in ["0 1", "1 2"])
print(LCA(3, edges).jump(0, 2, 1))
print(LCA(3, [(0, 1), (1, 2)]).jump(0, 2, 1))
print(LCA(3, [[0, 1], [1, 2]]).jump(0, 2, 1))
"""
        with TemporaryDirectory() as folder:
            path = Path(folder) / "lca.py"
            path.write_text(source, encoding="utf-8")
            self.assertEqual(subprocess.check_output(["codon", "run", path]), b"1\n1\n1\n")

    def test_standalone_program(self):
        source = UNION + SEG + """
uf = UnionFind(4)
uf.union(0, 2)
def plus(x, y): return x + y
s = segtree([1, 3, 5], plus, 0)
s.set(1, uf.size(2))
print(s.prod(0, 3), uf.isSame(0, 2), s.get(1))
"""
        self.check_program(source, b"8 True 2\n")

    def check_program(self, source, expected):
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
                    self.assertEqual(subprocess.check_output([exe]), expected)
