import ast
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from pypy_to_codon import convert_source, convert_with_locations


CLI = Path(__file__).with_name("pypy_to_codon.py")

TREE_DP = '''n, k = map(int, input().split())
graph = [[] for _ in range(n + 1)]
for _ in range(n - 1):
    a, b = map(int, input().split())
    graph[a].append(b)
    graph[b].append(a)
ans = 0
def dfs(v, parent):
    global ans
    dp = [1]
    for u in graph[v]:
        if parent == u: continue
        sub = dfs(u, v)
        sub.append(0)
        if len(dp) < len(sub):
            dp, sub = sub, dp
        for d in range(len(sub)):
            if 0 <= k - d < len(dp):
                ans += sub[~d] * dp[~(k - d)]
        for d in range(len(sub)):
            dp[~d] += sub[~d]
    return dp
print(dfs(1, -1), ans)
'''


def converted_body(code):
    return code.split("\n\n", 1)[1]


class ConversionTest(unittest.TestCase):
    def test_tree_dp_uses_fresh_stack_and_preserves_merge_locations(self):
        source = "_p2c_stack = 42\n" + TREE_DP
        result = convert_with_locations(source)
        body = converted_body(result.source)
        self.assertNotIn("sub = dfs(u, v)", body)
        self.assertIn("_p2c_stack_ = []", body)
        merge = "        sub.append(0)"
        self.assertEqual(result.line_map[result.source.splitlines().index(merge)],
                         source.splitlines().index(merge) + 1)
        self.assertEqual(convert_source(result.source)[0], result.source)

    def test_tree_dp_skips_unsupported_recursion(self):
        for source in (
            TREE_DP.replace("dfs(u, v)", "dfs(u, parent)"),
            TREE_DP.replace("parent == u", "parent != u"),
            TREE_DP.replace("sub.append(0)", "if u == 2: return dp"),
            TREE_DP.replace("sub.append(0)", "sub = dfs(u, v)"),
            TREE_DP.replace("sub.append(0)", "v = u"),
            TREE_DP.replace("dp = [1]", "dp = [v]"),
            TREE_DP.replace("graph = [[]", "graph = [set()"),
        ):
            with self.subTest(source=source):
                self.assertNotIn("_p2c_stack", converted_body(convert_source(source)[0]))

    def test_keyword_spacing_is_token_based(self):
        code = '''s = "while(x) and not(y)"
while(x):  # not(y)
    if not(f(x)): break
'''
        result = convert_with_locations(code)
        self.assertEqual(converted_body(result.source), code.replace("\nwhile(", "\nwhile (").replace("if not(", "if not ("))
        self.assertEqual(result.line_map[-4:-1], [1, 2, 3])

    def test_divided_term_promotes_its_running_sum(self):
        source = '''start = int(input())
term = start
total = 0
for i in range(10):
    total += term
    term /= 2
'''
        body = converted_body(convert_source(source)[0])
        self.assertIn("term = float(start)", body)
        self.assertIn("total = 0.0", body)
        body = converted_body(convert_source(source.replace("/=", "//="))[0])
        self.assertIn("term = start\ntotal = 0\n", body)

    def test_list_index_and_sentinel_rewrites_preserve_observable_values(self):
        source = '''d = {}
d[x == y] = 1
xs = [-1] + [input() for _ in range(n)]
print(xs[0])
grid = [[-1]*n for _ in range(n)]
grid[0][0] = "A"
print(grid[0][1] == -1)
dp = [[[0]*2 for _ in range(n)] for _ in range(n)]
dp[i][j][x == y] = 1
'''
        body = converted_body(convert_source(source)[0])
        self.assertIn("d[x == y] = 1", body)
        self.assertIn("xs = [-1]", body)
        self.assertIn("grid[0][1] == -1", body)
        self.assertIn("dp[i][j][int(x == y)]", body)

    def test_ambiguous_conversions_keep_original_bindings(self):
        for source in (
            "from collections import defaultdict\ndefaultdict = foo\nfrom collections import defaultdict\n",
            "import sys\nsys.stdin = other\nprint(sys.stdin.readline())\n",
            "def f(k): return k & 1, k + 3\nprint(f(pow(2, 70)))\n",
            "def f(x):\n    if x: return x, x\n    return 2, 3\n",
            "def f():\n    global result\n    result = 1\nf()\nprint(result)\n",
        ):
            with self.subTest(source=source):
                self.assertEqual(converted_body(convert_source(source)[0]), source)

    def test_stdin_redirect_uses_the_same_stream_for_fused_and_regular_reads(self):
        source = '''import sys
def input(): return sys.stdin.readline().rstrip()
if len(sys.argv) == 2: sys.stdin = open(sys.argv[1])
x = int(input())
print(input())
'''
        body = converted_body(convert_source(source)[0])
        self.assertIn("_p2c_stdin = sys.stdin", body)
        self.assertIn("_p2c_stdin = open(sys.argv[1])", body)
        self.assertIn("_p2c_readline(_p2c_stdin, size)", body)
        self.assertIn("next(_p2c_stdin._iter()", body)

    def test_line_map_tracks_imports_helpers_and_memoization(self):
        source = '''#!/usr/bin/env python3
# コメント
from math import (
    isqrt,
)
from functools import cache
@cache
def f(n):
    return isqrt(n)
print(unknown_name)
'''.replace("\n", "\r\n")
        result = convert_with_locations(source)
        lines = result.source.split("\n")
        self.assertEqual(len(lines), len(result.line_map))
        self.assertEqual(result.line_map[0], 1)
        self.assertIsNone(result.line_map[lines.index("# print(unknown_name)")])
        self.assertIsNone(result.line_map[lines.index("def _p2c_isqrt(n: int) -> int:")])
        self.assertEqual(result.line_map[lines.index("isqrt = _p2c_isqrt")], 3)
        self.assertEqual(result.line_map[lines.index("    return _p2c_result")], 9)
        self.assertEqual(result.line_map[lines.index("print(unknown_name)")], 10)

    def test_build_locations_only_map_the_generated_file_and_user_lines(self):
        result = convert_with_locations("print(1)\nprint(1)")
        last = len(result.line_map)
        log = (f"builtin.codon:{last} (2): error: builtin\n"
               f"otherconverted.py:{last}: error: other\n"
               "converted.py:1: error: header\n"
               "converted.py:999: error: outside\n"
               f"├─ /tmp/converted.py:{last-1} (1-4): error: first\n"
               f"╰─ converted.py:{last}:2: error: second")
        items = [item for _, item in result.build_diagnostics(log, "converted.py")]
        self.assertEqual([item.get("source_line") for item in items], [None, None, None, None, 1, 2])
        self.assertEqual(items[-1]["source_text"], "print(1)")
        self.assertEqual(items[-1]["message"], "error: second")

    def test_includes_the_original_source_as_comments_after_the_shebang(self):
        source = '#!/usr/bin/env pypy3\r\n# 見出し\r\n\r\nprint("こんにちは")'
        converted, warnings = convert_source(source)
        self.assertEqual(converted, '''#!/usr/bin/env pypy3
# Converted by https://github.com/yu-0811/pypy_to_codon
# Original source (before conversion)
# #!/usr/bin/env pypy3
# # 見出し
#
# print("こんにちは")

# 見出し

print("こんにちは")''')
        self.assertEqual(warnings, [])

    def test_cli_includes_the_original_encoding_comment(self):
        result = subprocess.run(
            [sys.executable, str(CLI), "-"],
            input=b'# coding: latin-1\r\nprint("caf\xe9")\r\n', capture_output=True, check=True, timeout=10,
        )
        converted = result.stdout.decode("utf-8")
        self.assertIn('# # coding: latin-1\n# print("café")\n', converted)
        self.assertEqual(converted_body(converted), '# coding: latin-1\nprint("café")\n')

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
                converted, warnings = convert_source(source)
                self.assertEqual((converted_body(converted), warnings), (source, []))

    def test_inserts_helpers_after_a_docstring_with_a_semicolon(self):
        converted, _ = convert_source('"docs"; from math import isqrt\nprint(isqrt(9))\n')
        tree = ast.parse(converted)
        self.assertEqual(ast.get_docstring(tree), "docs")
        self.assertIsInstance(tree.body[1], ast.FunctionDef)

    def test_negative_pow_only_rewrites_builtin_with_known_negative_exponent(self):
        source = "print(pow(10, -6), pow(x, -2), pow(10, 18), pow(x, n))\n"
        result = convert_with_locations(source)
        self.assertFalse(result.diagnostics)
        self.assertIn("_p2c_negative_pow(10, -6), _p2c_negative_pow(x, -2), pow(10, 18), pow(x, n)", result.source)
        self.assertNotIn("_p2c_negative_pow", convert_source("def pow(a, b): return a\n" + source)[0])
        with self.assertRaisesRegex(SyntaxError, "負指数") as error:
            convert_source("from library import *\nprint(pow(10, -6))\n")
        self.assertEqual(error.exception.lineno, 2)

    def test_reports_large_powers_and_shifts_in_original_source(self):
        original = "a = 10**100\nb = -(1 << 63)\nc = 1 << 500\n"
        converted, warnings = convert_source(original)
        self.assertEqual(converted_body(converted), original)
        self.assertEqual([warning.line for warning in warnings], [1, 3])

    def test_keeps_cache_decorators_that_expose_cache_methods(self):
        source = "from functools import cache\n@cache\ndef f(x):\n    return x\nf.cache_clear()\n"
        converted, warnings = convert_source(source)
        self.assertEqual(converted_body(converted), source)
        self.assertEqual([warning.line for warning in warnings], [1])

    def test_discards_only_unreferenced_defaultdict_list(self):
        original = "from collections import defaultdict as d\nprev = d(list)  # old scratch variable\nprint(5)\n"
        converted, warnings = convert_source(original)
        self.assertIn("pass  # old scratch variable", converted)
        self.assertEqual([warning.line for warning in warnings], [2])
        for use in ("print(prev)", 'print(globals()["prev"])'):
            used = original + use + "\n"
            converted, warnings = convert_source(used)
            self.assertEqual((converted_body(converted), warnings), (used, []))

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
                converted, warnings = convert_source(source)
                self.assertEqual((converted_body(converted), warnings), (source, []))

    def test_tracks_list_arguments_in_the_callers_scope(self):
        source = '''def first(s: str): return s[0]
def solve():
    xs = [10, 20]
    xs = first(xs)
    print(xs)
'''
        self.assertIn("def first(s):", convert_source(source)[0])
        changed = source.replace("xs = first(xs)", 'xs = "abc"\n    xs = first(xs)')
        self.assertEqual(converted_body(convert_source(changed)[0]), changed)

    def test_generic_class_preserves_runtime_type_references(self):
        source = '''from typing import Generic, TypeVar
T = TypeVar("T")
class Box(Generic[T]):
    def __init__(self, x: T):
        self.x = x
    def get(self) -> T:
        return self.x
'''
        body = converted_body(convert_source(source)[0])
        ast.parse(body)
        self.assertNotIn("TypeVar", body)
        self.assertIn("def __init__(self, x):", body)
        for usage in ("print(T)", "box = Box[int](1)"):
            original = source + usage + "\n"
            self.assertEqual(converted_body(convert_source(original)[0]), original)

    def test_comprehension_spacing_leaves_strings_and_comments_alone(self):
        original = 's = "]for"  # ]for\nrows = [[s]for i in range(2)]\n'
        converted, _ = convert_source(original)
        self.assertEqual(converted_body(converted), original.replace("[s]for", "[s] for"))

    def test_does_not_widen_a_product_used_after_overflow(self):
        source = '''def compute(xs, limit):
    x = 1
    for a in xs:
        x *= a
        if x > limit: return x
    return 0
'''
        self.assertEqual(converted_body(convert_source(source)[0]), source)

    def test_removes_literal_warning_calls_and_their_imports(self):
        source = '''from warnings import warn as report
import math, warnings as w
if True:
    report("empty")  # Keep the comment.
    w.warn("other", RuntimeWarning)
print(math.gcd(6, 4))
'''
        converted, warnings = convert_source(source)
        body = converted_body(converted)
        self.assertIn("pass  # Keep the comment.", body)
        self.assertNotIn("warnings", body)
        self.assertNotIn("_p2c_ignore", body)
        self.assertEqual([warning.line for warning in warnings], [4, 5])

    def test_reconversion_keeps_existing_integer_extension(self):
        converted, _ = convert_source("print((3).bit_length())\n")
        self.assertEqual(convert_source(converted), (converted, []))

    def test_preserves_a_user_defined_exit(self):
        source = "def exit(): return 42\nprint(exit())\n"
        converted, warnings = convert_source(source)
        self.assertEqual((converted_body(converted), warnings), (source, []))

    def test_leaves_ambiguous_arrays_and_tuple_widths_alone(self):
        source = '''from array import array
items = array("d", [1.5])
rows = [tuple(map(int, line.split())) for line in input().split(";")]
for a, b in rows: print(a)
for a, b, c in rows: print(c)
'''
        converted, warnings = convert_source(source)
        # Loop output can be optimized independently of array and row inference.
        self.assertTrue(converted_body(converted).endswith(source.replace("print(", "_p2c_print_value(")))
        self.assertEqual(warnings, [])

    def test_only_fuses_eager_integer_reads_from_known_streams(self):
        source = '''import sys
def solve():
    read = sys.stdin.readline
    a, b = map(int, read().split())
    pending = map(int, read().split())
    return a, b, pending
def other(read):
    return list(map(int, read().split()))
'''
        body = converted_body(convert_source(source)[0])
        self.assertIn('a, b = _p2c_input_ints(next(sys.stdin._iter(), ""), 2)', body)
        self.assertIn("pending = map(int, read().split())", body)
        self.assertIn("return list(map(int, read().split()))", body)

    def test_fuses_simple_input_helpers_only_at_eager_call_sites(self):
        source = '''import sys
def input(): return sys.stdin.readline().rstrip()
def ms(): return map(int, input().split())
def li(): return list(map(int, input().split()))
pending = ms()
a, b = ms()
first, *tail = ms()
items = list(ms())
rows = [tuple(ms()) for _ in range(2)]
for x, y in rows: print(x, y)
'''
        body = converted_body(convert_source(source)[0])
        line = 'next(sys.stdin._iter(), "")'
        self.assertIn("pending = ms()", body)
        self.assertIn("def ms(): return map(int, input().split())", body)
        self.assertIn(f"a, b = _p2c_input_ints({line}, 2)", body)
        self.assertIn(f"rows = [_p2c_input_ints({line}, 2) for", body)
        for prefix in ("def li(): return", "first, *tail =", "items ="):
            self.assertIn(f"{prefix} _p2c_input_ints({line})", body)
        self.assertNotIn("_p2c_unpack", body)

    def test_does_not_inline_input_helpers_that_change_the_read(self):
        for definition in (
            'def read(): return sys.stdin.readline().rstrip("0")',
            'def read(): return sys.stdin.readline(8)',
            'def read(): print("reading"); return input()',
            'def read(stream=sys.stdin): return stream.readline()',
            'def read(): return "1 2"',
            'def read(): return input("prompt")',
        ):
            with self.subTest(definition=definition):
                source = f"import sys\n{definition}\ndef ms(): return map(int, read().split())\na, b = ms()\n"
                body = converted_body(convert_source(source)[0])
                self.assertIn("a, b = _p2c_unpack(ms(), 2)", body)
                self.assertNotIn("_p2c_input_ints", body)

    def test_input_rows_need_a_full_pass_and_no_escaping_lists(self):
        head = "def li(): return list(map(int, input().split()))\nrows = [li() for _ in range(3)]\n"
        loop = "for x, y in rows: print(x, y)\n"
        for use in (loop, "rows.sort()\nfor i, (x, y) in enumerate(reversed(rows)): print(i, x, y)\n",
                    "x, y = rows[0]\nfor x, y in rows[::-1]: print(x, y)\n"):
            body = converted_body(convert_source(head + use)[0])
            self.assertIn("rows = [_p2c_input_ints(_p2c_input_line(), 2)", body)
        for use in ("other = rows\n" + loop, "rows[1][0] += 1\n" + loop, "print(rows)\n" + loop,
                    "for x, *y in rows: pass\n", "for x, y in rows: break\n",
                    "if ok:\n    " + loop, "if ok: exit()\n" + loop, "x, y, z = rows[1]\n" + loop,
                    "for x, y in rows[1:]: pass\n", "rows.sort(key=f)\n" + loop):
            with self.subTest(use=use):
                self.assertIn("rows = [li()", converted_body(convert_source(head + use)[0]))
        for read in ('input("prompt")', 'sys.stdin.readline(6)'):
            body = converted_body(convert_source("import sys\n" + head.replace("input()", read) + loop)[0])
            self.assertIn("rows = [li()", body)

    def test_single_integer_reads_keep_trimming_and_skip_ambiguous_calls(self):
        source = '''import sys
def read(): return sys.stdin.readline().rstrip()
a = int(read())
b = int(sys.stdin.readline())
c = int(read(), 16)
d = int(input("prompt"))
'''
        body = converted_body(convert_source(source)[0])
        self.assertIn('a = int(next(sys.stdin._iter(), "").rstrip())', body)
        self.assertIn('b = int(next(sys.stdin._iter(), ""))', body)
        self.assertIn('c = int(read(), 16)', body)
        self.assertIn('d = int(input("prompt"))', body)

    def test_join_requires_builtin_map_str_and_literal_separator(self):
        expression = 'print(",".join(map(str, xs)))\n'
        body = converted_body(convert_source(expression + 'print(*xs)\n')[0])
        self.assertIn('print(_p2c_join_values(",", xs))', body)
        self.assertEqual(body.count("def _p2c_join_values("), 1)
        for source in ("map = f\n" + expression, "str = f\n" + expression,
                       "obj.join(map(str, xs))\n", '" ".join(map(str, *args))\n',
                       '" ".join(map(  # keep\n    str, xs))\n'):
            with self.subTest(source=source):
                self.assertEqual(converted_body(convert_source(source)[0]), source)

    def test_only_defers_formatting_for_write_only_output_lists(self):
        source = '''ans = []
for i in range(5):
    ans.append(str(i))
print(",".join(ans) if ans else "")
'''
        body = converted_body(convert_source(source)[0])
        self.assertIn("ans.append(_p2c_output_item(i))", body)
        self.assertIn('_p2c_join_values(",", ans)', body)
        for extra in ("print(ans[0])", "alias = ans", "ans.append('end')", "ans.append(str(42))"):
            with self.subTest(extra=extra):
                changed = source.replace('print(","', extra + '\nprint(","')
                self.assertNotIn("_p2c_output_item", converted_body(convert_source(changed)[0]))

    def test_sequences_preserve_comments_and_shadowed_builtins(self):
        for source in (
            "range = f\nxs = list(range(3))\n",
            "xs = [0, 1] * 4\nys = [[]] * 4\n",
            "xs = [0,  # init\n] * 4\n",
            "xs = [0] * (n  # count\n)\n",
            "xs = [i for i in range(n) if i % 2]\n",
            "xs = [[] for _ in range(n)]\n",
            "sum = f\nprint(sum(xs[:]))\n",
            "print(sum(xs[start():stop()]))\n",
            "set = f\nx = set(map(int, input().split()))\n",
            "x = sorted(map(int, input().split()), key=abs)\n",
        ):
            with self.subTest(source=source):
                self.assertEqual(converted_body(convert_source(source)[0]), source)

    def test_sum_slice_requires_a_known_list(self):
        for value in ("[1, 2, 3]", "[0] + list(range(3))", "[0] * 3"):
            body = converted_body(convert_source(f"xs = {value}\nprint(sum(xs[1::2]))\n")[0])
            self.assertIn("_p2c_sum_slice(xs, slice(1, None, 2))", body)
        for value in ("(1, 2, 3)", "get_values()"):
            source = f"xs = {value}\nprint(sum(xs[1::2]))\n"
            self.assertEqual(converted_body(convert_source(source)[0]), source)

    def test_compact_flags_require_boolean_access(self):
        source = r'''flags = bytearray(b"\1") * 9
flags[2::2] = bytes(4)
print([i for i in range(9) if flags[i]])
'''
        body = converted_body(convert_source(source)[0])
        self.assertIn("flags = [True] * 9", body)
        self.assertIn("_p2c_clear_slice(4, flags, slice(2, None, 2))", body)
        for use in ("print(flags[0])", "flags[0] = 2", "alias = flags"):
            with self.subTest(use=use):
                self.assertIn("flags = [1] * 9", converted_body(convert_source(source + use)[0]))

    def test_sized_bytearray_requires_integer_size(self):
        source = """z = 1 << input_shift
flags = bytearray(z)
print(bytearray(5), bytearray(len(flags)))
"""
        body = converted_body(convert_source(source)[0])
        self.assertIn("flags = _p2c_zeros(z)", body)
        self.assertIn("print(_p2c_zeros(5), _p2c_zeros(len(flags)))", body)
        for prefix in ("z = [1, 2]", "z = 8\nz = [3]", "bytearray = list\nz = 4"):
            source = prefix + "\nflags = bytearray(z)\n"
            self.assertIn("flags = bytearray(z)", converted_body(convert_source(source)[0]))

    def test_constructor_and_buffer_edits_compose_with_modulo(self):
        source = '''import sys
mod = 998244353
class Counter:
    def __init__(s, x):
        s.value = s.normalize(x) % mod
data = sys.stdin.buffer.read()
print(data[0] % mod)
'''
        converted, _ = convert_source(source)
        ast.parse(converted)
        self.assertIn("self.normalize(x)", converted_body(converted))
        self.assertIn("ord(data[0])", converted_body(converted))


@unittest.skipUnless(shutil.which("codon") and shutil.which("pypy3"), "requires Codon and PyPy")
class VerificationTest(unittest.TestCase):
    def test_tree_dp_merges_children_after_returning_to_parent(self):
        source = "import sys; sys.setrecursionlimit(10**6)\n" + TREE_DP
        chain = "5000 2500\n" + "".join(f"{i} {i+1}\n" for i in range(1, 5000))
        result = self.run_cli(source, b"2 1\n2 1\n",
                              b"8 3\n1 2\n3 1\n4 3\n4 5\n6 3\n7 1\n7 8\n", chain.encode())
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_negative_pow_search_tolerance(self):
        source = '''def search(ng, ok):
    while abs(ok - ng) > pow(10, -6):
        mid = (ok + ng) / 2
        if mid * 3 <= 7:
            ok = mid
        else:
            ng = mid
    return ok
print(search(100000000.0, 0.0))
for x in [-2, 0, 2]:
    try:
        print(pow(x, -3))
    except ZeroDivisionError:
        print("zero")
print(pow(base=2, exp=-1), pow(2, -1, mod=7))
'''
        result = self.run_cli(source, b"")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_fractional_search_bounds_and_precise_output(self):
        source = '''def point(x, y, t):
    if t == 0: return x, y
    scale = t / 3
    a = x + 2 * scale
    b = y - 3 * scale
    return a, b
def search(left, right):
    while right - left > 0.01:
        mid = (left + right) / 2
        left = mid
    return left
print(search(0, 1.0))
for t in range(3):
    x, y = point(1, 2, t)
    print(x / 7)
for z in [0.0, -0.0, 1.0, 1e-7, 1e-4, 1e15, 1e16, 3.141592653589793]:
    print(z)
'''
        result = self.run_cli(source, b"")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_large_bit_scan_and_comparison_sort(self):
        source = '''from functools import cmp_to_key
def highest(k):
    pos = -1
    best = -1
    while k:
        pos += 1
        if k & 1: best = pos
        k >>= 1
    return best
print(highest(pow(2, 69)), highest(13))
def compare(a: tuple[int,int], b: tuple[int,int]):
    x, y = rows[a]
    u, v = rows[b]
    return x*v - y*u
rows = [tuple(map(int, input().split())) for _ in range(4)]
ids = list(range(4))
ids.sort(key=cmp_to_key(compare))
print(*ids)
'''
        result = self.run_cli(source, b"1 3\n1 1\n2 6\n3 2\n")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_cli_build_error_includes_original_location_and_code(self):
        result = self.run_cli("import sys\ns = sys.stdin.readline()\nprint(missing_name)\n", b"")
        self.assertEqual(result.returncode, 1)
        self.assertIn("original.py:3: print(missing_name)", result.stderr)
        self.assertIn("converted.py:", result.stderr)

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

    def test_modular_inverse_large_products_and_signed_remainders(self):
        source = '''mod = (1 << 61) - 1
for a, b, m in [(3, -1, 10), (3, -2, -11), (-2, 7, 13), (0, 0, 1), (7, 9999, mod)]:
    x = pow(a, b, m)
    print(x, x * x % m)
u, v = mod - 2, mod - 3
print((1 - u * v) % mod)
offset, step = -7, 3
offset %= step
print(offset)
values = [1000000000] * 10
print(sum(values[:]) * sum(values[:]) % mod)
try:
    print(pow(6, -1, 9))
except ValueError:
    print("no inverse")
'''
        result = self.run_cli(source, b"")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_integer_buffers_and_fixed_and_variable_width_input(self):
        source = '''import sys
from array import array
read = sys.stdin.buffer.readline
rows = [tuple(map(int, read().split())) for _ in range(2)]
for a, b in rows:
    print(a, b)
first, *tail = map(int, read().split())
print(first, array("I", tail)[0])
flags = bytearray(read().strip())
flags[::2] = bytes(2)
print(*flags)
'''
        result = self.run_cli(source, b"1 2\n-1 3\n3 5 7\n1010\n")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_large_constructor_modulus_and_running_product(self):
        source = '''mod = 998244353
class Hash:
    def __init__(self, x, mod=(1 << 61) - 1):
        self.mod = mod
        self.x = x * x % mod
    def get(self, y):
        return (self.x - y * y) % self.mod
def fits(values, limit):
    product = 1
    for factor in values:
        product *= factor
        if product > limit:
            return False
    return True
x = 1 << 40
print(Hash(x).get(x + 1), (x - 1) % mod)
print(fits([x, x], 10**18), fits([2, 5], 10))
class Field:
    def __init__(self):
        self.mod = mod
    def sub(self, a, b):
        return (a - b) % self.mod
field = Field()
for m in [mod, 17, -11, -1, 0]:
    field.mod = m
    try:
        print(field.sub(1, 100))
    except ZeroDivisionError:
        print("zero")
'''
        result = self.run_cli(source, b"")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_empty_integer_array_transpose_and_comparison_difference(self):
        source = '''from array import array
def columns(rows: list[list[int]]):
    for col in list(zip(*rows)):
        print(*col)
rows = [array("i") for _ in range(2)]
for i in range(2):
    rows[i].append((i > 0) - (i < 1))
columns(rows)
print(*[i if i % 2 else "even" for i in range(4)])
'''
        result = self.run_cli(source, b"")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_integer_input_preserves_whitespace_errors_and_read_order(self):
        source = '''from sys import stdin
read = stdin.buffer.readline
first = read().decode()
x, y = map(int, read().split())
a, *b = map(int, read().split())
print(first.strip(), x, y, a, b)
for _ in range(3):
    try:
        u, v = map(int, read().split())
    except ValueError:
        print("invalid")
    else:
        print(u, v)
print(list(map(int, read().split())))
print(list(map(int, read().split())))
'''
        data = (b"original\n\t+123   -42\r\n-01\v0\f2  04\n1\n1 2 3\n1 z\n\n"
                b"9223372036854775807 -9223372036854775808")
        result = self.run_cli(source, data)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_input_helpers_preserve_lazy_reads_and_fixed_tuple_boundaries(self):
        source = '''from sys import stdin
def line(): return stdin.readline().strip()
def ints(): return map(int, line().split())
pending = ints()
one, = ints()
rows = [tuple(ints()) for _ in range(2)]
for x, y in rows:
    print(x, y)
print(one, next(pending))
first, *rest = ints()
print(first, rest)
for _ in range(3):
    try:
        a, b = ints()
    except ValueError:
        print("invalid")
    else:
        print(a, b)
'''
        data = (b"7 invalid\n+123\n  -9223372036854775808\t9223372036854775807 \r\n"
                b"0 00000000000000000001\n4 5 6\n1\n2 3 4\n5 -")
        result = self.run_cli(source, data)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_integer_and_string_output_with_single_line_reads(self):
        source = '''import sys
def input(): return sys.stdin.readline().rstrip()
def ii(): return int(input())
values = [ii() for _ in range(ii())]
print(*values, sep=" | ", end="!", file=sys.stdout, flush=True)
print("".join(map(str, values)))
print(*values[:0])
print(",".join(map(str, values[:0])))
print(*["a", "", "b"], sep=None, end=None)
print(*[True, False], sep="-")
print("/".join(map(str, (x for x in values))))
try:
    print(ii())
except ValueError:
    print("invalid")
print(ii())
'''
        data = (b"9\n0\n+9\n10\n -100 \r\n99999999\n100000000\n9223372036854775807\n"
                b"-9223372036854775807\n-9223372036854775808\n1 2\n42")
        result = self.run_cli(source, data)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_integer_fast_paths_near_rounding_and_overflow_boundaries(self):
        source = '''from math import isqrt
for n in (0, 1, 2, 3, 4, 9007199254740993, 9223372030926249000, 9223372030926249001, 9223372036854775807):
    print(isqrt(n), n.bit_length(), (-n).bit_count())
for m in (1, 3037000500, 3037000501):
    print(pow(1 - m, 2, m), pow(-9, 3, m), pow(-9, 0, m))
'''
        result = self.run_cli(source, b"")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_lazy_tree_flags_and_weighted_sum(self):
        source = """mod = 998244353
class Tree:
    def __init__(s, log):
        z = s.z = 1 << log
        s.pend = bytearray(z)
        s.lz = [0] * z
    def apply(s, k, f):
        s.lz[k] = (f + s.lz[k]) % mod if s.pend[k] else f
        s.pend[k] = 1
    def get(s, k, x):
        f = s.lz[k]
        f2 = f * f % mod
        f3 = f2 * f % mod
        f4 = f3 * f % mod
        return (x[4] + x[3] * 4 * f + x[2] * 6 * f2 + x[1] * 4 * f3 + x[0] * f4) % mod
tree = Tree(3)
tree.apply(3, 1)
# The weighted sum exceeds 2**63 even though each product fits.
tree.apply(3, mod - 30001)
print(tree.get(3, (1, mod - 1, mod - 1, mod - 1, 1)), tree.pend[2])
"""
        result = self.run_cli(source, b"")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_modular_arithmetic_signed_boundaries_and_inverse_errors(self):
        source = '''low = -9223372036854775807 - 1
high = 9223372036854775807
mod = (1 << 61) - 1
for a in [low, -mod, -17, 0, 1, high]:
    for b in [low, -1, 0, 1, 16, 17, high]:
        print((a * b + high) % mod, (low - a * b) % mod)
        for m in [low, -high, -mod, -1, 0, 1, 998244353, 3037000501, 3037000502, mod, high]:
            try:
                print(pow(a, b, m))
            except ValueError:
                print("error")
'''
        result = self.run_cli(source, b"")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_input_moduli_and_constant_moduli_share_one_helper(self):
        source = '''def ii(): return int(input())
fixed = 998244353
n = ii()
for _ in range(n):
    a, k, m = map(int, input().split())
    print(pow(a, k, m), pow(a, k, n), pow(a, k, fixed))
'''
        body = converted_body(convert_source(source)[0])
        self.assertIn("_p2c_mod_pow(a, k, m, dynamic=True)", body)
        self.assertIn("_p2c_mod_pow(a, k, n, dynamic=True)", body)
        self.assertIn("_p2c_mod_pow(a, k, fixed)", body)
        data = (b"5\n-1 17 1\n-123 18 12345\n-1000 16 251\n"
                b"852 1023 1000000000\n9223372036854775807 9223372036854775807 3037000499\n")
        result = self.run_cli(source, data)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_repeated_lists_ranges_slices_and_flag_updates(self):
        source = r'''def count(n):
    print("size", n)
    return n
values = [-1] * count(6)
values.append(5)
print(values, [0] * -1, [False] * 0, [1.5] * 2)
print([i for i in range(9, -4, -2)], [0 for i in range(count(3))])
inner = [0]
copies = [inner] * 2
inner[0] = 42
print(copies)
triple = (1, 2, 3)
floats = [2.0, 4.5, 6.0]
print(sum(triple[:2]), sum(triple[::-1]), sum(floats[1:]))
for step in [-3, 1, 4]:
    xs = list(range(10, -8, step))
    xs.append(9)
    print(xs, sum(xs[::-1]), sum(xs[-50:5:2]), sum(xs[5:1:-2]))
flags = bytearray(b"\1") * 9
flags[2::2] = bytes(4)
flags[-2::-3] = bytes(3)
print([i for i in range(9) if flags[i]])
buf = bytearray(b"\1") * 5
buf[1:3] = bytes(4)
print(*buf)
for size in [-1, 2]:
    try:
        buf[::2] = bytes(size)
    except ValueError:
        print("invalid")
print(*buf)
'''
        result = self.run_cli(source, b"")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_input_aggregates_and_loop_output(self):
        source = '''from sys import stdin
def ms(): return map(int, stdin.readline().split())
print(sum(ms()), sum(ms()))
print(sorted(set(ms())))
print(sorted(ms(), reverse=True))
print(min(ms()), max(ms()))
print(*ms())
ans = []
for i in ms():
    print(i)
    ans.append(str(i))
print("|".join(ans))
print(*(x * 2 for x in range(8)), sep=".")
'''
        data = (b"\n-3 5 +42\n7 7 5 -2\n0 2 1 2\n-3 2\n4 5\n0 9 3\n"
                b"0 -1 9223372036854775807 -9223372036854775808")
        result = self.run_cli(source, data)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_fixed_rows_extrema_digits_and_eof(self):
        source = '''def ms(): return map(int, input().split())
def li(): return list(ms())
rows = [li() for _ in range(3)]
rows.sort()
for i, (x, y) in enumerate(reversed(rows)):
    print(i, x, y)
print(min(li()), max(ms()), sum(li()))
tokens = input().split()
nums = [17]
print(int(tokens[0]), int(tokens[1][-1]), int(nums[0]))
for _ in range(2):
    print(int(input()))
try:
    print(min(ms()))
except ValueError:
    print("empty")
try:
    print(sum(ms()))
except EOFError:
    print("eof")
'''
        data = b"2 0\n-5 2\r\n2 +7\n13 6 9\n-12 -17\n1 -1\n-123 789\n +42\r\n-7\n \t\n"
        result = self.run_cli(source, data)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_mismatch_fails_with_generated_source_available(self):
        result = self.run_cli('print(b"abc"[0])\n', b"")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("標準出力が不一致", result.stderr)

    def test_exit_evaluates_output_and_stops_the_program(self):
        source = '''if int(input()):
    exit(print("Yes"))
print("No")
quit()
print("unreachable")
'''
        result = self.run_cli(source, b"0\n", b"1\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr.count("標準出力が一致"), 2)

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

    def test_iterator_input_helper_and_constructor_with_warning(self):
        source = '''from warnings import warn

def ms(): return map(int, input().split())

def message(value):
    print("preparing warning", value)
    return "empty"

class Segment:
    def __init__(s, values):
        s.n = len(values)
        d = s.data = [0] * s.n
        d[:] = values

    def prod(s, left, right):
        if left == right:
            warn("empty")
            return 0
        warn(message(right))
        return sum(s.data[left:right])

a, b = ms()
left, right = ms()
print(Segment([a, b]).prod(left, right))
'''
        result = self.run_cli(source, b"2 7\n0 2\n", b"2 7\n1 1\n")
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
