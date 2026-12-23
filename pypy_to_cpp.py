"""Translate a statically typed subset of contest Python to standalone GNU C++20."""

import ast
from collections import Counter
from copy import copy
from dataclasses import dataclass
from itertools import count
import operator
import re

from pypy_libraries import COLUMNS, LAZY_TREES, SORTED, TREES, catalog, cpp_source
from pypy_ir import (
    INT_MAX, READERS, residue_bound, row_widths, simple_arithmetic,
    assignment_name, binding_counts, called, function_body_nodes, single_return_expression,
)


# Only include the functions needed by this submission.
HELPERS = {
    "tuple_at": '''
template<class... T>
auto py_tuple_at(const tuple<T...>& values, long long i) {
    if (i < 0) i += static_cast<long long>(sizeof...(T));
    return apply([i](const auto&... items) { return array{items...}.at(i); }, values);
}
''',
    "fixed_tuple": '''
template<size_t N, class T>
auto py_fixed_tuple(const vector<T>& values) {
    if (values.size() != N) throw invalid_argument("tuple length");
    return [&]<size_t... I>(index_sequence<I...>) {
        return make_tuple(values[I]...);
    }(make_index_sequence<N>{});
}
''',
    "library_cast": '''
template<class To, class From>
To py_library_cast(const From& value) {
    if constexpr (is_same_v<To, string> && is_same_v<From, char>) {
        return string(1, value);
    } else if constexpr (is_same_v<To, From> || is_arithmetic_v<To>) {
        return value;
    } else if constexpr (requires { typename To::value_type; }) {
        To result;
        result.reserve(value.size());
        for (const auto& x : value)
            result.push_back(py_library_cast<typename To::value_type>(x));
        return result;
    } else if constexpr (requires { value.at(0); }) {
        return To(value.at(0), value.at(1));
    } else {
        return [&]<size_t... I>(index_sequence<I...>) {
            return To{py_library_cast<tuple_element_t<I, To>>(get<I>(value))...};
        }(make_index_sequence<tuple_size_v<To>>{});
    }
}
''',
    "choices": '''
// Keep one row and advance its suffix in itertools order, last index first.
template<bool Product, class T>
struct py_choices {
    vector<T> pool, row;
    vector<size_t> pos;
    bool valid = true;
    py_choices(vector<T> values, long long r) : pool(move(values)) {
        if (r < 0) throw invalid_argument("negative repeat");
        if (Product ? r && pool.empty() : size_t(r) > pool.size()) {
            valid = false;
            return;
        }
        pos.resize(r);
        row.reserve(r);
        for (long long i = 0; i < r; ++i) {
            if constexpr (!Product) pos[i] = i;
            row.push_back(pool[pos[i]]);
        }
    }
    void advance() {
        for (size_t i = pos.size(); i-- > 0;) {
            size_t limit = Product ? pool.size() : pool.size() - pos.size() + i + 1;
            if (++pos[i] == limit) continue;
            row[i] = pool[pos[i]];
            for (size_t j = i + 1; j < pos.size(); ++j) {
                pos[j] = Product ? 0 : pos[j - 1] + 1;
                row[j] = pool[pos[j]];
            }
            return;
        }
        valid = false;
    }
};
''',
    "iter": '''
template<class Seq>
struct py_iter {
    Seq items;
    size_t i = 0;
    bool more() const { return i < items.size(); }
    auto next() {
        if (!more()) throw out_of_range("StopIteration");
        if constexpr (is_same_v<remove_cvref_t<Seq>, string>)
            return string(1, items[i++]);
        else
            return typename remove_cvref_t<Seq>::value_type(items[i++]);
    }
};
template<class Seq> py_iter(Seq&&) -> py_iter<Seq>;
''',
    "pop_at": '''
template<class T>
typename T::value_type py_pop_at(T& a, long long i) {
    if (i < 0) i += static_cast<long long>(a.size());
    if (i < 0 || size_t(i) >= a.size()) throw out_of_range("pop index");
    typename T::value_type result = move(a[i]);
    a.erase(a.begin() + i);
    return result;
}
''',
    "inverse": '''
long long py_inverse(long long x, long long mod) {
    if (mod <= 0) throw domain_error("expected positive modulus");
    x %= mod;
    if (x < 0) x += mod;
    long long a = mod, b = x, u = 0, v = 1;
    while (b) {
        long long q = a / b;
        tie(a, b) = pair{b, a - q * b};
        tie(u, v) = pair{v, u - q * v};
    }
    if (a != 1) throw domain_error("base is not invertible");
    return u < 0 ? u + mod : u;
}
''',
    "comb": '''
long long py_comb(long long n, long long k) {
    if (n < 0 || k < 0) throw domain_error("negative comb argument");
    if (k > n) return 0;
    k = min(k, n - k);
    if (k == 0) return 1;
    if (k == 1) return n;
    if (k == 2) return (n & 1) ? n * ((n-1)/2) : (n/2) * (n-1);
    if (k == 3) {
        long long a = n, b = n - 1, c = n - 2;
        ((a & 1) ? b : a) /= 2;
        (a % 3 == 0 ? a : b % 3 == 0 ? b : c) /= 3;
        return a * b * c;
    }
    long long result = 1;
    for (long long i = 1; i <= k; ++i)
        result = __int128_t(result) * (n - k + i) / i;
    return result;
}
''',
    "randint": '''
long long py_randint(long long lo, long long hi) {
    static mt19937_64 engine(random_device{}());
    if (hi < lo) throw invalid_argument("empty random range");
    return uniform_int_distribution<long long>(lo, hi)(engine);
}
''',
    "float": '''
string py_float(double x) {
    if (!isfinite(x)) return isnan(x) ? "nan" : x < 0 ? "-inf" : "inf";
    char buffer[64];
    bool scientific = abs(x) >= 1e16 || (x != 0 && abs(x) < 1e-4);
    auto fmt = scientific ? chars_format::scientific : chars_format::fixed;
    string s(buffer, to_chars(buffer, buffer + sizeof(buffer), x, fmt).ptr);
    if (!scientific && s.find('.') == string::npos) s += ".0";
    return s;
}
''',
    "input": r'''
string py_input(bool keep_newline = false) {
    string line;
    if (getline(cin, line) && keep_newline && !cin.eof()) line += '\n';
    return line;
}
''',
    "int_line": '''
// Consumed by py_scan before the next read. Whitespace includes the line ending.
string_view py_int_line() {
    static string line;
    if (!getline(cin, line)) return {};
    return line;
}
''',
    "digit": '''
long long py_digit(char c) {
    if (c < '0' || c > '9') throw invalid_argument("invalid digit");
    return c - '0';
}
''',
    "scan": '''
template<class Emit>
void py_scan(string_view line, Emit emit) {
    const char* p = line.data();
    const char* end = p + line.size();
    while (p != end) {
        while (p != end && *p <= ' ') ++p;
        if (p == end) break;
        if (*p == '+') ++p;
        long long x;
        auto [next, error] = from_chars(p, end, x);
        if (error != errc{}) throw invalid_argument("invalid integer");
        emit(x);
        p = next;
    }
}
''',
    "unpack": '''
template<size_t N>
array<long long, N> py_unpack(string_view line) {
    array<long long, N> values;
    size_t i = 0;
    py_scan(line, [&](long long x) {
        if (i == N) throw invalid_argument("too many integers");
        values[i++] = x;
    });
    if (i != N) throw invalid_argument("too few integers");
    return values;
}
''',
    "ints": '''
vector<long long> py_ints(string_view line) {
    vector<long long> out;
    py_scan(line, [&](long long x) { out.push_back(x); });
    return out;
}
''',
    "sum_ints": '''
long long py_sum_ints(string_view line) {
    long long total = 0;
    py_scan(line, [&](long long x) { total += x; });
    return total;
}
''',
    "extreme_ints": '''
template<bool Max>
long long py_extreme_ints(string_view line) {
    long long best = 0;
    bool found = false;
    py_scan(line, [&](long long x) {
        if (!found || (Max ? x > best : x < best)) best = x;
        found = true;
    });
    if (!found) throw invalid_argument("empty sequence");
    return best;
}
''',
    "split": '''
template<class T>
vector<T> py_split(const string& line) {
    istringstream in(line);
    vector<T> out;
    for (T item; in >> item;) out.push_back(item);
    return out;
}
''',
    "strip": r'''
string py_strip(string s, bool left, bool right) {
    const char* space = " \t\r\n\v\f";
    if (right) s.erase(s.find_last_not_of(space) + 1);
    if (left) s.erase(0, s.find_first_not_of(space));
    return s;
}
''',
    "chars": '''
vector<string> py_chars(const string& s) {
    vector<string> out;
    for (char c : s) out.emplace_back(1, c);
    return out;
}
''',
    "repeat": '''
template<class T>
T py_repeat(const T& items, long long n) {
    T out;
    if (n <= 0 || items.empty()) return out;
    out.reserve(items.size() * n);
    while (n--) out.insert(out.end(), items.begin(), items.end());
    return out;
}
''',
    "join": '''
template<class T>
string py_join(const string& sep, const T& values) {
    string out;
    bool first = true;
    for (const auto& item : values) {
        if (!first) out += sep;
        first = false;
        out += item;
    }
    return out;
}
''',
    "print_ints": '''
template<class T>
void py_print_ints(const T& values, string_view sep) {
    string out;
    bool first = true;
    for (long long x : values) {
        if (!first) out += sep;
        first = false;
        char digits[21];
        out.append(digits, to_chars(digits, digits + sizeof(digits), x).ptr);
        if (out.size() >= 65536) {
            cout << out;
            out.clear();
        }
    }
    cout << out;
}
''',
    "floor_div": '''
long long py_floor_div(long long a, long long b) {
    long long r = a % b;
    return a / b - (r != 0 && (r < 0) != (b < 0));
}
''',
    "mod": '''
template<class T> long long py_mod(T a, long long b) {
    long long r = a % b;
    return r && (r < 0) != (b < 0) ? r + b : r;
}
''',
    "pow": '''
long long py_pow(long long x, long long n) {
    if (n < 0) throw domain_error("negative exponent");
    long long result = 1;
    for (; n; n >>= 1) {
        if (n & 1) result *= x;
        if (n > 1) x *= x;
    }
    return result;
}
''',
    "pow_mod": '''
template<class Product>
long long py_pow_mod(long long x, long long n, long long mod) {
    if (n < 0 || mod <= 0) throw domain_error("unsupported pow arguments");
    long long result = 1 % mod;
    x %= mod;
    if (x < 0) x += mod;
    for (; n; n >>= 1) {
        if (n & 1) result = Product(result) * x % mod;
        x = Product(x) * x % mod;
    }
    return result;
}
''',
    "pow_mod_auto": '''
long long py_pow_mod_auto(long long x, long long n, long long mod) {
    if (mod <= 4294967296LL) return py_pow_mod<unsigned long long>(x, n, mod);
    return py_pow_mod<unsigned __int128>(x, n, mod);
}
''',
    "isqrt": '''
long long py_isqrt(long long x) {
    unsigned long long r = sqrt(x), n = x;
    if (r * r > n) --r;
    if ((r + 1) * (r + 1) <= n) ++r;
    return r;
}
''',
    "at": '''
template<class T>
decltype(auto) py_at(T&& a, long long i) {
    return a[i < 0 ? i + a.size() : i];
}
''',
    "slice": '''
template<bool Sum = false, class T>
auto py_slice(const T& a, optional<long long> start, optional<long long> stop, long long step) {
    if (!step) throw domain_error("zero slice step");
    long long size = a.size();
    auto index = [&](long long i) {
        long long lo = step > 0 ? 0 : -1;
        return clamp(i < 0 ? size + i : i, lo, size + lo);
    };
    long long first = start ? index(*start) : (step > 0 ? 0 : size - 1);
    long long last = stop ? index(*stop) : (step > 0 ? size : -1);
    using Number = conditional_t<is_same_v<typename T::value_type, double>, double, long long>;
    conditional_t<Sum, Number, T> out{};
    for (long long i = first; step > 0 ? i < last : i > last; i += step) {
        if constexpr (Sum) out += a[i];
        else out.push_back(a[i]);
    }
    return out;
}
''',
    "pop": '''
template<class T>
typename T::value_type py_pop(T& values) {
    typename T::value_type item = values.back();
    values.pop_back();
    return item;
}
''',
    "popleft": '''
template<class T>
auto py_popleft(T& values) {
    auto item = values.front();
    values.pop_front();
    return item;
}
''',
    "heappop": '''
template<class T>
auto py_heappop(T& values) {
    ranges::pop_heap(values, greater<>());
    auto item = values.back();
    values.pop_back();
    return item;
}
''',
    "sum": '''
template<class T>
auto py_sum(const T& values) {
    return accumulate(values.begin(), values.end(), typename T::value_type{} + 0LL);
}
''',
    "sum_range": '''
long long py_sum_range(long long n) {
    if (n <= 1) return 0;
    return (n / 2) * (n % 2 ? n : n - 1);
}
''',
    "accumulate": '''
template<class T>
T py_accumulate(T values) {
    partial_sum(values.begin(), values.end(), values.begin());
    return values;
}
''',
    "index": '''
template<class T, class U>
long long py_index(const T& values, const U& item) {
    auto it = find(values.begin(), values.end(), item);
    if (it == values.end()) throw out_of_range("item not found");
    return it - values.begin();
}
''',
    "counts": '''
template<class T>
vector<long long> py_counts(const T& values) {
    unordered_map<typename T::value_type, size_t> index;
    vector<long long> counts;
    for (const auto& x : values) {
        auto [it, added] = index.try_emplace(x, counts.size());
        if (added) counts.push_back(0);
        ++counts[it->second];
    }
    return counts;
}
''',
    "factorial": '''
long long py_factorial(long long n) {
    long long result = 1;
    for (long long i = 2; i <= n; ++i) result *= i;
    return result;
}
''',
    "sorted": '''
template<class T>
T py_sorted(T values, bool reverse) {
    sort(values.begin(), values.end());
    if (reverse) std::reverse(values.begin(), values.end());
    return values;
}
''',
    "range": '''
vector<long long> py_range(long long start, long long end, long long step) {
    if (!step) throw domain_error("zero range step");
    vector<long long> out;
    for (long long i = start; step > 0 ? i < end : i > end; i += step) out.push_back(i);
    return out;
}
''',
}


@dataclass
class Type:
    kind: str
    args: tuple = ()

    def __str__(self):
        if not self.args:
            return self.kind or "long long"
        return f"{self.kind}<{', '.join(map(str, self.args))}>"

    def element(self):
        if self.kind == "string":
            return STRING
        if self.kind in ("vector", "deque", "set", "map") or self.kind in SORTED:
            return self.args[0]
        return None

    def contains(self, other):
        return self is other or any(t.contains(other) for t in self.args)


INT = Type("long long")
FLOAT = Type("double")
BOOL = Type("bool")
STRING = Type("string")
VOID = Type("void")
NUMBERS = (INT, FLOAT, BOOL)


def split_cpp_types(text):
    # Separate parameters without splitting nested templates such as vector<pair<int, int>>.
    parts = []
    start = depth = 0
    for i, char in enumerate(text):
        if char == "<" and "=" not in text[start:i]:
            depth += 1
        elif char == ">" and depth:
            depth -= 1
        elif char == "," and not depth:
            parts.append(text[start:i].strip())
            start = i + 1
    if text:
        parts.append(text[start:].strip())
    return parts


@dataclass
class Value:
    code: str
    type: Type
    character: str | None = None

    def __str__(self):
        return self.code


def literal(text):
    # Octal escapes have a fixed maximum length, even before another digit.
    escaped = "".join({"\n": r"\n", "\t": r"\t", "\r": r"\r", '"': r'\"', "\\": r"\\"}.get(
        c, c if c.isprintable() or ord(c) > 127 else f"\\{ord(c):03o}") for c in text)
    return f'"{escaped}"s'


def dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{dotted(node.value)}.{node.attr}"
    return ""


def printed_join(call):
    if called(call, "print") and len(call.args) == 1:
        arg = call.args[0]
        if (isinstance(arg, ast.Call) and isinstance(arg.func, ast.Attribute) and arg.func.attr == "join"
                and isinstance(arg.func.value, ast.Constant) and isinstance(arg.func.value.value, str)
                and len(arg.args) == 1 and not arg.keywords):
            return arg
    return None


OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.BitOr: "|", ast.BitAnd: "&",
       ast.BitXor: "^", ast.LShift: "<<", ast.RShift: ">>", ast.Eq: "==", ast.NotEq: "!=",
       ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}
CONSTANT_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
                ast.LShift: operator.lshift, ast.Pow: operator.pow}
READLINES = {"sys.stdin.readline", "sys.stdin.buffer.readline", "stdin.readline", "stdin.buffer.readline"}
READ_ALL = {"sys.stdin.read", "sys.stdin.buffer.read", "stdin.read", "stdin.buffer.read"}


class CppConverter:
    def __init__(self, filename):
        self.filename = filename
        self.empty_types = {}

    def fail(self, node, detail=None):
        if isinstance(node, ast.ClassDef):
            detail = f"自動差し替えできないクラス {node.name}"
        detail = detail or type(node).__name__
        raise SyntaxError(f"C++ β版では {detail} に対応していません",
                          (self.filename, node.lineno, node.col_offset + 1, None))

    def helper(self, name):
        self.helpers.setdefault(name, HELPERS[name].strip())
        return "py_" + name

    def fresh(self):
        return f"tmp{next(self.serial)}"

    def emit(self, code, node=None):
        for line in code.split("\n"):
            self.lines.append(("    " * self.indent + line, node.lineno if node else None))

    def convert(self, program, header):
        self.program = program
        tree, source = program.tree, program.source
        self.single_write = {name for name, times in program.stores.items() if times == 1}
        self.loads = Counter({name: len(refs) for name, refs in program.uses.items()})
        self.loads.update(n.target.id for n in program.parents
                          if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name))
        # Repeating the exact same import is common in concatenated snippets.
        imports = Counter((a.asname or a.name, f"{s.module}.{a.name}")
                          for s in tree.body if isinstance(s, ast.ImportFrom) and not s.level and s.module
                          for a in s.names if a.name != "*")
        self.repeated_imports = {var: path for (var, path), n in imports.items()
                                 if n > 1 and n == program.bindings[var] and not program.bindings["*"]}
        self.list_params = {param for _, param in program.list_arguments_for_string_parameters()}
        self.string_inputs = {assignment_name(n) for n in program.parents
                              if assignment_name(n) and called(n.value, "input")}
        for n, parent in program.parents.items():
            if (isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)
                    and not isinstance(parent, ast.comprehension)
                    and not (assignment_name(parent) and called(parent.value, "input"))):
                self.string_inputs.discard(n.id)
        self.loop_locals = set()
        self.int_casts = set()
        self.output_casts = set()
        self.output_joins = set()
        self.print_strings = set()
        for loop in program.parents:
            if isinstance(loop, ast.For) and isinstance(loop.target, ast.Name) and loop.target.id in self.single_write:
                name = loop.target.id
                reads = sum(n.id == name and isinstance(n.ctx, ast.Load)
                            for stmt in loop.body for n in ast.walk(stmt) if isinstance(n, ast.Name))
                if reads == self.loads[name]:
                    self.loop_locals.add(loop.target)
        # Learn the element types of empty containers from writes, then emit
        # their constructors with the inferred types, including nested lists.
        for attempt in range(2):
            self.infer = attempt == 0
            self.serial = count(1)
            self.helpers = {}
            self.warnings = list(program.libraries.warnings)
            self.callbacks = {}
            self.redirect = False
            self.lines = []
            self.indent = 1
            self.variables = {}
            self.functions = {}
            self.aliases = {}
            self.constants = {}
            self.nonnegative = set()
            self.int_readers = {}
            self.break_flags = []
            self.returns = None
            self.scope(tree.body)
            if not self.empty_types:
                break
            if self.infer:
                self.prepare_integer_output()

        original = source.removesuffix("\n").split("\n") if source else []
        preamble = header.replace("# ", "// ")
        for line in original:
            # C++ splices backslash-newline pairs before stripping comments.
            suffix = " //" if line.rstrip().endswith("\\") else ""
            preamble += f"// {line}{suffix}\n" if line else "//\n"
        preamble += "\n#include <bits/stdc++.h>\nusing namespace std;\n\n"
        if program.libraries.classes or program.libraries.functions:
            preamble += cpp_source(program.libraries.classes, program.libraries.functions)
        for helper in self.helpers.values():
            preamble += helper + "\n\n"
        params = "int argc, char** argv" if self.redirect else ""
        preamble += "int main(" + params + ") {\n    ios::sync_with_stdio(false);\n    cin.tie(nullptr);\n"
        code = preamble + "".join(line + "\n" for line, _ in self.lines) + "    return 0;\n}\n"
        locations = [None] * preamble.count("\n") + [loc for _, loc in self.lines] + [None] * 3
        return code, locations

    def prepare_integer_output(self):
        # The only uses must be append(str(integer)) and print(sep.join(items)).
        # Keep integers until output, without changing lists read by other code.
        initial = {assignment_name(n): n.value for n in self.program.parents if assignment_name(n)}
        for node in self.program.parents:
            join = printed_join(node)
            if join is None or not isinstance(join.args[0], ast.Name):
                continue
            items = initial.get(join.args[0].id)
            cast = self.program.output_list_cast(join, items)
            if cast in self.int_casts:
                self.empty_types[items] = Type("vector", (INT,))
                self.output_casts.add(cast)
                self.output_joins.add(join)

    def empty(self, node, kind, size=1):
        return self.empty_types.setdefault(node, Type(kind, tuple(Type("") for _ in range(size))))

    def child_scope(self):
        # Share helpers, diagnostics, inferred types and temporary numbering.
        child = copy(self)
        child.lines = []
        child.variables = self.variables.copy()
        child.functions = self.functions.copy()
        child.callbacks = self.callbacks.copy()
        child.aliases = self.aliases.copy()
        child.constants = self.constants.copy()
        child.nonnegative = self.nonnegative.copy()
        child.int_readers = self.int_readers.copy()
        child.break_flags = []
        child.returns = []
        return child

    def match(self, node, expected, actual):
        if expected is None or actual is None:
            self.fail(node, "この要素型")
        if expected == actual:
            return
        if not expected.kind and actual.contains(expected) or not actual.kind and expected.contains(actual):
            self.fail(node, "再帰的なコンテナ型")
        if not expected.kind:
            expected.kind, expected.args = actual.kind, actual.args
        elif not actual.kind:
            actual.kind, actual.args = expected.kind, expected.args
        elif expected.kind == actual.kind and len(expected.args) == len(actual.args):
            for a, b in zip(expected.args, actual.args):
                self.match(node, a, b)
        elif not (expected == INT and actual == BOOL or expected == FLOAT and actual in NUMBERS):
            self.fail(node, f"{expected} と {actual} の型の混在")

    def scope_hints(self, nodes):
        # A literal zero may also be a floating-point search bound. Track
        # assignments from true division and math functions within this scope.
        self.float_names = set()
        self.list_names = set()
        assigns = [(assignment_name(n), n.value) for n in nodes if assignment_name(n)]
        for name, value in assigns:
            if isinstance(value, ast.List) and not value.elts and name in self.single_write:
                self.list_names.add(name)
            if (isinstance(value, ast.BinOp) and isinstance(value.op, ast.Div)
                    or isinstance(value, ast.Call) and self.program.safe_path(value.func) in
                    ("math.hypot", "math.sqrt", "time.time")):
                self.float_names.add(name)
        for name, value in assigns:
            if dotted(value) in self.float_names:
                self.float_names.add(name)
        for name, value in assigns:
            if name in self.float_names and isinstance(value, ast.Constant) and self.constant(value) == 0:
                self.float_initializers.add(value)

    def scope(self, body, params=(), plan=None):
        # Python if/for/while blocks share their enclosing function's locals.
        start = len(self.lines)
        self.locals = set(params)
        self.captured = set()
        self.declarations = []
        self.depth = self.indent
        self.float_initializers = set()
        nodes = list(function_body_nodes(body))
        self.scope_hints(nodes)
        if any(isinstance(n, ast.AugAssign) and isinstance(n.op, ast.Div) for n in nodes):
            assignments = {assignment_name(n): n.value for n in nodes if assignment_name(n)}
            for update, initial, total in self.program.divided_sums(nodes, binding_counts(nodes), assignments):
                self.float_initializers.update((initial, total))
                self.warnings.append((update.lineno, "除算を繰り返す項とその累積和を double で初期化しました"))
        if plan is None:
            self.block(body)
        else:
            self.block(body[:-2])
            self.tree_dp(plan, params)
            self.statement(body[-1])
        self.lines[start:start] = self.declarations

    def tree_dp(self, plan, params):
        """Suspend the parent iteration and move its DP vector into a stack frame."""
        init, loop, descend = plan.init, plan.loop, plan.descend
        vertex, parent = (self.variables[name] for name in params)
        graph = self.expr(loop.iter.value)
        state = self.variables[assignment_name(init)]
        stack, pos = self.fresh(), self.fresh()
        self.emit(f"vector<tuple<long long, long long, size_t, {state.type}>> {stack};", loop)
        self.emit(f"size_t {pos} = 0;", loop)
        self.emit("while (true) {", loop)
        self.indent += 1
        self.emit(f"if ({pos} < {graph}[{vertex}].size()) {{", loop)
        self.indent += 1
        self.bind(loop.target, Value(f"{graph}[{vertex}][{pos}++]", INT))
        child = self.variables[loop.target.id]
        self.emit(f"if ({child} == {parent}) continue;", loop.body[0])
        self.emit(f"{stack}.emplace_back({vertex}, {parent}, {pos}, move({state}));", descend)
        self.emit(f"{parent} = {vertex};", descend)
        self.emit(f"{vertex} = {child};", descend)
        self.emit(f"{pos} = 0;", descend)
        self.statement(init)
        self.emit("continue;", descend)
        self.indent -= 1
        self.emit("}", loop)
        self.emit(f"if ({stack}.empty()) break;", loop)
        self.emit(f"{child} = {vertex};", descend)
        self.bind(descend.targets[0], Value(f"move({state})", state.type))
        self.emit(f"tie({vertex}, {parent}, {pos}, {state}) = move({stack}.back());", descend)
        self.emit(f"{stack}.pop_back();", descend)
        self.break_flags.append(None)
        self.block(loop.body[2:])
        self.break_flags.pop()
        self.indent -= 1
        self.emit("}", loop)
        self.warnings.append((loop.lineno, "木 DP の再帰呼び出しを明示的なスタックに変換しました"))

    def block(self, body):
        statements = enumerate(body)
        for i, statement in statements:
            if isinstance(statement, ast.Assign) and self.split_casts(statement, body, i, statements):
                continue
            if (isinstance(statement, ast.AugAssign) and isinstance(statement.op, ast.Mult)
                    and i + 1 < len(body) and self.guarded_product(statement, body[i + 1])):
                next(statements)
                continue
            self.statement(statement)

    def split_casts(self, stmt, body, index, statements):
        # f, i, s = input().split() followed immediately by f = int(f), i = int(i).
        if not (len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Tuple)
                and isinstance(stmt.value, ast.Call) and dotted(stmt.value.func).endswith(".split")
                and all(isinstance(t, ast.Name) for t in stmt.targets[0].elts)):
            return False
        fields = stmt.targets[0].elts
        casts = set()
        for update in body[index+1:index+1+len(fields)]:
            name = assignment_name(update)
            if not (name and name not in casts and any(t.id == name for t in fields)
                    and called(update.value, "int") and self.program.builtin(update.value.func, "int")
                    and not update.value.keywords and len(update.value.args) == 1
                    and dotted(update.value.args[0]) == name):
                break
            casts.add(name)
        if not casts:
            return False
        seq = self.expr(stmt.value)
        tmp = self.fresh()
        self.emit(f"auto {tmp} = {seq};", stmt)
        for i, t in enumerate(fields):
            value = Value(f"{tmp}[{i}]", seq.type.element())
            self.bind(t, self.cast(t, "int", value) if t.id in casts else value)
        for _ in casts:
            next(statements)
        return True

    def guarded_product(self, update, guard):
        # Compare before narrowing when an excessive product exits the function.
        if not (isinstance(update.target, ast.Name) and isinstance(guard, ast.If)
                and not guard.orelse and len(guard.body) == 1 and isinstance(guard.body[0], ast.Return)
                and isinstance(guard.body[0].value, ast.Constant) and isinstance(guard.test, ast.Compare)
                and dotted(guard.test.left) == update.target.id and len(guard.test.ops) == 1
                and isinstance(guard.test.ops[0], (ast.Gt, ast.GtE))):
            return False
        limit = guard.test.comparators[0]
        if (not isinstance(limit, ast.Name) and self.constant(limit) is None) or dotted(limit) == update.target.id:
            return False
        left, right, bound = self.expr(update.target), self.expr(update.value), self.expr(limit)
        if not left.type == right.type == bound.type == INT:
            return False
        wide = self.fresh()
        self.warnings.append((update.lineno, "上限判定まで積を 128 ビットで保持します。"
                              "判定を通過した積が符号付き 64 ビットに収まることを確認してください"))
        self.emit(f"__int128 {wide} = (__int128){left} * {right};", update)
        self.emit(f"if ({wide} {OPS[type(guard.test.ops[0])]} {bound}) {{", guard)
        self.indent += 1
        self.statement(guard.body[0])
        self.indent -= 1
        self.emit("}", guard)
        self.emit(f"{left} = static_cast<long long>({wide});", update)
        return True

    def bind(self, node, value):
        if value.type == VOID:
            self.fail(node, "戻り値のない呼び出しの代入")
        if isinstance(node, ast.Name):
            name = node.id
            self.constants.pop(name, None)
            self.nonnegative.discard(name)
            prefix = ""
            if name not in self.locals:
                self.locals.add(name)
                identifier = self.fresh() if name in self.variables or name == "_" else "v_" + name
                self.variables[name] = Value(identifier, value.type)
                if self.indent == self.depth:
                    implicit = value.type.kind in self.program.libraries.classes or value.type.kind == "py_iter"
                    prefix = "auto " if implicit else f"{value.type} "
                elif value.type.kind in self.program.libraries.classes or value.type.kind == "py_iter":
                    self.fail(node, "ブロック内でのライブラリの初期化")
                else:
                    declaration = f"{value.type} {identifier}{{}};"
                    self.declarations.append(("    " * self.depth + declaration, node.lineno))
            target = self.variables[name]
            self.match(node, target.type, value.type)
            self.emit(f"{prefix}{target} = {value};", node)
        elif isinstance(node, (ast.List, ast.Tuple)):
            tmp = self.fresh()
            self.emit(f"auto {tmp} = {value};", node)
            if (value.type.kind == "vector" and node.elts and isinstance(node.elts[-1], ast.Starred)
                    and all(isinstance(item, ast.Name) for item in node.elts[:-1])):
                count = len(node.elts) - 1
                self.emit(f'if ({tmp}.size() < {count}) throw invalid_argument("too few values");', node)
                for i, target in enumerate(node.elts[:-1]):
                    self.bind(target, Value(f"{tmp}[{i}]", value.type.element()))
                self.emit(f"{tmp}.erase({tmp}.begin(), {tmp}.begin() + {count});", node)
                self.bind(node.elts[-1].value, Value(f"move({tmp})", value.type))
                return
            if not value.type.kind and self.infer:
                items = [Value(tmp, Type("")) for _ in node.elts]
            elif value.type.kind == "tuple":
                if len(value.type.args) != len(node.elts):
                    self.fail(node, "要素数の異なるタプル代入")
                items = [Value(f"get<{i}>({tmp})", t) for i, t in enumerate(value.type.args)]
            elif value.type.kind in ("vector", "deque"):
                items = [Value(f"{tmp}[{i}]", value.type.element()) for i in range(len(node.elts))]
            else:
                self.fail(node, "このアンパック")
            for target, item in zip(node.elts, items):
                self.bind(target, item)
        elif isinstance(node, ast.Subscript):
            target = self.expr(node)
            self.match(node, target.type, value.type)
            self.emit(f"{target} = {value};", node)
        else:
            self.fail(node)

    def statement(self, node):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                if alias.asname:
                    self.aliases[alias.asname] = alias.name
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            if node.value is None:
                return
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            reader = self.program.safe_path(node.value) or dotted(node.value)
            if len(targets) == 1 and isinstance(targets[0], ast.Name) and reader in READERS | READLINES | READ_ALL:
                self.aliases[targets[0].id] = reader
                return
            target = targets[0]
            if (len(targets) == 1 and isinstance(target, ast.Tuple) and len(target.elts) == 2
                    and isinstance(node.value, ast.Tuple) and len(node.value.elts) == 2
                    and all(isinstance(n, ast.Name) and n.id in self.variables for n in target.elts)
                    and [n.id for n in target.elts] == [dotted(n) for n in reversed(node.value.elts)]):
                a, b = (self.variables[t.id] for t in target.elts)
                if a.type == b.type:
                    self.emit(f"swap({a}, {b});", node)
                    return
            if (len(targets) == 1 and isinstance(target, (ast.Tuple, ast.List))
                    and not any(isinstance(t, ast.Starred) for t in target.elts)
                    and (line := self.int_line(node.value)) is not None):
                read = self.helper("unpack")
                value = Value(f"{read}<{len(target.elts)}>({line})", Type("vector", (INT,)))
            else:
                value = self.expr(node.value)
            if node.value in self.float_initializers:
                value = Value(f"double({value})", FLOAT)
            # A straight-line assignment may change the C++ type. Compute its RHS
            # first and bind subsequent uses to a fresh name, never across a branch.
            if (len(targets) == 1 and isinstance(target, ast.Name) and target.id in self.locals
                    and self.indent == self.depth and target.id not in self.captured
                    and self.variables[target.id].type != value.type
                    and (value.type not in NUMBERS or self.variables[target.id].type not in NUMBERS)):
                self.locals.remove(target.id)
            if value.type.kind in ("vector", "deque", "map", "set") and (
                    len(targets) > 1 or isinstance(node.value, ast.Name)
                    or isinstance(node.value, ast.Subscript) and not isinstance(node.value.slice, ast.Slice)):
                self.warnings.append((node.lineno, "コンテナはコピーされます。代入後の変更は共有されません"))
            if len(targets) > 1:
                tmp = self.fresh()
                self.emit(f"auto {tmp} = {value};", node)
                value = Value(tmp, value.type)
            for target in targets:
                self.bind(target, value)
                if isinstance(target, ast.Name) and target.id in self.single_write and value.type == INT:
                    number = self.constant(node.value)
                    if number is not None:
                        self.constants[target.id] = number
        elif isinstance(node, ast.AugAssign):
            target, right = self.expr(node.target), self.expr(node.value)
            if type(node.op) in OPS and (target.type in NUMBERS or target.type == STRING and isinstance(node.op, ast.Add)):
                self.match(node, target.type, right.type)
                self.emit(f"{target} {OPS[type(node.op)]}= {right};", node)
            else:
                value = self.binary(node, target, right)
                self.match(node, target.type, value.type)
                self.emit(f"{target} = {value};", node)
        elif isinstance(node, ast.Expr):
            call = node.value
            if isinstance(call, ast.Constant):
                return
            if called(call, "print"):
                self.print_call(call)
            elif (isinstance(call, ast.Call) and self.program.safe_path(call.func) == "sys.stdout.write"
                  and len(call.args) == 1 and not call.keywords):
                item = self.expr(call.args[0])
                self.match(call, STRING, item.type)
                self.emit(f"cout << ({item});", node)
            elif (isinstance(call, ast.Call) and len(call.args) == 1 and not call.keywords
                  and (self.program.builtin(call.func, "exit") or self.program.builtin(call.func, "quit")
                       or self.program.safe_path(call.func) == "sys.exit")
                  and called(call.args[0], "print") and self.program.builtin(call.args[0].func, "print")):
                self.print_call(call.args[0])
                self.emit("exit(0);", node)
            elif isinstance(call, ast.Call) and dotted(call.func) in (
                    "sys.setrecursionlimit", "sys.set_int_max_str_digits", "pypyjit.set_param"):
                return
            else:
                self.emit(f"{self.expr(call)};", node)
        elif isinstance(node, ast.If):
            redirect = self.program.stdin_redirect
            if (redirect and node.body == [redirect[1]] and not node.orelse
                    and not self.program.bindings["len"] and ast.unparse(node.test) == "len(sys.argv) == 2"
                    and ast.unparse(redirect[1].value) == "open(sys.argv[1])" and dotted(redirect[2]) == "sys.stdin"):
                self.redirect = True
                self.emit('if (argc == 2 && !freopen(argv[1], "r", stdin)) return 1;', node)
                return
            self.emit(f"if ({self.truth(self.expr(node.test))}) {{", node)
            self.indent += 1
            self.block(node.body)
            self.indent -= 1
            if node.orelse:
                self.emit("} else {", node)
                self.indent += 1
                self.block(node.orelse)
                self.indent -= 1
            self.emit("}", node)
        elif isinstance(node, ast.For) and self.sort_rows(node):
            return
        elif isinstance(node, (ast.For, ast.While)):
            flag = self.fresh() if node.orelse else None
            if flag:
                self.emit(f"bool {flag} = true;", node)
            self.break_flags.append(flag)
            if isinstance(node, ast.For):
                self.loop(node.target, node.iter)
            else:
                self.emit(f"while ({self.truth(self.expr(node.test))}) {{", node)
                self.indent += 1
            self.block(node.body)
            self.indent -= 1
            self.emit("}", node)
            self.break_flags.pop()
            if flag:
                self.emit(f"if ({flag}) {{", node)
                self.indent += 1
                self.block(node.orelse)
                self.indent -= 1
                self.emit("}", node)
        elif isinstance(node, (ast.Break, ast.Continue)) and self.break_flags:
            if isinstance(node, ast.Break) and self.break_flags[-1]:
                self.emit(f"{self.break_flags[-1]} = false;", node)
            self.emit("break;" if isinstance(node, ast.Break) else "continue;", node)
        elif isinstance(node, ast.FunctionDef):
            self.captured.update(n.id for n in ast.walk(node) if isinstance(n, ast.Name))
            # Instantiate tree operations at the constructor, when T and F are known.
            refs = self.program.uses.get(node.name, ())
            if (not refs and node in self.program.plain_functions and not node.args.defaults
                    and not node.args.kwonlyargs and not node.args.posonlyargs
                    and not any(isinstance(n, ast.Call) for part in [node.args, node.returns] if part
                                for n in ast.walk(part))):
                return
            if (self.program.libraries.classes and not node.decorator_list
                    and not node.args.defaults and not node.args.kwonlyargs
                    and all(isinstance(parent := self.program.parents[r], ast.Call)
                        and dotted(parent.func) in TREES | {"SparseTable"}
                        and dotted(parent.func) in self.program.libraries.classes and r in parent.args
                        for r in refs)):
                self.callbacks[node.name] = node
            else:
                self.function(node)
        elif isinstance(node, ast.Assert):
            self.emit(f"assert(({self.truth(self.expr(node.test))}));", node)
        elif isinstance(node, ast.Global) and self.returns is not None:
            if any(name not in self.variables for name in node.names):
                self.fail(node, "未定義のグローバル変数")
            self.locals.update(node.names)
            self.captured.update(node.names)
        elif isinstance(node, ast.Return) and self.returns is not None:
            if called(node.value, "print") and self.program.builtin(node.value.func, "print"):
                self.print_call(node.value)
                value = Value("", VOID)
            else:
                value = self.expr(node.value) if node.value else Value("", VOID)
            self.returns.append(value.type)
            self.emit(f"return {value};" if value.code else "return;", node)
        elif not isinstance(node, ast.Pass):
            self.fail(node)

    def function(self, node, inferred=()):
        args = node.args
        cached = len(node.decorator_list) == 1 and self.program.cache_reference(node.decorator_list[0]) is not None
        if (node.decorator_list and not cached or args.defaults or args.vararg or args.kwarg or args.kwonlyargs
                or args.posonlyargs):
            self.fail(node, "デコレータや特殊な引数を持つ関数")
        params = {}
        callsites = [self.program.parents[r] for r in self.program.uses_of(node.name)
                     if called(self.program.parents[r], node.name)]
        for index, arg in enumerate(args.args):
            if not arg.annotation and not inferred and callsites:
                actuals = [c.args[index] for c in callsites if len(c.args) > index]
                if len(actuals) == len(callsites) and all(dotted(a) in self.float_names for a in actuals):
                    params[arg.arg] = FLOAT
                    continue
                if (len(actuals) == len(callsites) and all(dotted(a) in self.list_names for a in actuals)
                        and any(isinstance(n, ast.For) and dotted(n.iter) == arg.arg for n in ast.walk(node))):
                    params[arg.arg] = Type("vector", (INT,))
                    continue
                if len(actuals) == len(callsites) and all(
                        called(a, "input") or dotted(a) in self.string_inputs
                        or isinstance(a, ast.Subscript) and isinstance(a.slice, ast.Slice)
                        and dotted(a.value) in self.string_inputs for a in actuals):
                    params[arg.arg] = STRING
                    continue
                uses = [n for n in ast.walk(node) if isinstance(n, ast.Name) and n.id == arg.arg]
                if (uses and not cached and not any(called(n, node.name) for n in ast.walk(node))
                        and all(called(call := self.program.parents[n], arg.arg)
                                and isinstance(test := self.program.parents[call], (ast.If, ast.While))
                                and test.test is call for n in uses)
                        and all(isinstance(a, ast.Name) for a in actuals)):
                    params[arg.arg] = Type("auto")
                    continue
            if inferred and not arg.annotation and len(args.args) == len(inferred):
                params[arg.arg] = inferred[len(params)]
                continue
            if arg in self.list_params:
                params[arg.arg] = Type("vector", (INT,))
                self.warnings.append((arg.lineno, f"{arg.arg} にはリストが渡されるため str 注釈を外し、整数列として扱います"))
                continue
            name = dotted(arg.annotation) if arg.annotation else "int"
            if name not in ("int", "str", "bool", "float"):
                self.fail(arg, "この引数の型")
            params[arg.arg] = {"int": INT, "str": STRING, "bool": BOOL, "float": FLOAT}[name]
        child = self.child_scope()
        self.int_readers.pop(node.name, None)
        if not params and not cached and (line := self.int_line(single_return_expression(node), inline=True)) is not None:
            # Only inline standard input. A captured string may be shadowed at the call site.
            self.int_readers[node.name] = line
            return
        cpp_name = self.fresh() if node.name in self.functions else f"v_{node.name}"
        child.functions[node.name] = (cpp_name, params, INT)
        for name, typ in params.items():
            child.constants.pop(name, None)
            child.nonnegative.discard(name)
            child.variables[name] = Value("v_" + name, typ)
            if typ.kind == "auto":
                child.functions[name] = ("v_" + name, None, BOOL)
        child.indent += 2 if cached else 1
        plan = self.program.tree_dp(node) if node in self.program.plain_functions else None
        child.scope(node.body, params, plan)
        result = child.returns[0] if child.returns else VOID
        for other in child.returns:
            self.match(node, result, other)
        self.functions[node.name] = (cpp_name, params, result)
        signature = ", ".join(f"const {typ}& v_{name}" if typ.kind in ("vector", "auto") else f"{typ} v_{name}"
                              for name, typ in params.items())
        types = ", ".join(map(str, params.values()))
        if cached:
            if result == VOID:
                self.fail(node, "戻り値のない関数の cache")
            memo = self.fresh()
            self.emit(f"map<tuple<{types}>, {result}> {memo};", node)
        recursive = plan is None and any(called(n, node.name) for n in ast.walk(node))
        declaration = f"function<{result}({types})>" if recursive else "auto"
        self.emit(f"{declaration} {cpp_name} = [&]({signature}) -> {result} {{", node)
        if cached:
            keys = ", ".join("v_" + name for name in params)
            self.emit(f"    auto key = make_tuple({keys});", node)
            self.emit(f"    if (auto it = {memo}.find(key); it != {memo}.end()) return it->second;", node)
            self.emit(f"    return {memo}[key] = [&]() -> {result} {{", node)
        self.lines.extend(child.lines)
        if cached:
            self.emit("    }();", node)
        self.emit("};", node)

    def range_args(self, call):
        if call.keywords or not 1 <= len(call.args) <= 3:
            self.fail(call, "この range 呼び出し")
        args = [str(self.expr(a)) for a in call.args]
        if len(args) == 1:
            args.insert(0, "0LL")
        if len(args) == 2:
            args.append("1LL")
        return args

    def sort_rows(self, node):
        # Preserve mutation of the original rows. Only elide the Python loop
        # variable when every subsequent read follows a fresh assignment.
        if not (isinstance(node.target, ast.Name) and isinstance(node.iter, ast.Name)
                and len(node.body) == 1 and not node.orelse and isinstance(node.body[0], ast.Expr)):
            return False
        call = node.body[0].value
        name = node.target.id
        if not (isinstance(call, ast.Call) and dotted(call.func) == name + ".sort"
                and not call.args and not call.keywords and name not in self.captured):
            return False
        rows = self.expr(node.iter)
        if rows.type.kind != "vector" or rows.type.element().kind != "vector":
            return False
        for ref in self.program.uses_of(name):
            if ref.lineno <= node.end_lineno:
                continue
            stmt = ref
            while not isinstance(stmt, ast.stmt):
                stmt = self.program.parents[stmt]
            block = getattr(self.program.parents[stmt], "body", None)
            if not isinstance(block, list) or stmt not in block or not any(
                    s.lineno > node.end_lineno and assignment_name(s) == name for s in block[:block.index(stmt)]):
                return False
        self.emit(f"for (auto& row : {rows}) ranges::sort(row);", node)
        return True

    def choices(self, source):
        if not isinstance(source, ast.Call):
            return None
        path = self.program.safe_path(source.func) or self.repeated_imports.get(dotted(source.func))
        product = path == "itertools.product"
        if product and len(source.args) == 1 and [k.arg for k in source.keywords] in ([], ["repeat"]):
            width = self.expr(source.keywords[0].value) if source.keywords else Value("1LL", INT)
        elif path == "itertools.combinations" and len(source.args) == 2 and not source.keywords:
            width = self.expr(source.args[1])
        else:
            return None
        pool = source.args[0]
        if isinstance(pool, ast.Tuple):
            pool = ast.copy_location(ast.List(elts=pool.elts, ctx=ast.Load()), pool)
        values = self.sequence(source, self.expr(pool), "vector")
        if width.type != INT:
            self.fail(source, "整数以外の反復回数")
        mode = "true" if product else "false"
        state = self.fresh()
        kind = f"{self.helper('choices')}<{mode}, {values.type.element()}>"
        self.emit(f"for ({kind} {state}({values}, {width}); {state}.valid; {state}.advance()) {{", source)
        return Value(f"{state}.row", values.type)

    def loop(self, target, iterable):
        # Keep a separate counter only if Python reassigns the target or uses it after the loop.
        local = target in self.loop_locals and target.id not in self.variables and target.id != "_"
        index = self.fresh()
        nonnegative = False
        reverse = (called(iterable, "reversed") and self.program.builtin(iterable.func, "reversed")
                   and not iterable.keywords and len(iterable.args) == 1 and called(iterable.args[0], "range"))
        if reverse:
            iterable = iterable.args[0]
        if called(iterable, "range"):
            if local:
                index = "v_" + target.id
            start, end, step = self.range_args(iterable)
            nonnegative = ((len(iterable.args) == 1 or self.constant(iterable.args[0]) is not None)
                           and (len(iterable.args) < 3 or self.constant(iterable.args[2]) is not None))
            limit = self.fresh()
            init = f"long long {index} = {start}, {limit} = {end}"
            if reverse:
                if step != "1LL":
                    self.fail(iterable, "刻み幅付き range の reversed")
                init = f"long long {limit} = {start}, {index} = {end}"
                cond, advance = f"{index} > {limit}", ""
            elif step == "1LL":
                cond, advance = f"{index} < {limit}", f"++{index}"
            else:
                stride = self.fresh()
                init += f", {stride} = {step}"
                cond = f"{stride} && ({stride} > 0 ? {index} < {limit} : {index} > {limit})"
                advance = f"{index} += {stride}"
            self.emit(f"for ({init}; {cond}; {advance}) {{", iterable)
            if reverse:
                self.emit(f"    --{index};", iterable)
            item = Value(index, INT)
        elif (row := self.choices(iterable)) is not None:
            if (isinstance(target, (ast.List, ast.Tuple))
                    and not any(isinstance(t, ast.Starred) for t in target.elts)):
                self.indent += 1
                self.emit(f'if ({row}.size() != {len(target.elts)}) throw invalid_argument("unpack");', iterable)
                for i, elt in enumerate(target.elts):
                    self.bind(elt, Value(f"{row}[{i}]", row.type.element()))
                return
            item = row
            if local:
                index = "v_" + target.id
                self.emit(f"    const auto& {index} = {row};", iterable)
                item = Value(index, row.type)
        elif (isinstance(iterable, ast.Name) and iterable.id in self.variables
              and self.variables[iterable.id].type.kind == "py_iter"):
            cursor = self.variables[iterable.id]
            self.emit(f"while ({cursor}.more()) {{", iterable)
            item = Value(f"{cursor}.next()", cursor.type.args[0])
        else:
            enum = called(iterable, "enumerate")
            if enum:
                if iterable.keywords or not 1 <= len(iterable.args) <= 2:
                    self.fail(iterable, "この enumerate 呼び出し")
                counter = self.fresh()
                start = self.expr(iterable.args[1]) if len(iterable.args) == 2 else 0
                self.emit(f"long long {counter} = {start};", iterable)
            source = iterable.args[0] if enum else iterable
            if isinstance(source, ast.Tuple):
                source = ast.copy_location(ast.List(elts=source.elts, ctx=ast.Load()), source)
            if (called(source, "reversed") and self.program.builtin(source.func, "reversed")
                    and len(source.args) == 1 and not source.keywords):
                values = self.expr(source.args[0])
                if values.type.kind not in ("vector", "deque", "string"):
                    self.fail(source, "この reversed の引数")
                seq = Value(f"views::reverse({values})", values.type)
            elif (isinstance(source, ast.Call) and isinstance(source.func, ast.Attribute)
                    and source.func.attr in ("items", "values", "keys") and not source.args and not source.keywords):
                mapping = self.expr(source.func.value)
                if mapping.type.kind != "map":
                    self.fail(source, "辞書以外のビュー")
                key, val = mapping.type.args
                if source.func.attr == "items":
                    seq = Value(str(mapping), Type("vector", (Type("tuple", (key, val)),)))
                else:
                    typ = key if source.func.attr == "keys" else val
                    seq = Value(f"views::{source.func.attr}({mapping})", Type("vector", (typ,)))
            else:
                seq = self.expr(source)
            typ = seq.type.element()
            if typ is None:
                self.fail(iterable, "この反復対象")
            if local and not enum and seq.type.kind not in ("string", "map"):
                index = "v_" + target.id
            ref = "auto&&" if local and typ.kind in ("vector", "deque", "map", "set") else "const auto&"
            if local and typ in NUMBERS and seq.type.kind != "map":
                ref = str(typ)
            self.emit(f"for ({ref} {index} : {seq}) {{", iterable)
            item = Value(index, typ)
            if seq.type == STRING:
                item = Value(f"string(1, {index})", STRING)
            elif seq.type.kind == "map":
                item = Value(f"{index}.first", typ)
            if enum:
                item = Value(f"make_tuple({counter}++, {item})", Type("tuple", (INT, typ)))
        self.indent += 1
        if local and item.code == index:
            self.variables[target.id] = item
        elif isinstance(target, ast.Name) and target.id == "_" and not self.loads["_"]:
            pass
        else:
            self.bind(target, item)
        if nonnegative and isinstance(target, ast.Name) and target.id in self.single_write:
            self.nonnegative.add(target.id)

    def truth(self, value):
        if value.type.element() is not None:
            return f"!{value}.empty()"
        return str(value)

    def constant(self, node):
        """Recognize small integer expressions such as 10**9 + 7 without evaluating user code."""
        if isinstance(node, ast.Name):
            return self.constants.get(node.id)
        if isinstance(node, ast.Constant) and type(node.value) == int and node.value < 1 << 63:
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in CONSTANT_OPS:
            left, right, op = node.left, node.right, type(node.op)
        elif called(node, "pow") and len(node.args) == 2 and not node.keywords and "pow" not in self.functions:
            (left, right), op = node.args, ast.Pow
        else:
            return None
        a, b = self.constant(left), self.constant(right)
        if a is None or b is None or op in (ast.Pow, ast.LShift) and not 0 <= b <= 63:
            return None
        result = CONSTANT_OPS[op](a, b)
        return result if 0 <= result < 1 << 63 else None

    def stdin_line(self, line):
        parsed = self.program.integer_read(line)
        if parsed:
            read, _ = parsed
            if self.program.builtin(read.func, "input") or self.program.safe_path(read.func) in READLINES:
                return Value(f"{self.helper('int_line')}()", STRING)

    def int_line(self, node, *, inline=False):
        if not isinstance(node, ast.Call) or node.keywords:
            return None
        if not node.args:
            return self.int_readers.get(dotted(node.func))
        if self.program.builtin(node.func, "list") and len(node.args) == 1:
            return self.int_line(node.args[0], inline=inline)
        line = self.program.split_integers(node)
        if line is not None:
            self.helper("scan")
            return self.stdin_line(line) or (None if inline else self.expr(line))

    def expr(self, node):
        if isinstance(node, ast.Name):
            if node.id == "__name__":
                return Value('"__main__"s', STRING)
            if node.id in self.variables:
                value = self.variables[node.id]
                if node in self.print_strings:
                    return self.cast(node, "str", value)
                return value
            self.fail(node, f"未定義の名前 {node.id}")
        if isinstance(node, ast.Constant):
            value = node.value
            if isinstance(value, bool):
                return Value("true" if value else "false", BOOL)
            if isinstance(value, int):
                if value >= 1 << 63:
                    self.fail(node, "64 ビットに収まらない整数")
                return Value(f"{value}LL", INT)
            if isinstance(value, float):
                if value == float("inf"):
                    self.fail(node, "無限大")
                return Value(repr(value), FLOAT)
            if isinstance(value, str):
                char = None
                if len(value) == 1 and value.isascii() and value.isprintable():
                    char = r"'\''" if value == "'" else repr(value)
                return Value(literal(value), STRING, char)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            obj = self.variables.get(node.value.id)
            if obj and obj.type.kind == "CartesianTree":
                if node.attr in ("left", "right", "parent"):
                    return Value(f"{obj}.{node.attr}", Type("vector", (INT,)))
                if node.attr == "root":
                    return Value(f"static_cast<long long>({obj}.root)", INT)
        if isinstance(node, ast.JoinedStr):
            pieces = []
            for part in node.values:
                if isinstance(part, ast.FormattedValue):
                    if part.conversion not in (-1, ord("s")) or part.format_spec:
                        self.fail(node, "書式指定付きの f 文字列")
                    pieces.append(str(self.cast(node, "str", self.expr(part.value))))
                else:
                    pieces.append(str(self.expr(part)))
            return Value("(" + " + ".join(pieces) + ")" if pieces else '""s', STRING)
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            items = [self.expr(item) for item in node.elts]
            if isinstance(node, ast.Tuple):
                typ = Type("tuple", tuple(item.type for item in items))
            else:
                kind = "vector" if isinstance(node, ast.List) else "set"
                typ = Type(kind, (items[0].type,)) if items else self.empty(node, kind)
                for item in items:
                    self.match(node, typ.element(), item.type)
            return Value(f"{typ}{{{', '.join(map(str, items))}}}", typ)
        if isinstance(node, ast.Dict):
            if not node.keys:
                typ = self.empty(node, "map", 2)
                return Value(f"{typ}{{}}", typ)
            if None in node.keys:
                self.fail(node, "辞書の展開")
            pairs = [(self.expr(k), self.expr(v)) for k, v in zip(node.keys, node.values)]
            typ = Type("map", (pairs[0][0].type, pairs[0][1].type))
            for k, v in pairs:
                self.match(node, typ.args[0], k.type)
                self.match(node, typ.args[1], v.type)
            contents = ", ".join(f"{{{k}, {v}}}" for k, v in pairs)
            return Value(f"{typ}{{{contents}}}", typ)
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Mult):
                a, b = self.constant(node.left), self.constant(node.right)
                if a is not None and b is not None and a * b >= 1 << 63:
                    self.warnings.append((node.lineno, "積が符号付き 64 ビットを超えます。"
                                          "乗算前に必要な項を __int128 に変換してください"))
            if (isinstance(node.op, ast.Mod) and isinstance(node.left, ast.BinOp)
                    and (bound := self.constant(node.right)) and simple_arithmetic(node.left)
                    and residue_bound(node.left, bound) > INT_MAX):
                wide = self.wide_integer(node.left)
                if wide is not None:
                    return Value(f"{self.helper('mod')}({wide}, {self.expr(node.right)})", INT)
            if (isinstance(node.op, ast.Mod) and isinstance(node.left, ast.BinOp)
                    and isinstance(node.left.op, (ast.Mult, ast.Pow))):
                modulus = self.constant(node.right)
                if modulus is None or modulus > 3037000500:
                    self.warnings.append((node.lineno, "剰余を取る前の積は 64 ビットで計算します。"
                                          "範囲を超える場合は乗算前に __int128 に変換してください"))
            if isinstance(node.op, ast.Mult) and isinstance(node.left, ast.List) and len(node.left.elts) == 1:
                item, size = self.expr(node.left.elts[0]), self.expr(node.right)
                if item.type.kind in ("vector", "map", "set", "deque"):
                    self.fail(node, "可変オブジェクトを共有するリストの繰り返し")
                typ = Type("vector", (item.type,))
                return Value(f"{typ}(max(0LL, {size}), {item})", typ)
            left, right = self.expr(node.left), self.expr(node.right)
            # C++ arithmetic operands need not evaluate left to right.
            if all(any(isinstance(n, ast.Call) for n in ast.walk(side)) for side in (node.left, node.right)):
                first = self.fresh()
                value = self.binary(node, Value(first, left.type), right)
                return Value(f"([&]() {{ auto {first} = {left}; return {value}; }}())", value.type)
            return self.binary(node, left, right)
        if isinstance(node, ast.UnaryOp):
            value = self.expr(node.operand)
            if isinstance(node.op, ast.Not):
                return Value(f"(!({self.truth(value)}))", BOOL)
            op = {ast.Invert: "~", ast.UAdd: "+", ast.USub: "-"}[type(node.op)]
            return Value(f"({op}{value})", value.type)
        if isinstance(node, ast.BoolOp):
            op = " && " if isinstance(node.op, ast.And) else " || "
            return Value("(" + op.join(self.truth(self.expr(v)) for v in node.values) + ")", BOOL)
        if isinstance(node, ast.Compare):
            left = self.expr(node.left)
            parts = []
            initial = ""
            for op, other in zip(node.ops, node.comparators):
                right = self.expr(other)
                if (len(node.ops) == 2 and other is node.comparators[0] and isinstance(other, ast.Call)
                        and isinstance(node.left, (ast.Name, ast.Constant))):
                    tmp = self.fresh()
                    initial = f"auto {tmp} = {right}; "
                    right = Value(tmp, right.type)
                if isinstance(op, (ast.In, ast.NotIn)):
                    if right.type.kind in ("set", "map") or right.type.kind in SORTED:
                        condition = f"{right}.contains({left})"
                    elif right.type == STRING:
                        condition = f"{right}.find({left}) != string::npos"
                    else:
                        condition = f"ranges::count({right}, {left}) != 0"
                    if isinstance(op, ast.NotIn):
                        condition = f"!({condition})"
                elif type(op) in OPS:
                    if left.character and right.character:
                        condition = f"{left.character} {OPS[type(op)]} {right.character}"
                    else:
                        condition = f"{left} {OPS[type(op)]} {right}"
                else:
                    self.fail(node, "この比較演算子")
                parts.append(condition)
                left = right
            if initial:
                return Value("([&]() { " + initial + "return " + " && ".join(parts) + "; }())", BOOL)
            if any(isinstance(n, ast.Call) for part in node.comparators[:-1] for n in ast.walk(part)):
                self.fail(node, "関数呼び出しを挟む連鎖比較")
            return Value("(" + " && ".join(parts) + ")", BOOL)
        if isinstance(node, ast.IfExp):
            test = self.truth(self.expr(node.test))
            yes, no = self.expr(node.body), self.expr(node.orelse)
            self.match(node, yes.type, no.type)
            return Value(f"({test} ? {yes} : {no})", yes.type)
        if isinstance(node, ast.Subscript):
            return self.subscript(node)
        if isinstance(node, (ast.ListComp, ast.GeneratorExp, ast.SetComp)):
            return self.child_scope().comprehension(node)
        if isinstance(node, ast.Call):
            return self.call(node)
        self.fail(node)

    def subscript(self, node, *, total=False):
        base = self.expr(node.value)
        part = node.slice
        if base.type.kind in SORTED:
            if isinstance(part, ast.Slice) or not isinstance(node.ctx, ast.Load):
                self.fail(node, "順序付き集合のスライスや代入")
            return Value(f"{base}[{self.expr(part)}]", base.type.element())
        if isinstance(part, ast.Slice):
            if isinstance(node.ctx, ast.Store):
                self.fail(node, "スライス代入")
            start = self.expr(part.lower) if part.lower else "nullopt"
            end = self.expr(part.upper) if part.upper else "nullopt"
            step = self.expr(part.step) if part.step else 1
            helper = self.helper("slice")
            if total:
                if base.type.element() not in NUMBERS:
                    self.fail(node, "数値以外のスライスの sum")
                helper += "<true>"
            typ = FLOAT if base.type.element() == FLOAT else INT
            return Value(f"{helper}({base}, {start}, {end}, {step})", typ if total else base.type)
        index = self.expr(part)
        if not base.type.kind and self.infer:
            return Value(str(base), Type(""))
        if base.type.kind == "tuple":
            if not isinstance(part, ast.Constant) or type(part.value) != int:
                items = base.type.args
                if index.type == INT and items and all(t == items[0] for t in items) and isinstance(node.ctx, ast.Load):
                    return Value(f"{self.helper('tuple_at')}({base}, {index})", items[0])
                self.fail(node, "タプルの動的な添字")
            if part.value >= len(base.type.args):
                self.fail(node, "タプルの範囲外の添字")
            return Value(f"get<{part.value}>({base})", base.type.args[part.value])
        if base.type.kind == "map":
            self.match(node, base.type.args[0], index.type)
            return Value(f"{base}[{index}]", base.type.args[1])
        if base.type.kind not in ("string", "vector", "deque"):
            self.fail(node, "この添字アクセス")
        if isinstance(part, ast.Constant) or dotted(part) in self.nonnegative:
            code = f"{base}[{index}]"
        elif isinstance(part, ast.UnaryOp) and isinstance(part.op, ast.USub) and self.constant(part.operand) == 1:
            code = f"{base}.back()"
        else:
            code = f"{self.helper('at')}({base}, {index})"
        if base.type == STRING:
            return Value(f"string(1, {code})", STRING, code)
        return Value(code, base.type.element())

    def wide_integer(self, node):
        # Only called on simple +, - and * expressions without function calls.
        if isinstance(node, ast.BinOp):
            a, b = self.wide_integer(node.left), self.wide_integer(node.right)
            if a is not None and b is not None:
                return f"({a} {OPS[type(node.op)]} {b})"
        else:
            value = self.expr(node)
            if value.type == INT:
                return f"__int128_t({value})"

    def binary(self, node, left, right):
        op = node.op
        if isinstance(op, ast.Mult):
            if right.type.kind in ("vector", "string"):
                left, right = right, left
            if left.type.kind in ("vector", "string"):
                return Value(f"{self.helper('repeat')}({left}, {right})", left.type)
        if isinstance(op, ast.Add) and left.type.kind == "vector":
            self.match(node, left.type, right.type)
            code = (f"([&]() {{ auto a = {left}; const auto& b = {right}; "
                    "a.insert(a.end(), b.begin(), b.end()); return a; }())")
            return Value(code, left.type)
        if isinstance(op, ast.Div):
            return Value(f"(double({left}) / {right})", FLOAT)
        if isinstance(op, (ast.FloorDiv, ast.Mod)):
            if FLOAT in (left.type, right.type):
                self.fail(node, "浮動小数点数の // と %")
            name = "floor_div" if isinstance(op, ast.FloorDiv) else "mod"
            return Value(f"{self.helper(name)}({left}, {right})", INT)
        if isinstance(op, ast.Pow):
            return self.power(node, left, right)
        if type(op) not in OPS:
            self.fail(node, "この演算子")
        typ = FLOAT if FLOAT in (left.type, right.type) else left.type
        return Value(f"({left} {OPS[type(op)]} {right})", typ)

    def power(self, node, left, right, modulus=None):
        if modulus is not None:
            if str(right) == "(-1LL)" and not str(modulus).startswith("(-"):
                return Value(f"{self.helper('inverse')}({left}, {modulus})", INT)
            if str(right).startswith("(-") or str(modulus).startswith("(-"):
                self.fail(node, "負の指数や法を持つ 3 引数の pow")
            # The largest intermediate is (mod - 1)^2. Select once, outside the loop.
            name = self.helper("pow_mod")
            limit = self.constant(node.args[2])
            if limit is None:
                name = self.helper("pow_mod_auto")
                self.warnings.append((node.lineno, "pow の法が 2**32 を超えると低速な 128 ビット剰余を使います。"
                                      "法が固定なら定数で指定してください"))
            elif limit <= 1 << 32:
                name += "<unsigned long long>"
            else:
                name += "<unsigned __int128>"
                self.warnings.append((node.lineno, "pow の法が 2**32 を超えるため 128 ビット剰余を使います。"
                                      "繰り返し計算する場合は法に特化した実装を検討してください"))
            return Value(f"{name}({left}, {right}, {modulus})", INT)
        if FLOAT in (left.type, right.type) or str(right).startswith("(-"):
            return Value(f"pow({left}, {right})", FLOAT)
        constant = self.constant(node)
        if constant is not None:
            return Value(f"{constant}LL", INT)
        if str(right) == "2LL" and left.type == INT:
            return Value(f"([](long long x) {{ return x * x; }}({left}))", INT)
        self.warnings.append((node.lineno, "整数の累乗は 64 ビットで計算します。オーバーフローする場合は"
                              "計算範囲を見直し、剰余だけが必要なら pow(a, b, m) を使ってください"))
        return Value(f"{self.helper('pow')}({left}, {right})", INT)

    def comprehension(self, node, *, reduction=None):
        self.locals, self.declarations = set(), []
        self.indent = self.depth = 1
        result = self.fresh()
        outer = node.generators[0]
        if (not reduction and isinstance(node, ast.ListComp) and len(node.generators) == 1 and not outer.ifs
                and called(outer.iter, "range") and len(outer.iter.args) == 1
                and isinstance(outer.iter.args[0], (ast.Name, ast.Constant))):
            size = self.expr(outer.iter.args[0])
            self.emit(f"{result}.reserve(max(0LL, {size}));")
        for gen in node.generators:
            if gen.is_async:
                self.fail(node)
            self.loop(gen.target, gen.iter)
            for test in gen.ifs:
                self.emit(f"if (!({self.truth(self.expr(test))})) continue;")
        item = self.expr(node.elt)
        if reduction in ("any", "all"):
            typ = BOOL
            condition = self.truth(item)
            if reduction == "any":
                self.emit(f"if ({condition}) return true;")
            else:
                self.emit(f"if (!({condition})) return false;")
        elif reduction == "sum":
            if item.type not in NUMBERS:
                self.fail(node, "数値以外の内包表記の sum")
            typ = FLOAT if item.type == FLOAT else INT
            self.emit(f"{result} += {item};")
        else:
            kind = "set" if isinstance(node, ast.SetComp) else "vector"
            typ = Type(kind, (item.type,))
            method = "insert" if kind == "set" else "push_back"
            self.emit(f"{result}.{method}({item});")
        for _ in node.generators:
            self.indent -= 1
            self.emit("}")
        if reduction in ("any", "all"):
            self.emit("return false;" if reduction == "any" else "return true;")
            return Value("([&]() {\n" + "\n".join(line for line, _ in self.declarations + self.lines) + "\n}())", BOOL)
        self.emit(f"return {result};")
        body = "\n".join(line for line, _ in self.declarations + self.lines)
        return Value(f"([&]() {{\n    {typ} {result}{{}};\n{body}\n}}())", typ)

    def cast(self, node, name, item):
        if name == "int":
            if item.character:
                return Value(f"{self.helper('digit')}({item.character})", INT)
            code = f"stoll({item})" if item.type == STRING else f"static_cast<long long>({item})"
            return Value(code, INT)
        if name == "float":
            return Value(f"stod({item})" if item.type == STRING else f"double({item})", FLOAT)
        if name == "str":
            if item.type == STRING:
                return item
            if item.type == BOOL:
                return Value(f'({item} ? "True"s : "False"s)', STRING)
            if item.type == INT:
                return Value(f"to_string({item})", STRING)
            if item.type == FLOAT:
                return Value(f"{self.helper('float')}({item})", STRING)
        self.fail(node, f"{name} への変換")

    def sequence(self, node, value, kind):
        if value.type.kind == kind:
            return value
        if value.type == STRING:
            value = Value(f"{self.helper('chars')}({value})", Type("vector", (STRING,)))
        if value.type.kind not in ("vector", "set", "deque"):
            self.fail(node, "このコンテナ変換")
        typ = Type(kind, (value.type.element(),))
        return Value(f"([&](const auto& a) {{ return {typ}(a.begin(), a.end()); }}({value}))", typ)

    def callback(self, node, types):
        name = dotted(node)
        if len(types) == 2 and name in ("min", "max") and self.program.builtin(node, name):
            return f"[](const auto& a, const auto& b) {{ return std::{name}(a, b); }}"
        if isinstance(node, ast.Lambda) and len(node.args.args) == len(types) and not node.args.defaults:
            child = self.child_scope()
            params = []
            for arg, typ in zip(node.args.args, types):
                ident = self.fresh()
                child.variables[arg.arg] = Value(ident, typ)
                params.append(f"const auto& {ident}")
            return f"[&]({', '.join(params)}) {{ return {child.expr(node.body)}; }}"
        if name in self.callbacks:
            self.function(self.callbacks[name], types)
        if name in self.functions:
            ident, params, result = self.functions[name]
            if len(params) == len(types) and result != VOID:
                for actual, expected in zip(types, params.values()):
                    self.match(node, expected, actual)
                return ident
        self.fail(node, "ライブラリに渡す演算関数")

    def library_call(self, node, owner, method=None, base=None):
        # The offline catalog describes simple C++ signatures. Reject unknown
        # return types rather than making subsequent expressions assume int.
        function = owner in self.program.libraries.functions
        entry = catalog()["functions" if function else "classes"][owner]
        key = owner if function else method or "__init__"
        if key == "union":
            key = "union_"
        signature = entry["api"].get(key)
        if not signature and key == "__init__" and not node.args:
            return Value(f"{owner}()", Type(owner))
        if not signature:
            self.fail(node, f"{owner}.{key}()")
        result, parameters = signature
        params = split_cpp_types(parameters)
        if len(node.args) > len(params) or any("=" not in p for p in params[len(node.args):]):
            self.fail(node, f"{owner}.{key}() の引数")
        args = [self.expr(arg) for arg in node.args]
        converted = []
        for value, param in zip(args, params):
            # Python pairs are emitted as tuples and Python ints as long long.
            expected = re.sub(r"\s+", "", param.removeprefix("const ").split("&")[0])
            if expected in {"vector<pair<int,int>>", "vector<vector<int>>", "vector<int>"}:
                converted.append(f"{self.helper('library_cast')}<{expected}>({value})")
            else:
                converted.append(str(value))
        callee = f"{base}.{key}" if base else entry.get("cpp_name", owner)
        code = f"{callee}({', '.join(converted)})"
        if not function and not method:
            item = args[0].type.element() if args else None
            return Value(code, Type(owner, (item,) if item else ()))
        item = base.type.args[0] if base and base.type.args else None
        if function and args:
            item = args[0].type.element()
        if owner == "run_length_compression":
            result = "vector<pair<T,int>>"
        if result == "Matrix":
            result = "vector<vector<ll>>"
        scalar = {"int": INT, "ll": INT, "bool": BOOL, "void": VOID, "double": FLOAT, "string": STRING, "T": item}

        def return_type(text):
            if text in scalar and scalar[text]:
                return scalar[text]
            kind, bracket, inner = text.partition("<")
            if not bracket or kind not in ("vector", "pair", "tuple") or not inner.endswith(">"):
                self.fail(node, f"{owner}.{key}() の戻り値 {result}")
            parts = split_cpp_types(inner[:-1])
            return Type("tuple" if kind == "pair" else kind, tuple(return_type(p) for p in parts))

        typ = return_type(result)
        if result == "int":
            code = f"static_cast<long long>({code})"
        elif result not in scalar and result != str(typ).replace("long long", "ll").replace(" ", ""):
            code = f"{self.helper('library_cast')}<{typ}>({code})"
        return Value(code, typ)

    def library_constructor(self, node, name):
        args = node.args
        size = len(args)
        if name == "TupleSegtree" and size == 4 and dotted(args[3]) in COLUMNS:
            args = args[:3]
            size = 3
        if name == "TupleLazySegtree":
            # LibraryPlan has verified both optional Columns arguments.
            # The C++ implementation deduces the widths from the element types.
            args = args[:6]
            size = len(args)
        if name in TREES | {"SparseTable"} and size == (
                6 if name in LAZY_TREES else 2 if name == "SparseTable" else 3):
            values = self.sequence(node, self.expr(args[0]), "vector")
            item = values.type.element()
            values_cpp = [values, self.callback(args[1], (item, item))]
            params = (item,)
            if size >= 3:
                identity = self.expr(args[2])
                self.match(node, item, identity.type)
                values_cpp.append(identity)
            if size == 6:
                identity = self.expr(args[5])
                action = identity.type
                values_cpp.extend([self.callback(args[3], (action, item)),
                                   self.callback(args[4], (action, action)), identity])
                params += (action,)
            return Value(f"{name}({', '.join(map(str, values_cpp))})", Type(name, params))
        if name in SORTED and size <= 1:
            if not args:
                typ = self.empty(node, name)
                return Value(f"{typ}()", typ)
            values = self.sequence(node, self.expr(args[0]), "vector")
            typ = Type(name, (values.type.element(),))
            return Value(f"{typ}({values})", typ)
        if name == "ZobristHash" and size == 2:
            values = [self.expr(n) for n in args]
            self.match(node, values[0].type, values[1].type)
            if values[0].type == STRING:
                return Value("([](const string& a, const string& b) { return ZobristHash<char>("
                             "vector<char>(a.begin(), a.end()), vector<char>(b.begin(), b.end())); }"
                             f"({values[0]}, {values[1]}))", Type(name))
            if values[0].type.kind == "vector":
                return Value(f"{name}({values[0]}, {values[1]})", Type(name))
        arities = {"UnionFind": (1,), "Comb": (2,), "CartesianTree": (1,),
                   "CrossAccumulate": (1,), "RollingHash": (1, 2, 3)}
        if size in arities.get(name, ()):
            return Value(f"{name}({', '.join(str(self.expr(a)) for a in args)})", Type(name))
        if name not in TREES | SORTED | arities.keys() | {"SparseTable", "ZobristHash"}:
            return self.library_call(node, name)
        self.fail(node, f"{name} の初期化")

    def library_method(self, node, base, name):
        kind = base.type.kind
        args = node.args
        size = len(args)
        if kind not in TREES | SORTED | {"UnionFind", "SparseTable", "CrossAccumulate", "Comb",
                                        "RollingHash", "ZobristHash", "CartesianTree"}:
            return self.library_call(node, kind, name, base)
        if kind in TREES and name in ("min_left", "max_right") and size == 2:
            check = self.callback(args[1], base.type.args[:1])
            return Value(f"static_cast<long long>({base}.{name}({self.expr(args[0])}, {check}))", INT)
        values = [self.expr(n) for n in args]
        if kind == "UnionFind":
            vector = Type("vector", (INT,))
            methods = {("root", 1): INT, ("union", 2): INT, ("size", 1): INT, ("isSame", 2): BOOL,
                       ("group_count", 0): INT, ("members", 1): vector, ("roots", 0): vector,
                       ("all_group_members", 0): Type("vector", (vector,))}
        elif kind in TREES:
            item = base.type.args[0]
            methods = {("get", 1): item, ("prod", 2): item, ("all_prod", 0): item, ("set", 2): VOID}
            if kind in LAZY_TREES:
                methods.update({("apply", 3): VOID, ("apply_point", 2): VOID})
            else:
                methods["add", 2] = VOID
            if name in ("add", "set") and size == 2:
                self.match(node, item, values[1].type)
        elif kind in SORTED:
            item = base.type.element()
            methods = {("add", 1): BOOL if kind == "SortedSet" else VOID, ("discard", 1): BOOL,
                       ("index", 1): INT, ("index_right", 1): INT, ("count", 1): INT,
                       ("pop", 0): item, ("pop", 1): item}
            if size and name != "pop":
                self.match(node, item, values[0].type)
        elif kind == "SparseTable":
            methods = {("query", 2): base.type.args[0]}
        else:
            methods = {
                "CrossAccumulate": {("query", 4): INT},
                "Comb": {("C", 2): INT, ("H", 2): INT, ("nCk", 2): INT},
                "RollingHash": {("get_hash", 2): INT},
                "ZobristHash": {("isEqual", 2): BOOL, ("isEqual", 4): BOOL},
            }.get(kind, {})
        typ = methods.get((name, size))
        if typ is None:
            self.fail(node, f"{kind}.{name}()")
        method = "union_" if name == "union" else name
        code = f"{base}.{method}({', '.join(map(str, values))})"
        if typ == INT and (kind == "UnionFind" or kind in SORTED and name != "pop"):
            code = f"static_cast<long long>({code})"
        return Value(code, typ)

    def keyed_sort(self, node, name):
        # Limit projections to side-effect-free expressions. stable_sort retains
        # the Python order of equal keys even for a descending sort.
        options = {k.arg: k.value for k in node.keywords}
        if set(options) - {"key", "reverse"} or len(options) != len(node.keywords):
            self.fail(node, "このソートのキーワード引数")
        if name == "sorted" and len(node.args) == 1 and self.program.builtin(node.func, name):
            seq = self.sequence(node, self.expr(node.args[0]), "vector")
            dest = self.fresh()
            expression = True
        elif isinstance(node.func, ast.Attribute) and node.func.attr == "sort" and not node.args:
            seq = self.expr(node.func.value)
            dest = str(seq)
            expression = False
        else:
            self.fail(node, "この key 付きソート")
        if seq.type.kind != "vector":
            self.fail(node, "リスト以外の key 付きソート")
        reverse = options.get("reverse")
        if reverse and not (isinstance(reverse, ast.Constant) and isinstance(reverse.value, (bool, int))):
            self.fail(reverse, "動的な reverse と key の併用")
        desc = bool(reverse and reverse.value)
        key = options["key"]
        if (isinstance(key, ast.Lambda) and len(key.args.args) == 1 and not key.args.defaults
                and not key.args.posonlyargs and not key.args.kwonlyargs and not key.args.vararg and not key.args.kwarg
                and not any(isinstance(n, (ast.Call, ast.NamedExpr, ast.Lambda)) for n in ast.walk(key.body))):
            child = self.child_scope()
            param = self.fresh()
            child.variables[key.args.args[0].arg] = Value(param, seq.type.element())
            body = key.body
            if isinstance(body, ast.UnaryOp) and isinstance(body.op, ast.USub):
                body, desc = body.operand, not desc
            projected = child.expr(body)
            comparator = "greater" if desc else "less"
            order = f"ranges::{comparator}{{}}, [&](const auto& {param}) {{ return {projected}; }}"
        elif (isinstance(key, ast.Call) and self.program.safe_path(key.func) == "functools.cmp_to_key"
              and len(key.args) == 1 and not key.keywords):
            compare = self.callback(key.args[0], (seq.type.element(),) * 2)
            op = ">" if desc else "<"
            order = f"[&](const auto& a, const auto& b) {{ return {compare}(a, b) {op} 0; }}"
        else:
            self.fail(key, "このソートキー")
        code = f"ranges::stable_sort({dest}, {order})"
        if expression:
            return Value(f"([&]() {{ auto {dest} = {seq}; {code}; return {dest}; }}())", seq.type)
        return Value(code, VOID)

    def call(self, node):
        name = dotted(node.func)
        if name in self.program.libraries.functions:
            return self.library_call(node, name)
        if name in self.program.libraries.classes:
            return self.library_constructor(node, name)
        if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
            base = self.variables.get(node.func.value.id)
            if base and base.type.kind in self.program.libraries.classes and not node.keywords:
                return self.library_method(node, base, node.func.attr)
        if (self.program.builtin(node.func, "int") and len(node.args) == 1 and not node.keywords
                and isinstance(node.args[0], ast.Call) and self.program.repeated_read(node)
                and (line := self.stdin_line(node.args[0])) is not None):
            self.helper("scan")
            return Value(f"{self.helper('unpack')}<1>({line})[0]", INT)
        if (line := self.int_line(node)) is not None:
            parent = self.program.parents[node]
            if (isinstance(parent, ast.ListComp) and parent.elt is node
                    and self.program.integer_list_map(node) is not None
                    and (width := self.program.fixed_row_width(parent))):
                self.warnings.append((node.lineno, f"各行を {width} 個の整数のタプルとして読み込み、入力時に長さを検査します"))
                return Value(f"tuple_cat({self.helper('unpack')}<{width}>({line}))", Type("tuple", (INT,) * width))
            return Value(f"{self.helper('ints')}({line})", Type("vector", (INT,)))
        if name == "tuple" and self.program.builtin(node.func, "tuple") and len(node.args) == 1 and not node.keywords:
            parent = self.program.parents[node]
            if (isinstance(parent, ast.ListComp) and parent.elt is node
                    and (line := self.int_line(node.args[0])) is not None):
                rows = assignment_name(self.program.parents[parent])
                if rows and self.program.bindings[rows] == 1:
                    widths = set(row_widths(self.program.parents, rows))
                    if len(widths) == 1 and 1 <= (width := widths.pop()) <= 32:
                        return Value(f"tuple_cat({self.helper('unpack')}<{width}>({line}))", Type("tuple", (INT,) * width))
            if (isinstance(parent, ast.Call) and isinstance(parent.func, ast.Attribute)
                    and parent.func.attr in {"apply", "apply_point", "set"} and parent.args and parent.args[-1] is node):
                tree = self.variables.get(dotted(parent.func.value))
                if tree and tree.type.kind in LAZY_TREES:
                    expected = tree.type.args[0 if parent.func.attr == "set" else 1]
                    seq = self.expr(node.args[0])
                    if expected.kind == "tuple" and seq.type.kind == "vector" and all(
                            t == seq.type.element() for t in expected.args):
                        return Value(f"{self.helper('fixed_tuple')}<{len(expected.args)}>({seq})", expected)
        if (name in ("any", "all") and len(node.args) == 1 and not node.keywords
                and isinstance(node.args[0], ast.GeneratorExp) and self.program.builtin(node.func, name)):
            return self.child_scope().comprehension(node.args[0], reduction=name)
        if (name in ("min", "max") and self.program.builtin(node.func, name) and len(node.args) == 1
                and not node.keywords and (line := self.int_line(node.args[0])) is not None):
            maximum = "true" if name == "max" else "false"
            return Value(f"{self.helper('extreme_ints')}<{maximum}>({line})", INT)
        if name == "sum" and len(node.args) == 1 and not node.keywords and name not in self.functions:
            seq = node.args[0]
            if (called(seq, "range") and len(seq.args) == 1 and not seq.keywords
                    and "range" not in self.functions):
                limit = self.constant(seq.args[0])
                if limit is None or limit > 1 << 32:
                    self.warnings.append((node.lineno, "sum(range(n)) は等差数列の公式で計算します。"
                                          "n が 2**32 を超えると結果が符号付き 64 ビットに収まりません"))
                return Value(f"{self.helper('sum_range')}({self.expr(seq.args[0])})", INT)
            if (line := self.int_line(seq)) is not None:
                return Value(f"{self.helper('sum_ints')}({line})", INT)
            if isinstance(seq, (ast.GeneratorExp, ast.ListComp)):
                return self.child_scope().comprehension(seq, reduction="sum")
            if isinstance(seq, ast.Subscript) and isinstance(seq.slice, ast.Slice):
                return self.subscript(seq, total=True)
        if name in self.functions and not node.keywords:
            cpp_name, params, result = self.functions[name]
            if params is None:
                args = [self.expr(a) for a in node.args]
                return Value(f"{cpp_name}({', '.join(map(str, args))})", result)
            if len(node.args) != len(params):
                self.fail(node, f"{name} の引数の個数")
            args = []
            for typ, arg in zip(params.values(), node.args):
                if typ.kind == "auto":
                    if dotted(arg) not in self.functions or self.functions[dotted(arg)][2] != BOOL:
                        self.fail(arg, "述語関数の引数")
                    args.append(self.functions[dotted(arg)][0])
                else:
                    value = self.expr(arg)
                    self.match(node, typ, value.type)
                    args.append(value)
            return Value(f"{cpp_name}({', '.join(map(str, args))})", result)
        imported = self.program.safe_path(node.func) or self.repeated_imports.get(name)
        name = imported or self.aliases.get(name, name)
        count = len(node.args)
        reverse = "false"
        if node.keywords:
            if (name == "sorted" or name.endswith(".sort")) and any(k.arg == "key" for k in node.keywords):
                return self.keyed_sort(node, name)
            if (name == "sorted" or name.endswith(".sort")) and [k.arg for k in node.keywords] == ["reverse"]:
                reverse = self.truth(self.expr(node.keywords[0].value))
            else:
                self.fail(node, f"{name} のキーワード引数")
        if name in READLINES | {"input"} and count == 0:
            return Value(f"{self.helper('input')}({'true' if name in READLINES else ''})", STRING)
        if name in READ_ALL and count == 0:
            return Value("string(istreambuf_iterator<char>(cin), istreambuf_iterator<char>())", STRING)
        if name in ("exit", "quit", "sys.exit") and count <= 1:
            arg = self.expr(node.args[0]) if count else 0
            return Value(f"exit({arg})", VOID)
        if name == "range":
            return Value(f"{self.helper('range')}({', '.join(self.range_args(node))})", Type("vector", (INT,)))
        if name == "collections.defaultdict" and count == 1:
            factory = node.args[0]
            if self.program.builtin(factory, "int") or self.program.builtin(factory, "list"):
                typ = self.empty(node, "map", 2)
                default = INT if factory.id == "int" else Type("vector", (Type(""),))
                self.match(node, typ.args[1], default)
                return Value(f"{typ}{{}}", typ)
        if name == "list" and count == 1:
            view = node.args[0]
            if (isinstance(view, ast.Call) and isinstance(view.func, ast.Attribute)
                    and view.func.attr in ("keys", "values") and not view.args and not view.keywords):
                source = view.func.value
                if (view.func.attr == "values" and isinstance(source, ast.Call) and len(source.args) == 1
                        and not source.keywords and self.program.safe_path(source.func) == "collections.Counter"):
                    seq = self.expr(source.args[0])
                    if seq.type.element() in (*NUMBERS, STRING):
                        return Value(f"{self.helper('counts')}({seq})", Type("vector", (INT,)))
                    self.fail(source, "この Counter の要素型")
                mapping = self.expr(source)
                if mapping.type.kind == "map":
                    attr = view.func.attr
                    typ = Type("vector", (mapping.type.args[int(attr == "values")],))
                    code = (f"([&]() {{ auto v = views::{attr}({mapping}); "
                            f"return {typ}(v.begin(), v.end()); }}())")
                    return Value(code, typ)
        if name == "map" and count == 2:
            func, seq = node.args
            cast = dotted(func)
            if (cast in ("int", "float", "str") and isinstance(seq, ast.Call)
                    and isinstance(seq.func, ast.Attribute) and seq.func.attr == "split"
                    and not seq.args and not seq.keywords):
                typ = {"int": INT, "float": FLOAT, "str": STRING}[cast]
                line = self.expr(seq.func.value)
                return Value(f"{self.helper('split')}<{typ}>({line})", Type("vector", (typ,)))
            values = self.sequence(node, self.expr(seq), "vector")
            item = self.cast(node, cast, Value("item", values.type.element()))
            typ = Type("vector", (item.type,))
            code = (f"([&]() {{ {typ} out; for (const auto& item : {values}) "
                    f"out.push_back({item}); return out; }}())")
            return Value(code, typ)

        args = [self.expr(a) for a in node.args]
        if name == "iter" and count == 1 and self.program.builtin(node.func, "iter"):
            if args[0].type.kind in ("vector", "deque", "string"):
                return Value(f"{self.helper('iter')}{{{args[0]}}}", Type("py_iter", (args[0].type.element(),)))
        if (name == "next" and count in (1, 2) and self.program.builtin(node.func, "next")
                and args[0].type.kind == "py_iter" and isinstance(node.args[0], ast.Name)):
            cursor = args[0]
            item = cursor.type.args[0]
            if count == 2:
                self.match(node, item, args[1].type)
                # Python evaluates the default even if the iterator has another element.
                return Value(f"([&]({item} fallback) -> {item} {{ return {cursor}.more() ? "
                             f"{cursor}.next() : fallback; }}({args[1]}))", item)
            return Value(f"{cursor}.next()", item)
        if imported == "math.comb" and count == 2:
            self.warnings.append((node.lineno, "math.comb の結果は符号付き64ビットです。範囲を超える場合は計算方法を見直してください"))
            return Value(f"{self.helper('comb')}({args[0]}, {args[1]})", INT)
        if imported == "math.hypot" and count in (2, 3):
            return Value(f"std::hypot({', '.join(map(str, args))})", FLOAT)
        if imported == "time.time" and not count:
            return Value("chrono::duration<double>(chrono::system_clock::now().time_since_epoch()).count()", FLOAT)
        if (imported == "random.randint" and count == 2
                or imported == "random.randrange" and count in (1, 2)):
            lo = args[0] if count == 2 else 0
            hi = args[-1] if name == "random.randint" else f"({args[-1]} - 1LL)"
            self.warnings.append((node.lineno, "乱数列は Python と異なります"))
            return Value(f"{self.helper('randint')}({lo}, {hi})", INT)
        if imported == "array.array" and count in (1, 2) and isinstance(node.args[0], ast.Constant):
            if node.args[0].value in tuple("bBhHiIlLqQ"):
                self.warnings.append((node.lineno, "整数の array を vector<long long> に変換します。メモリ使用量に注意してください"))
                if count == 1:
                    return Value("vector<long long>{}", Type("vector", (INT,)))
                items = self.sequence(node, args[1], "vector")
                self.match(node, INT, items.type.element())
                return items
        if name == "itertools.accumulate" and count == 1 and args[0].type.element() in (INT, FLOAT):
            values = self.sequence(node, args[0], "vector")
            return Value(f"{self.helper('accumulate')}({values})", values.type)
        if name in ("bisect.bisect_left", "bisect.bisect_right", "bisect.bisect") and count == 2:
            bound = "lower_bound" if name.endswith("_left") else "upper_bound"
            return Value(f"([](const auto& a, const auto& x) -> long long {{ return "
                         f"{bound}(a.begin(), a.end(), x) - a.begin(); }}({args[0]}, {args[1]}))", INT)
        if name in ("list", "set", "deque", "collections.deque", "dict") and count <= 1:
            kind = {"list": "vector", "dict": "map", "collections.deque": "deque"}.get(name, name)
            if not count:
                typ = self.empty(node, kind, 2 if kind == "map" else 1)
                return Value(f"{typ}{{}}", typ)
            if kind != "map":
                return self.sequence(node, args[0], kind)
        if name == "pow" and count in (2, 3):
            return self.power(node, *args)
        if name in ("min", "max") and count >= 2:
            typ = args[0].type
            for arg in args[1:]:
                self.match(node, typ, arg.type)
            return Value(f"{name}({{{', '.join(map(str, args))}}})", typ)
        if name in ("math.gcd", "gcd", "math.lcm", "lcm") and count == 2:
            return Value(f"{name.split('.')[-1]}({args[0]}, {args[1]})", INT)
        if name in ("heappush", "heapq.heappush") and count == 2:
            self.match(node, args[0].type.element(), args[1].type)
            return Value(f"{args[0]}.push_back({args[1]}); ranges::push_heap({args[0]}, greater<>())", VOID)
        if count == 1:
            a = args[0]
            if name == "math.factorial":
                n = self.constant(node.args[0])
                if n is None or n > 20:
                    self.warnings.append((node.lineno, "階乗は 21 以上で符号付き 64 ビットを超えます"))
                return Value(f"{self.helper('factorial')}({a})", INT)
            if name in ("int", "float", "str"):
                if name == "str" and a.type == INT:
                    self.int_casts.add(node)
                    if node in self.output_casts:
                        return a
                return self.cast(node, name, a)
            if name in ("math.isqrt", "isqrt"):
                return Value(f"{self.helper('isqrt')}({a})", INT)
            if name in ("math.sqrt", "sqrt"):
                return Value(f"sqrt({a})", FLOAT)
            if name == "abs":
                return Value(f"abs({a})", a.type)
            if name == "len":
                return Value(f"static_cast<long long>({a}.size())", INT)
            if name == "ord" and a.type == STRING:
                return Value(f"static_cast<long long>({a}.at(0))", INT)
            if name == "chr" and a.type == INT:
                return Value(f"string(1, char({a}))", STRING)
            if name in ("min", "max") and a.type.element():
                return Value(f"ranges::{name}({a})", a.type.element())
            if name == "sum":
                return Value(f"{self.helper('sum')}({a})", FLOAT if a.type.element() == FLOAT else INT)
            if name == "sorted":
                values = self.sequence(node, a, "vector")
                return Value(f"{self.helper('sorted')}({values}, {reverse})", values.type)
            if name in ("heappop", "heapq.heappop") and a.type.kind == "vector":
                return Value(f"{self.helper('heappop')}({a})", a.type.element())
            if name in ("heapify", "heapq.heapify") and a.type.kind == "vector":
                return Value(f"ranges::make_heap({a}, greater<>())", VOID)
        if isinstance(node.func, ast.Attribute):
            return self.method(node, self.expr(node.func.value), node.func.attr, args, reverse)
        self.fail(node, f"{name or 'この関数'} の呼び出し")

    def method(self, node, base, name, args, reverse):
        if name == "index" and len(args) == 1:
            if base.type == STRING:
                return Value(f"static_cast<long long>({base}.find({args[0]}))", INT)
            if base.type.kind in ("vector", "deque"):
                return Value(f"{self.helper('index')}({base}, {args[0]})", INT)
        if base.type == INT and not args and name in ("bit_count", "bit_length"):
            op = "popcount" if name == "bit_count" else "bit_width"
            return Value(f"static_cast<long long>({op}(static_cast<unsigned long long>(abs({base}))))", INT)
        if base.type == STRING:
            if name in ("find", "rfind") and len(args) == 1:
                return Value(f"static_cast<long long>({base}.{name}({args[0].character or args[0]}))", INT)
            if name == "count" and len(args) == 1 and args[0].character:
                return Value(f"static_cast<long long>(ranges::count({base}, {args[0].character}))", INT)
            if not args and name == "split":
                return Value(f"{self.helper('split')}<string>({base})", Type("vector", (STRING,)))
            if not args and name in ("strip", "rstrip", "lstrip"):
                sides = {"strip": "true, true", "rstrip": "false, true", "lstrip": "true, false"}
                return Value(f"{self.helper('strip')}({base}, {sides[name]})", STRING)
            if name == "join" and len(args) == 1:
                return Value(f"{self.helper('join')}({base}, {args[0]})", STRING)
            if not args and name == "decode":
                return base
        if base.type.kind in ("vector", "deque", "set"):
            if name in ("append", "appendleft", "add", "discard", "remove") and len(args) == 1:
                self.match(node, base.type.element(), args[0].type)
                method = {"append": "push_back", "appendleft": "push_front", "add": "insert",
                          "discard": "erase", "remove": "erase"}[name]
                return Value(f"{base}.{method}({args[0]})", VOID)
            if name == "pop" and len(args) == 1 and base.type.kind in ("vector", "deque"):
                if str(args[0]) == "(-1LL)":
                    return Value(f"{self.helper('pop')}({base})", base.type.element())
                if base.type.kind == "vector":
                    self.warnings.append((node.lineno, "リストの途中からの pop は後続要素を移動します。先頭から繰り返す場合は deque を検討してください"))
                return Value(f"{self.helper('pop_at')}({base}, {args[0]})", base.type.element())
            if not args and name in ("pop", "popleft"):
                return Value(f"{self.helper(name)}({base})", base.type.element())
            if not args and name == "sort":
                code = f"sort({base}.begin(), {base}.end())"
                if reverse != "false":
                    code += f"; if ({reverse}) std::reverse({base}.begin(), {base}.end())"
                return Value(code, VOID)
            if not args and name in ("reverse", "clear"):
                return Value(f"ranges::reverse({base})" if name == "reverse" else f"{base}.clear()", VOID)
            if name == "count" and len(args) == 1:
                return Value(f"static_cast<long long>(ranges::count({base}, {args[0]}))", INT)
        self.fail(node, f".{name}()")

    def print_call(self, call):
        self.print_values(call)
        if any(k.arg == "flush" and k.value.value for k in call.keywords):
            self.emit("cout.flush();", call)

    def print_values(self, call):
        sep, end = '" "', r'"\n"'
        for kw in call.keywords:
            if kw.arg == "flush" and isinstance(kw.value, ast.Constant):
                continue
            if kw.arg == "sep":
                sep = self.expr(kw.value)
            elif kw.arg == "end":
                end = self.expr(kw.value)
            else:
                self.fail(call, "この print 引数")
        join = printed_join(call)
        if join is not None:
            seq = join.args[0]
            values = None
            if join in self.output_joins:
                values = self.expr(seq)
            elif (called(seq, "map") and not seq.keywords and len(seq.args) == 2
                  and dotted(seq.args[0]) == "str" and isinstance(seq.args[1], ast.Name)):
                items = self.expr(seq.args[1])
                if items.type.kind in ("vector", "deque", "set") and items.type.element() == INT:
                    values = items
            if values is not None:
                self.emit(f"{self.helper('print_ints')}({values}, {self.expr(join.func.value)});", call)
                self.emit(f"cout << {end};", call)
                return
        if any(isinstance(arg, ast.Starred) for arg in call.args):
            if len(call.args) != 1:
                self.fail(call, "複数引数での print の展開")
            seq = call.args[0].value
            string_item = self.program.print_as_string(seq)
            if string_item is not None:
                self.print_strings.add(string_item)
            values = self.expr(seq)
            if values.type.kind in ("vector", "deque", "set") and values.type.element() == INT:
                self.emit(f"{self.helper('print_ints')}({values}, {sep});", call)
                self.emit(f"cout << {end};", call)
                return
            first = self.fresh()
            self.emit(f"bool {first} = true;", call)
            self.emit(f"for (const auto& item : {values}) {{", call)
            self.indent += 1
            self.emit(f"if (!{first}) cout << {sep};", call)
            self.emit(f"{first} = false;", call)
            item = Value("item", values.type.element())
            self.emit(f"cout << {self.printable(call, item)};", call)
            self.indent -= 1
            self.emit("}", call)
            self.emit(f"cout << {end};", call)
        else:
            fields = [self.printable(arg, self.expr(arg)) for arg in call.args]
            output = f" << {sep} << ".join(fields) + " << " if fields else ""
            self.emit(f"cout << {output}{end};", call)

    def printable(self, node, item):
        if item.type == BOOL:
            return f'({item} ? "True" : "False")'
        if item.type == FLOAT:
            return str(self.cast(node, "str", item))
        if not item.type or item.type not in (STRING, INT) and item.type.kind:
            self.fail(node, "この型の print")
        return str(item)
