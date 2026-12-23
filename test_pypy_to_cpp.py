import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from pypy_to_codon import convert_source, convert_with_locations
from pypy_ir import Program


ROOT = Path(__file__).resolve().parent
CLI = ROOT / "pypy_to_codon.py"


class CppTest(unittest.TestCase):
    def test_shared_analysis_respects_rebinding_and_shadowing(self):
        source = """import sys as system
from functools import lru_cache as memo
read = system.stdin.readline
def pair(): return map(int, read().split())
@memo(maxsize=None)
def f(x): return x
a, b = pair()
"""
        ir = Program(source)
        self.assertEqual(ir.input_integers, {"a", "b"})
        line = ir.split_integers(ir.no_arg_return(ir.tree.body[-1].value))
        self.assertEqual(ir.safe_path(line.func), "sys.stdin.readline")
        self.assertIsNotNone(ir.cache_reference(ir.tree.body[-2].decorator_list[0]))
        shadowed = Program(source + "memo = other\nmap = other\n")
        self.assertIsNone(shadowed.cache_reference(shadowed.tree.body[4].decorator_list[0]))
        self.assertIsNone(shadowed.split_integers(shadowed.tree.body[3].body[0].value))

    @unittest.skipUnless(shutil.which("g++"), "requires GNU C++20")
    def test_shared_tree_dp_and_memoization(self):
        source = """from functools import lru_cache as memo
@memo(None)
def ways(n):
    if n < 2: return 1
    return ways(n - 1) + ways(n - 2)
n = int(input())
graph = [[] for _ in range(n)]
for i in range(n - 1):
    a, b = map(int, input().split())
    graph[a].append(b)
    graph[b].append(a)
def dfs(v, p):
    dp = [1]
    for u in graph[v]:
        if u == p: continue
        child = dfs(u, v)
        dp[0] += child[0]
    return dp
print(dfs(0, -1)[0], ways(35))
"""
        for target in ("codon", "cpp"):
            result = convert_with_locations(source, target=target)
            self.assertTrue(any("木 DP" in item.message for item in result.diagnostics))
            self.assertEqual(len(result.line_map), len(result.source.split("\n")))
        self.assertNotIn("v_dfs(v_u", result.source)
        self.verify(source, ["1\n", "5\n0 1\n1 2\n0 3\n1 4\n"])

    @unittest.skipUnless(shutil.which("g++"), "requires GNU C++20")
    def test_aliased_imports_collections_and_early_exit(self):
        source = r'''from collections import defaultdict as groups
from itertools import accumulate as prefix
import bisect as bs
import sys as system
def read():
    "Read the next row"
    return map(int, system.stdin.readline().split())
def solve():
    n, *a = read()
    if n == 0: return print("empty")
    d = groups(list)
    for i in reversed(range(n)):
        d[a[i]].append(i)
    sums = list(prefix(a))
    print(bs.bisect_left(sums, 4), bs.bisect_right(sums, 4))
    for x in sorted(list(d.keys())):
        print(*d[x])
    print(*[i if i % 2 else "even" for i in range(n)])
solve()
system.exit(print("end", flush=True))
print("unreachable")
'''
        self.verify(source, ["0\n", "5 2 2 0 3 2\n"])

    def test_target_and_line_map(self):
        source = 'n = int(input())\r\na = [i * i for i in range(n)]\r\nprint(*a)'
        self.assertEqual(convert_source(source), convert_source(source, target="codon"))
        with self.assertRaises(ValueError):
            convert_source(source, target="unknown")
        result = convert_with_locations(source, target="cpp")
        self.assertTrue(result.source.startswith("// Converted by https://github.com/yu-0811/pypy_to_codon\n"))
        self.assertIn("// n = int(input())\n// a = [i * i for i in range(n)]\n// print(*a)\n", result.source)
        self.assertIn("#include <bits/stdc++.h>\nusing namespace std;", result.source)
        self.assertNotIn("py_floor_div", result.source)
        lines = result.source.split("\n")
        self.assertEqual(len(lines), len(result.line_map))
        self.assertIsNone(result.line_map[0])
        output = next(i for i, line in enumerate(lines, 1) if "push_back" in line)
        log = f"/tmp/converted.cpp:{output}:5: error: invalid expression"
        self.assertIn("入力 main.py:2: a = ", result.format_build_error(log, "converted.cpp", "main.py"))

    def test_unsupported_code_reports_location_and_preserves_output(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "answer.cpp"
            path.write_text("saved")
            result = subprocess.run([sys.executable, CLI, "--target", "cpp", "-", "-o", path],
                                    input="# comment\nclass Point: pass\n", text=True, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("<stdin>:2: C++ β版", result.stderr)
            self.assertEqual(path.read_text(), "saved")

    def test_integer_fast_paths_do_not_allocate_intermediate_vectors(self):
        source = """def read_pair(): return map(int, input().split())
n, k = read_pair()
print(sum((x + k) ** 2 for x in range(n) if x % 2))
print(sum(range(n)))
print(sum(map(int, input().split())))
"""
        code, _ = convert_source(source, target="cpp")
        self.assertIn("from_chars", code)
        self.assertIn("py_unpack<2>", code)
        for slow in ("istringstream", "vector<", "py_pow(", "function<", ".at("):
            self.assertNotIn(slow, code)

    def test_overflow_diagnostics_and_power_width(self):
        source = """MOD = 10**9 + 7
print(pow(-2, 33, MOD), pow(2, 10, 1 << 32))
"""
        code, diagnostics = convert_source(source, target="cpp")
        self.assertEqual(diagnostics, [])
        self.assertNotIn("__int128", code)
        self.assertIn("py_pow_mod<unsigned long long>", code)
        source += """m = int(input())
print(pow(7, 37, (1 << 32) + 1))
print(pow(7, 37, m))
print(m * m % ((1 << 61) - 1))
print(10**10 * 10**10)
"""
        code, diagnostics = convert_source(source, target="cpp")
        self.assertEqual([d.line for d in diagnostics], [4, 5, 7])
        self.assertIn("__int128_t(v_m) * __int128_t(v_m)", code)
        self.assertIn("py_pow_mod_auto", code)
        self.assertIn("__int128", diagnostics[-1].message)

    @unittest.skipUnless(shutil.which("g++"), "requires GNU C++20")
    def test_fixed_input_rows_extrema_and_digits(self):
        source = '''import sys
def read(): return sys.stdin.readline().rstrip()
def li(): return list(map(int, read().split()))
rows = [li() for _ in range(3)]
rows.sort()
for i, (x, y) in enumerate(reversed(rows)):
    print(i, x, y)
print(min(li()), max(map(int, input().split())), sum(li()))
for _ in range(2):
    print(int(input()))
s = read()
print(int(s[-1]), int(s[0]), int(s))
def digits(): return list(map(int, s.split()))
def show(s: str): print(sum(digits()))
show("42")
'''
        code, _ = convert_source(source, target="cpp")
        self.assertIn("tuple_cat(py_unpack<2>(py_int_line()))", code)
        self.assertIn("py_extreme_ints<false>", code)
        self.assertIn("py_extreme_ints<true>", code)
        self.assertIn("py_digit(v_s.back())", code)
        self.assertNotIn("vector<vector<long long>>", code)
        self.assertIn("v_digits()", code)
        self.verify(source, ["2 0\n-5 2\r\n2 +7\n13 6 9\n-12 -17\n1 -1\n +42\r\n-7\n987"])
        mutable = source.replace("rows.sort()", "rows[0][0] += 3")
        self.assertIn("vector<vector<long long>> v_rows", convert_source(mutable, target="cpp")[0])

    @unittest.skipUnless(shutil.which("g++"), "requires GNU C++20")
    def test_fast_paths_match_python(self):
        source = r'''from math import isqrt
def pair(): return map(int, input().split())
n, mod = pair()
a = list(map(int, input().split()))
print(sum(a[::-2]), sum(a[1:n]), sum(k for k in a if k < 0))
print(sum(range(n)), sum(range(n + 1)), sum(range(-1)))
print(pow(-2, 123, mod), pow(4294967295, 2, 1 << 32), pow(-9, 127, (1 << 61) - 1))
print(isqrt(9223372036854775807))
print(*a, sep=",", end="!")
print(" ".join(map(str, a)))
ans = []
for i in range(n):
    ans.append(str(a[i] + i))
print("\n".join(ans))
rows = [a, a[::-1]]
for row in rows:
    print(row[-1], sum(row))
print(sum(map(int, input().split())))
'''
        code, _ = convert_source(source, target="cpp")
        self.assertNotIn("vector<string>", code)
        self.assertIn("py_slice<true>", code)
        self.assertIn("for (auto&& v_row", code)
        self.verify(source, ["+4 4294967297\n-4 0 1 7\n+2 -3 4\n",
                             "2 998244353\n-9223372036854775808 9223372036854775806\n\n"])

    @unittest.skipUnless(shutil.which("g++"), "requires GNU C++20")
    def test_cli_verification(self):
        source = r'''import sys
from math import isqrt
from functools import cache
input = sys.stdin.buffer.readline
@cache
def fib(n):
    if n < 2:
        return n
    return fib(n-1) + fib(n-2)

def within(a, b):
    x = a
    x *= b
    if x > 10**18:
        return False
    return True

n, m = map(int, input().split())
s = input().strip().decode()
a = list(map(int, input().split()))
a.sort(reverse=True)
a[0], a[-1] = a[-1], a[0]
print(*a, sep="|")
print(n // m, n % m, n / m, pow(n, 3, 17), isqrt(abs(n)), fib(38))
print(s[::-1], s.count("a"), "Yes" if "a" in s else "No")
print(within(10**18, 19), within(3, 5))
print(sum(x*x for x in a if x > 0), len(set(a)))
print(int(input()) - int(input()))
i = 4
print(*[i + 1 for i in range(i)])
print(f"{i} {s}", sum(map(int, sys.stdin.buffer.read().split())))
for i in range(len(a)-1, -1, -1):
    print(a[i], end="!")
print("\n\"quoted\"\\")
'''
        self.verify(source, ["-17 4\naab\n1 2 3 2\n3\n7\n1 3\n5\n", "15 -7\nhello\n4 4 -1\n9\n3\n"])

    @unittest.skipUnless(shutil.which("g++"), "requires GNU C++20")
    def test_graph_and_heap_samples(self):
        cases = json.loads((ROOT / "benchmarks/samples.json").read_text())
        for task in ("abc211_d", "abc305_e"):
            with self.subTest(task=task):
                source = (ROOT / "benchmarks/solutions" / f"{task}.py").read_text()
                self.verify(source, [case["input"] for case in cases[task]])

    @unittest.skipUnless(shutil.which("g++"), "requires GNU C++20")
    def test_lazy_itertools_and_iterators(self):
        source = """from itertools import combinations as choose, product
a = list(map(int, input().split()))
r = int(input())
for row in choose(a, r):
    print(*row)
else:
    print("end")
for bits in product((0, 1), repeat=r):
    print(*bits)
for x, y in choose(a, 2):
    if x == y: continue
    print(x, y)
    break
it = iter(a)
print(next(it, -1))
for value in it:
    print(value)
    break
for value in it:
    print(value)
print(next(it, -2))
s = iter("ab")
print(next(s))
for c in s: print(c)
"""
        code, _ = convert_source(source, target="cpp")
        self.assertIn("py_choices<false", code)
        self.assertNotIn("vector<vector<long long>>", code)
        self.verify(source, ["\n0\n", "\n2\n", "3 3 1 2\n2\n", "4 5\n3\n"])

    @unittest.skipUnless(shutil.which("g++"), "requires GNU C++20")
    def test_math_and_key_sort(self):
        source = """from math import comb as C, hypot
from functools import cmp_to_key
from collections import defaultdict
from collections import defaultdict
def cmp(a,b):
    return b-a
counts = defaultdict(int)
counts[3] += 2
print(counts[3], counts[5])
print(C(66, 33), C(9, 10), C(4, 0), C(3000000, 3))
print(pow(-3, -1, 11), pow(3, -1, 10), pow(1, -1, 1))
print(hypot(3, 4), hypot(2, 3, 6))
a = [(2, 4), (1, 0), (2, 1), (1, 5)]
b = sorted(a, key=lambda t: t[0], reverse=True)
a.sort(key=lambda t: -t[0])
for x,y in a: print(x,y)
for x,y in b: print(x,y)
c = [1, 5, 3]
c.sort(key=cmp_to_key(cmp))
print(*c)
print(c.pop(0), c.pop(-1), c.pop())
"""
        self.verify(source, [""])

    def verify(self, source, inputs):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "answer.cpp"
            command = [sys.executable, CLI, "--target", "cpp", "-", "-o", path, "--check",
                       "--pypy", sys.executable, "--cxx", shutil.which("g++")]
            for index, data in enumerate(inputs):
                case = path.with_suffix(f".{index}.in")
                case.write_text(data)
                command.extend(["--test-input", case])
            result = subprocess.run(command, input=source, text=True, capture_output=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("C++ のコンパイル成功", result.stderr)
            self.assertEqual(result.stderr.count("標準出力が一致"), len(inputs))
            self.assertIn("int main()", path.read_text())


if __name__ == "__main__":
    unittest.main()
