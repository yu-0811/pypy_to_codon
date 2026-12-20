#!/usr/bin/env python3
"""Convert common competitive-programming Python idioms for Codon 0.19.3."""

import argparse
import ast
from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass
from io import BytesIO, StringIO
import math
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
import tokenize


# Both output helpers consume the view before the scratch array is reused.
DECIMAL = '''
    def decimal(value: int, digits):
        if value == -9223372036854775807 - 1:
            return str(value)
        x = abs(value)
        pos = 19
        while x >= 10:
            digits[pos] = byte(48 + x % 10)
            pos -= 1
            x //= 10
        digits[pos] = byte(48 + x)
        if value < 0:
            pos -= 1
            digits[pos] = byte(45)
        return str(digits.ptr + pos, 20 - pos)
'''

SHIMS = {
    "cmp_to_key": '''
class {name}_item:
    def __init__(self, obj, cmp):
        self.obj = obj
        self.cmp = cmp

    def __lt__(self, other): return self.cmp(self.obj, other.obj) < 0
    def __le__(self, other): return self.cmp(self.obj, other.obj) <= 0
    def __gt__(self, other): return self.cmp(self.obj, other.obj) > 0
    def __ge__(self, other): return self.cmp(self.obj, other.obj) >= 0
    def __eq__(self, other): return self.cmp(self.obj, other.obj) == 0
    def __ne__(self, other): return self.cmp(self.obj, other.obj) != 0

def {name}(cmp):
    return lambda obj: {name}_item(obj, cmp)
''',
    "repeat": '''
def {name}(item, count):
    if isinstance(count, int) and (isinstance(item, int) or isinstance(item, bool) or isinstance(item, float)):
        size = count if count > 0 else 0
        items = Array[type(item)](size)
        for i in range(size):
            items[i] = item
        return list[type(item)](items, size)
    return [item] * count
''',
    "range_list": '''
def {name}(r: range):
    size = len(r)
    items = Array[int](size)
    for i in range(size):
        items[i] = r.start + i * r.step
    return list[int](items, size)
''',
    "sum_slice": '''
def {name}(values, section):
    if isinstance(values, list[int]):
        total = 0
        start, _, step, size = section.adjust_indices(len(values))
        for i in range(size):
            total += values[start + i * step]
        return total
    return sum(values[section])
''',
    "bounded_product": '''
def {name}(a, b, limit):
    if isinstance(a, int) and isinstance(b, int) and isinstance(limit, int):
        product = Int[128](a) * Int[128](b)
        return int(product), product > Int[128](limit)
    product = a * b
    return product, product > limit
''',
    "field_mod": '''
def {name}(value, modulus, expected: Literal[int]):
    if isinstance(value, int) and isinstance(modulus, int):
        # A field can change, so specialize only when its current value matches.
        if modulus == expected:
            return divmod(value, expected)[1]
        if modulus == 0:
            raise ZeroDivisionError("integer modulo by zero")
        if modulus == -1:
            return 0
        return divmod(value, modulus)[1]
    return value % modulus
''',
    "remainder": '''
def {name}(value, modulus: int) -> int:
    if modulus == 0:
        raise ZeroDivisionError("integer modulo by zero")
    if modulus == 2305843009213693951:
        # 2**61 == 1 (mod 2**61-1). Keep the top six bits signed.
        result = ((int(value) & modulus) + (int(value >> Int[128](61)) & modulus)
                  + int(value >> Int[128](122)))
        if result < 0:
            return result + modulus
        if result >= modulus:
            result -= modulus
        return result - modulus if result >= modulus else result
    result = int(Int[128](value) % Int[128](modulus))
    if result and (result < 0) != (modulus < 0):
        result += modulus
    return result
''',
    "growing_list": '''
def {name}(values):
    index = 0
    while index < len(values):
        yield values[index]
        index += 1
''',
    "transpose": '''
def {name}(rows):
    if rows:
        for column in range(min(map(len, rows))):
            yield [row[column] for row in rows]
''',
    "negative_pow": '''
def {name}(base: float, exp: float) -> float:
    if base == 0.0:
        raise ZeroDivisionError("0.0 cannot be raised to a negative power")
    return pow(base, exp)
''',
    "mod_pow": '''
def {name}(base: int, exp: int, mod: int, dynamic: Literal[bool] = False) -> int:
    if mod == 0:
        raise ValueError("pow() 3rd argument cannot be 0")
    # The product of two reduced residues fits in a signed 64-bit integer.
    # LLVM can eliminate division for a constant modulus. A variable odd
    # modulus benefits from Montgomery multiplication even for small moduli.
    if 0 <= exp and 0 < mod <= 3037000500 and (not dynamic or exp <= 16 or not (mod & 1)):
        result64 = pow(base, exp, mod)
        return result64 + mod if result64 < 0 else result64
    def inverse(a, m):
        r, t, u = m, type(m)(0), type(m)(1)
        while a != type(m)(0):
            q = r // a
            r, a = a, r - q * a
            t, u = u, t - q * u
        if r != type(m)(1):
            raise ValueError("base is not invertible for the given modulus")
        return t + m if t < type(m)(0) else t

    def montgomery(x: int, y: int, m: int, inv: int):
        # q is the signed low word. The difference is divisible by 2**64
        # and its quotient lies in (-m, m) for 0 <= x,y < m < 2**63.
        product = Int[128](x) * Int[128](y)
        q = int(product) * inv
        v = int((product - Int[128](q) * Int[128](m)) >> Int[128](64))
        return v + m if v < 0 else v

    m = abs(Int[128](mod))
    if mod == -9223372036854775807 - 1:
        a = Int[128](base) & (m - Int[128](1))
        if exp < 0:
            a = inverse(a, m)
    else:
        residue = divmod(base, abs(mod))[1]
        if exp < 0:
            residue = inverse(residue, abs(mod))
        a = Int[128](residue)
    power = abs(Int[128](exp))
    if power == Int[128](1):
        result = a
    elif mod & 1 and power > Int[128](16):
        # Newton iteration doubles the number of correct low bits of 1/m.
        inv = int(m)
        for _ in range(5):
            inv *= 2 - int(m) * inv
        # Only the running base carries the Montgomery factor 2**64.
        x = int((a << Int[128](64)) % m)
        acc = 1 % int(m)
        bits = UInt[64](power)
        while bits:
            product = montgomery(acc, x, int(m), inv)
            if bits & UInt[64](1):
                acc = product
            x = montgomery(x, x, int(m), inv)
            bits >>= UInt[64](1)
        result = Int[128](acc)
    else:
        result = Int[128](1) % m
        while power:
            if power & Int[128](1):
                result = result * a % m
            a = a * a % m
            power >>= Int[128](1)
    if mod < 0 and result != Int[128](0):
        result -= m
    return int(result)
''',
    "clear_slice": '''
def {name}(size: int, values, section):
    if size < 0:
        raise ValueError("negative count")
    start, _, step, length = section.adjust_indices(len(values))
    zero = False if isinstance(values, list[bool]) else 0
    if size != length:
        # Ordinary slices can resize the buffer. Extended slices must match.
        values[section] = [zero] * size
        return
    for i in range(length):
        values[start + i * step] = zero
''',
    "zeros": '''
def {name}(size: int):
    if size < 0:
        raise ValueError("negative count")
    return [0] * size
''',
    "input_ints": '''
def {name}(text: str, count: Literal[int] = -1, mode: Literal[str] = "list"):
    # Small fixed-width reads can return a tuple without allocating a list.
    fixed: Literal[bool] = count > 0 and count <= 32
    if mode == "sum":
        values = 0
    elif mode == "set":
        values = set[int]()
    elif fixed:
        values = __array__[int](count)
    else:
        values = list[int](count if count >= 0 else 8)
    size = 0
    n = len(text)
    i = 0
    while i < n:
        c = int(text.ptr[i])
        if c == 32 or 9 <= c <= 13:
            i += 1
            continue
        start = i
        if c == 45 or c == 43:
            i += 1
        digits = i
        value = 0
        while i < n and i - digits < 18:
            code = int(text.ptr[i])
            if not 48 <= code <= 57:
                break
            value = value * 10 + (code - 48)
            i += 1
        if i < n:
            code = int(text.ptr[i])
        if i == digits or (i < n and code != 32 and not 9 <= code <= 13):
            # Use the normal integer parser only for this unusual token.
            while i < n and not text[i].isspace():
                i += 1
            value = int(text[start:i])
        elif c == 45:
            value = -value
        if count >= 0 and size == count:
            raise ValueError("too many values to unpack")
        if mode == "sum":
            values += value
        elif mode == "set":
            values.add(value)
        elif fixed:
            values[size] = value
        else:
            values.append(value)
        size += 1
    if count >= 0 and size != count:
        raise ValueError("not enough values to unpack")
    if mode == "sorted" or mode == "reversed":
        values.sort(reverse=mode == "reversed")
    if fixed:
        return tuple(values[j] for j in static.range(count))
    else:
        return values
''',
    "unpack": '''
def {name}(iterable, count):
    items = []
    for value in iterable:
        if len(items) == count:
            raise ValueError("too many values to unpack")
        items.append(value)
    if len(items) < count:
        raise ValueError("not enough values to unpack")
    return items
''',
    "output_item": '''
def {name}(value):
    if isinstance(value, int):
        return value
    return str(value)
''',
    "print_number": '''
def {name}(value):
    if not isinstance(value, float):
        print(value)
        return
    else:
        # Codon's default float output keeps just six significant digits.
        @C
        def snprintf(buf: cobj, size: int, fmt: cobj, precision: int, x: float) -> int:
            pass
        if value != value:
            print("nan")
            return
        buf = __array__[byte](32)
        for digits in range(1, 18):
            size = snprintf(buf.ptr, 32, "%.*g".c_str(), digits, value)
            text = str(buf.ptr, size)
            if float(text) == value:
                break
        if abs(value) < 1e16 and value == float(int(value)):
            print("-0.0" if text == "-0" else str(int(value)) + ".0")
        elif abs(value) >= 1e16 and "e" not in text and "inf" not in text:
            size = snprintf(buf.ptr, 32, "%.*e".c_str(), digits - 1, value)
            print(str(buf.ptr, size))
        else:
            print(text)
''',
    "print_value": '''
def {name}(value):''' + DECIMAL + '''
    if isinstance(value, int):
        digits = __array__[byte](20)
        print(decimal(value, digits))
    else:
        print(value)
''',
    "join_values": '''
def {name}(separator: str, values):''' + DECIMAL + '''
    if isinstance(values, list[str]):
        return separator.join(values)
    if isinstance(values, list[int]) or isinstance(values, Generator[int]) or isinstance(values, range):
        from internal.types.strbuf import strbuf
        output = strbuf()
        # A signed 64-bit integer needs at most 19 digits and a sign.
        digits = __array__[byte](20)
        for i, value in enumerate(values):
            if i:
                output.append(separator)
            output.append(decimal(value, digits))
        return str(output)
    return separator.join(str(value) for value in values)
''',
    "print_iterable": '''
def {name}(join_values, values, sep=None, end=None, file=None, flush=False):
    separator = " " if sep is None else sep
    ending = "\\n" if end is None else end
    if isinstance(values, Tuple):
        if file is None:
            print(*values, sep=separator, end=ending, flush=flush)
        else:
            print(*values, sep=separator, end=ending, file=file, flush=flush)
        return
    if (isinstance(values, list[int]) or isinstance(values, list[str])
            or isinstance(values, Generator[int]) or isinstance(values, range)):
        text = join_values(separator, values)
    else:
        # Exhaust iterators before calling potentially user-defined __str__ methods.
        text = join_values(separator, list(values))
    if file is None:
        print(text, end=ending, flush=flush)
    else:
        print(text, end=ending, file=file, flush=flush)
''',
    "readline": '''
def {name}(stream, size=-1):
    if size < 0:
        return next(iter(stream), "")
    chars = []
    for _ in range(size):
        char = stream.read(1)
        if not char:
            break
        chars.append(char)
        if char == "\\n":
            break
    return "".join(chars)
''',
    "read": '''
def {name}(stream, size=-1):
    if size >= 0:
        return stream.read(size)
    parts = []
    while True:
        part = stream.read(65536)
        if not part:
            break
        parts.append(part)
    return "".join(parts)
''',
    "ignore": '''
def {name}(*args, **kwargs):
    pass
''',
    "exit": '''
def {name}(code=None):
    if code is None:
        raise SystemExit(0)
    if isinstance(code, int) or isinstance(code, bool):
        raise SystemExit(int(code))
    from sys import stderr
    stderr.write(str(code) + "\\n")
    stderr.flush()
    raise SystemExit(1)
''',
    "isqrt": '''
def {name}(n: int) -> int:
    if n < 0:
        raise ValueError("isqrt() argument must be nonnegative")
    from math import sqrt
    root = int(sqrt(float(n)))
    square = Int[128](root) * Int[128](root)
    if square > Int[128](n):
        return root - 1
    if square + Int[128](2 * root + 1) <= Int[128](n):
        return root + 1
    return root
''',
    "comb": '''
def {name}(n: int, k: int) -> int:
    if n < 0 or k < 0:
        raise ValueError("comb() arguments must be nonnegative")
    if k > n:
        return 0
    k = min(k, n - k)
    result = Int[128](1)
    for i in range(1, k + 1):
        result = result * Int[128](n - k + i) // Int[128](i)
        if result > Int[128](9223372036854775807):
            raise OverflowError("comb() result exceeds Codon's int range")
    return int(result)
''',
    "perm": '''
def {name}(n: int, k=None) -> int:
    count = n if k is None else k
    if n < 0 or count < 0:
        raise ValueError("perm() arguments must be nonnegative")
    if count > n:
        return 0
    result = Int[128](1)
    for i in range(count):
        result *= Int[128](n - i)
        if result > Int[128](9223372036854775807):
            raise OverflowError("perm() result exceeds Codon's int range")
    return int(result)
''',
    "pairwise": '''
def {name}(iterable):
    items = iter(iterable)
    try:
        previous = next(items)
    except StopIteration:
        return
    for current in items:
        yield previous, current
        previous = current
''',
}

INT_METHODS = {
    "bit_count": '''
    def bit_count(self) -> int:
        return abs(self).__ctpop__()
''',
    "bit_length": '''
    def bit_length(self) -> int:
        return 64 - abs(self).__ctlz__()
''',
}

MEMBERS = {
    "sys.setrecursionlimit": "ignore",
    "sys.set_int_max_str_digits": "ignore",
    "pypyjit.set_param": "ignore",
    "warnings.warn": "ignore",
    "math.isqrt": "isqrt",
    "math.comb": "comb",
    "math.perm": "perm",
    "itertools.pairwise": "pairwise",
    "functools.cmp_to_key": "cmp_to_key",
}
SUPPRESSED_MODULE_MEMBERS = {"pypyjit": "pypyjit.set_param", "warnings": "warnings.warn"}
WARNING_TYPES = {
    "Warning", "UserWarning", "DeprecationWarning", "PendingDeprecationWarning", "SyntaxWarning",
    "RuntimeWarning", "FutureWarning", "ImportWarning", "UnicodeWarning", "BytesWarning",
    "ResourceWarning", "EncodingWarning",
}
MEMOIZATION_WARNINGS = {
    "functools.cache": "functools.cache は手動でメモ化に置き換えてください",
    "functools.lru_cache": "functools.lru_cache は手動でメモ化に置き換えてください",
}
ITERATOR_BUILTINS = {"enumerate", "filter", "iter", "map", "reversed", "zip"}
DYNAMIC_LOOKUP = {"globals", "locals", "vars", "eval", "exec", "getattr", "hasattr", "__import__"}
STDIN = "sys.stdin"
BINARY_STDIN = "sys.stdin.buffer"
BINARY_READERS = {f"{BINARY_STDIN}.read", f"{BINARY_STDIN}.readline"}
READERS = {f"{STDIN}.read", f"{STDIN}.readline", *BINARY_READERS}
BUFFER_WARNING = "sys.stdin.buffer を文字列入力に変換しました。バイト列としての利用箇所を確認してください"
INT_MIN = -(1 << 63)
INT_MAX = (1 << 63) - 1
CONVERSION_HEADER = (
    "# Converted by https://github.com/yu-0811/pypy_to_codon\n"
    "# Original source (before conversion)\n"
)


@dataclass(frozen=True, order=True)
class Diagnostic:
    line: int
    message: str


@dataclass
class Conversion:
    source: str
    diagnostics: list[Diagnostic]
    # Indexed by output line minus one. Synthetic lines have no input location.
    line_map: list[int | None]
    original_lines: list[str]

    def build_diagnostics(self, log, filename):
        location = re.compile(r"(?:^|[\s/\\])" + re.escape(filename)
                              + r":(\d+)(?:\s+\([^)]*\)|:\d+)?\s*:\s*(.+)")
        for row in re.sub(r"\x1b\[[0-9;]*m", "", log).splitlines():
            if not row.strip():
                continue
            match = location.search(row)
            item = {"message": row.strip()}
            if match:
                line = int(match[1])
                item = {"line": line, "message": match[2]}
                if 1 <= line <= len(self.line_map) and (original := self.line_map[line - 1]):
                    item["source_line"] = original
                    item["source_text"] = self.original_lines[original - 1]
            yield row, item

    def format_build_error(self, log, filename, label):
        lines = []
        for row, item in self.build_diagnostics(log, filename):
            lines.append(row)
            if "source_line" in item:
                lines.append(f"  入力 {label}:{item['source_line']}: {item['source_text'].strip()}")
        return "\n".join(lines)


class Source:
    """Apply edits using the UTF-8 byte offsets reported by Python's AST."""

    def __init__(self, source):
        self.data = source.encode("utf-8")
        self.lines = source.split("\n")
        self.offsets = [0]
        for line in self.lines:
            self.offsets.append(self.offsets[-1] + len(line.encode("utf-8")) + 1)
        self.comments = []
        self.edits = []
        self.names = set()
        for token in tokenize.generate_tokens(StringIO(source).readline):
            if token.type == tokenize.NAME:
                self.names.add(token.string)
            elif token.type == tokenize.COMMENT:
                line, column = token.start
                start = self.offsets[line - 1] + len(self.lines[line - 1][:column].encode("utf-8"))
                self.comments.append((start, token.string))

    def span(self, node):
        return (self.offsets[node.lineno - 1] + node.col_offset,
                self.offsets[node.end_lineno - 1] + node.end_col_offset)

    def indentation(self, node):
        start, _ = self.span(node)
        return self.data[self.offsets[node.lineno - 1]:start].decode("utf-8")

    def segment(self, node):
        start, end = self.span(node)
        return self.data[start:end].decode("utf-8")

    def comments_in(self, start, end):
        first = bisect_left(self.comments, (start, ""))
        last = bisect_left(self.comments, (end, ""), lo=first)
        return [comment for _, comment in self.comments[first:last]]

    def edit(self, start, end, replacement, *, generated=False):
        self.edits.append((start, end, replacement.encode("utf-8"), generated))

    def render(self):
        parts = []
        line_map = [None]

        def append(data, offset, unchanged=False):
            parts.append(data)
            if not data:
                return
            first = bisect_right(self.offsets, offset) if offset is not None else None
            # Use the first non-whitespace fragment on each output line.
            # A replacement spanning several lines refers to the start of the edit.
            for i, piece in enumerate(data.split(b"\n")):
                if i:
                    line_map.append(None)
                if line_map[-1] is None and piece.strip():
                    line_map[-1] = first + i if unchanged else first

        previous = 0
        for start, end, replacement, generated in sorted(self.edits):
            if start < previous:
                line = bisect_right(self.offsets, start)
                raise ValueError(f"入力 {line} 行目付近で変換範囲が重複しています")
            append(self.data[previous:start], previous, unchanged=True)
            append(replacement, None if generated else start)
            previous = end
        append(self.data[previous:], previous, unchanged=True)
        return b"".join(parts).decode("utf-8"), line_map


def binding_name(node, alias):
    if isinstance(node, ast.Import):
        return alias.asname or alias.name.partition(".")[0]
    return alias.asname or alias.name


def binding_counts(nodes):
    counts = Counter()
    for node in nodes:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            counts.update(binding_name(node, alias) for alias in node.names)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            counts[node.id] += 1
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                               ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and node.name:
            counts[node.name] += 1
        elif isinstance(node, ast.MatchMapping) and node.rest:
            counts[node.rest] += 1
        elif isinstance(node, ast.arg):
            counts[node.arg] += 1
    return counts


def integer_value(node):
    # Only the sign and whether the value fits in int matter for diagnostics.
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = integer_value(node.operand)
        if value is not None:
            return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.LShift, ast.Pow)):
        base = integer_value(node.left)
        exponent = integer_value(node.right)
        if base is not None and exponent is not None and exponent >= 0:
            if isinstance(node.op, ast.LShift):
                return base << min(exponent, 65)
            if INT_MIN <= base <= INT_MAX:
                return base ** min(exponent, 64 + exponent % 2)
    return None


def modulus_value(node):
    value = integer_value(node)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub) and integer_value(node.right) == 1:
        power = integer_value(node.left)
        if power is not None:
            value = power - 1
    return value if value is not None and 0 < value <= INT_MAX else None


def function_body_nodes(statements):
    for node in statements:
        yield node
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            yield from function_body_nodes(ast.iter_child_nodes(node))


def terminates(statements):
    last = statements[-1]
    return (isinstance(last, (ast.Return, ast.Raise)) or
            isinstance(last, ast.If) and bool(last.orelse)
            and terminates(last.body) and terminates(last.orelse))


def single_return_expression(function):
    body = function.body[ast.get_docstring(function, clean=False) is not None:]
    if (len(body) == 1 and isinstance(body[0], ast.Return)
            and not any(isinstance(node, (ast.Yield, ast.YieldFrom)) for node in ast.walk(body[0]))):
        return body[0].value
    return None


def named(node, name):
    return isinstance(node, ast.Name) and node.id == name


def called(node, name):
    return isinstance(node, ast.Call) and named(node.func, name)


def assignment_name(node):
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        return node.targets[0].id
    return None


class Converter(ast.NodeVisitor):
    def __init__(self, source, tree):
        self.source = Source(source)
        self.tree = tree
        self.parents = {child: parent for parent in ast.walk(tree)
                        for child in ast.iter_child_nodes(parent)}
        self.bindings = binding_counts(self.parents)
        self.loaded_names = {node.id for node in self.parents if isinstance(node, ast.Name)
                             and isinstance(node.ctx, ast.Load)}
        self.plain_functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                                and not node.decorator_list and self.bindings[node.name] == 1
                                and not getattr(node, "type_params", ())]
        self.iterator_functions = set()
        self.paths = {}
        self.reader_aliases = {}
        self.stdin_alias = None
        self.collection_imports = set()
        self.shims = {}
        self.int_methods = set()
        self.diagnostics = set()
        self.mutated_paths = set()
        self.cache_references = set()
        self.tuple_helpers = {}
        self.byte_buffers = set()
        self.list_slices = set()
        self.flag_buffers = set()
        self.skip = set()

    def wrap(self, node, prefix, suffix=")"):
        start, end = self.source.span(node)
        self.source.edit(start, start, prefix)
        self.source.edit(end, end, suffix)

    def visit(self, node):
        if node not in self.skip:
            return super().visit(node)

    def fresh_name(self, base):
        name = f"_p2c_{base}"
        while (name in self.source.names or name in self.bindings
               or base == "cmp_to_key" and name + "_item" in self.source.names):
            name += "_"
        self.source.names.add(name)
        return name

    def warn(self, node, message):
        self.diagnostics.add(Diagnostic(node.lineno, message))

    def shim(self, kind):
        if kind not in self.shims:
            self.shims[kind] = self.fresh_name(kind)
        return self.shims[kind]

    def path(self, node):
        if isinstance(node, ast.Name):
            return self.paths.get(node.id, "")
        if isinstance(node, ast.Attribute):
            base = self.path(node.value)
            if base:
                return f"{base}.{node.attr}"
        return ""

    def safe_path(self, node):
        path = self.path(node)
        if any(path == changed or path.startswith(changed + ".")
               for changed in self.mutated_paths):
            return ""
        return path

    def collect_paths(self):
        if self.bindings["*"]:
            return
        for node in self.tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                for alias in node.names:
                    name = binding_name(node, alias)
                    if self.bindings[name] != 1:
                        continue
                    if isinstance(node, ast.Import):
                        self.paths[name] = alias.name if alias.asname else name
                    elif node.level == 0:
                        self.paths[name] = f"{node.module}.{alias.name}"
            elif isinstance(node, ast.Assign) and len(node.targets) == 1:
                target, = node.targets
                path = self.path(node.value)
                if (isinstance(target, ast.Name) and self.bindings[target.id] == 1
                        and path in {STDIN, BINARY_STDIN, *READERS}):
                    self.paths[target.id] = path
                    if path in READERS and isinstance(node.value, ast.Attribute):
                        for ref in self.uses_of(target.id):
                            self.reader_aliases[ref] = node.value

        writes = [n for n in self.parents if isinstance(n, ast.Attribute)
                  and isinstance(n.ctx, (ast.Store, ast.Del)) and self.path(n) == STDIN]
        if len(writes) == 1:
            self.prepare_stdin_redirect(writes[0])
        for node in self.parents:
            if isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del)):
                path = self.path(node)
                if path and not (path == STDIN and self.stdin_alias):
                    self.mutated_paths.add(path)

    def prepare_stdin_redirect(self, target):
        # Codon does not allow assignment to an imported module's attributes.
        assign = self.parents[target]
        guard = self.parents[assign]
        if (not isinstance(assign, ast.Assign) or len(assign.targets) != 1 or not called(assign.value, "open")
                or not isinstance(guard, ast.If) or self.parents[guard] is not self.tree
                or not isinstance(target.value, ast.Name) or self.bindings["open"]
                or any(path.startswith(STDIN + ".") or path == STDIN for path in self.paths.values())):
            return
        for stmt in self.tree.body:
            if stmt is guard:
                break
            if isinstance(stmt, ast.Import) and any(binding_name(stmt, a) == target.value.id for a in stmt.names):
                self.stdin_alias = self.fresh_name("stdin")
                end = self.source.span(stmt)[1]
                self.source.edit(end, end, f"; {self.stdin_alias} = {target.value.id}.stdin")
                self.warn(assign, "sys.stdin の切り替えに専用の入力変数を使います")
                break

    def erase_generic_class(self):
        """Let Codon infer a single TypeVar used only in Generic[T] and method hints."""
        if DYNAMIC_LOOKUP & self.loaded_names or any(isinstance(n, ast.Attribute)
                and n.attr in {"__annotations__", "__orig_bases__"} for n in self.parents):
            return
        for declaration, cls in zip(self.tree.body, self.tree.body[1:]):
            name = assignment_name(declaration)
            if not (name and isinstance(declaration.value, ast.Call)
                    and self.safe_path(declaration.value.func) == "typing.TypeVar"
                    and not declaration.value.keywords and len(declaration.value.args) == 1
                    and isinstance(declaration.value.args[0], ast.Constant) and declaration.value.args[0].value == name
                    and isinstance(cls, ast.ClassDef) and not cls.decorator_list and not cls.keywords
                    and len(cls.bases) == 1 and isinstance(cls.bases[0], ast.Subscript)
                    and self.safe_path(cls.bases[0].value) == "typing.Generic" and named(cls.bases[0].slice, name)):
                continue
            base = cls.bases[0]
            edits = [(*self.source.span(declaration), "pass"), (*self.source.span(base), "")]
            erased = set(ast.walk(declaration)) | set(ast.walk(base))
            for method in cls.body:
                if not isinstance(method, ast.FunctionDef):
                    continue
                for param in method.args.posonlyargs + method.args.args + method.args.kwonlyargs:
                    hint = param.annotation
                    if hint and any(named(n, name) for n in ast.walk(hint)):
                        start, end = self.source.span(param)
                        edits.append((self.source.data.index(b":", start, end), end, ""))
                        erased.update(ast.walk(hint))
                hint = method.returns
                if hint and any(named(n, name) for n in ast.walk(hint)):
                    start, end = self.source.span(hint)
                    edits.append((self.source.data.rindex(b"->", self.source.span(method)[0], start), end, ""))
                    erased.update(ast.walk(hint))
            # A later unrelated assignment may reuse the type variable's name.
            rebound = next((n.lineno for n in self.tree.body if n.lineno > cls.end_lineno
                            and assignment_name(n) == name), float("inf"))
            if (any(ref not in erased and declaration.lineno <= ref.lineno <= rebound for ref in self.uses_of(name))
                    or any(self.source.comments_in(a, b) for a, b, _ in edits)
                    or any(isinstance(self.parents[r], ast.Subscript) for r in self.uses_of(cls.name))):
                continue
            for edit in edits:
                self.source.edit(*edit)
            self.skip.update(erased)
            cls.bases.clear()
            self.warn(cls, f"{cls.name} の型変数 {name} を含む注釈を外し、Codon の型推論を使います")

    def relax_string_annotations(self):
        if self.bindings["str"] or self.bindings["*"] or DYNAMIC_LOOKUP & self.loaded_names:
            return
        hinted = {}
        for function in self.plain_functions:
            parameters = function.args.posonlyargs + function.args.args
            string_parameters = [(i, arg) for i, arg in enumerate(parameters)
                                 if isinstance(arg.annotation, ast.Name) and arg.annotation.id == "str"]
            if string_parameters:
                hinted[function.name] = string_parameters
        if not hinted or any(isinstance(node, ast.Attribute) and node.attr == "__annotations__"
                             for node in self.parents):
            return

        list_functions = set()
        list_arguments = set()

        def is_list(node):
            if isinstance(node, (ast.List, ast.ListComp)):
                return True
            if isinstance(node, ast.Name):
                return node in list_arguments
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                return node.func.id in list_functions or (node.func.id == "list" and not self.bindings["list"])
            return False

        for function in self.plain_functions:
            if is_list(single_return_expression(function)):
                list_functions.add(function.name)
        # Track direct assignments within each scope. A call on the RHS still
        # sees the previous binding in xs = compress(xs).
        for scope in [self.tree, *self.plain_functions]:
            lists = set()
            for stmt in scope.body:
                nodes = list(function_body_nodes([stmt]))
                for call in nodes:
                    if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id in hinted:
                        list_arguments.update(a for a in call.args if isinstance(a, ast.Name) and a.id in lists)
                lists.difference_update(binding_counts(nodes))
                name = assignment_name(stmt)
                if name and is_list(stmt.value):
                    lists.add(name)

        relaxed = set()
        for call in self.parents:
            if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name)
                    or call.func.id not in hinted or call.keywords
                    or any(isinstance(value, ast.Starred) for value in call.args)):
                continue
            for position, parameter in hinted[call.func.id]:
                if parameter in relaxed or position >= len(call.args) or not is_list(call.args[position]):
                    continue
                start, end = self.source.span(parameter)
                colon = self.source.data.index(b":", start, end)
                if self.source.comments_in(colon, end):
                    continue
                self.source.edit(colon, end, "")
                relaxed.add(parameter)
                self.warn(parameter, f"{call.func.id} の引数 {parameter.arg} にリストが渡されるため str 注釈を取り除きました")

    def cache_reference(self, decorator):
        if self.safe_path(decorator) == "functools.cache":
            return decorator
        if not isinstance(decorator, ast.Call) or self.safe_path(decorator.func) != "functools.lru_cache":
            return None
        if (len(decorator.args) == 1 and not decorator.keywords
                and isinstance(decorator.args[0], ast.Constant) and decorator.args[0].value is None):
            return decorator.func
        if not decorator.args and len(decorator.keywords) == 1:
            option = decorator.keywords[0]
            if option.arg == "maxsize" and isinstance(option.value, ast.Constant) and option.value.value is None:
                return decorator.func
        return None

    def prepare_memoization(self):
        for function in self.tree.body:
            if not isinstance(function, ast.FunctionDef) or len(function.decorator_list) != 1:
                continue
            decorator, = function.decorator_list
            reference = self.cache_reference(decorator)
            if reference is None:
                continue
            if any(isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
                   and node.value.id == function.name
                   and node.attr in {"cache_clear", "cache_info", "cache_parameters", "__wrapped__"}
                   for node in self.parents):
                continue
            args = function.args
            parameters = args.posonlyargs + args.args
            if (not parameters or args.vararg or args.kwarg or args.kwonlyargs or args.defaults
                    or not terminates(function.body)):
                continue
            body = list(function_body_nodes(function.body))
            if any(isinstance(item, (ast.Yield, ast.YieldFrom, ast.With, ast.AsyncWith))
                   or getattr(item, "finalbody", ()) for item in body):
                continue
            returns = [item for item in body if isinstance(item, ast.Return)]
            if not returns or any(item.value is None for item in returns):
                continue
            first = function.body[ast.get_docstring(function, clean=False) is not None]
            indent = self.source.indentation(first)
            if not indent or indent.strip():
                continue
            decorator_start, end = self.source.span(decorator)
            at = self.source.offsets[decorator.lineno - 1]
            prefix = self.source.data[at:decorator_start]
            suffix = self.source.data[end:self.source.offsets[decorator.end_lineno]].strip()
            if (prefix.strip() != b"@" or suffix and not suffix.startswith(b"#")
                    or self.source.comments_in(at, end)):
                continue

            table = self.fresh_name(f"memo_{function.name}")
            key = self.fresh_name("key")
            result = self.fresh_name("result")
            arguments = ", ".join(parameter.arg for parameter in parameters)
            self.source.edit(at, end, f"{table} = {{}}")
            start, _ = self.source.span(first)
            lookup = f"{key} = ({arguments},)\n{indent}if {key} in {table}:\n{indent * 2}return {table}[{key}]\n{indent}"
            self.source.edit(start, start, lookup)
            for item in returns:
                start, end = self.source.span(item)
                return_indent = self.source.indentation(item)
                separator = "; " if return_indent.strip() else f"\n{return_indent}"
                self.source.edit(start, start + len("return"), f"{result} =")
                self.source.edit(end, end, f"{separator}{table}[{key}] = {result}{separator}return {result}")
            self.cache_references.add(reference)

    def replace(self, node, replacement):
        start, end = self.source.span(node)
        if self.source.comments_in(start, end):
            self.warn(node, "式の途中にあるコメントを維持したため、この式は手動で変換してください")
            return False
        self.source.edit(start, end, replacement)
        return True

    def note_setting(self, node, path):
        if path == "sys.setrecursionlimit":
            self.warn(node, "setrecursionlimit を無効化しました")
        elif path == "warnings.warn":
            self.warn(node, "warnings.warn を無効化しました")

    def removable_warning(self, statement):
        if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
            return False
        call = statement.value

        def trivial(value):
            return (isinstance(value, ast.Constant) or isinstance(value, ast.Name)
                    and value.id in WARNING_TYPES and not self.bindings[value.id])

        return (self.safe_path(call.func) == "warnings.warn"
                and all(trivial(value) for value in call.args)
                and all(option.arg and trivial(option.value) for option in call.keywords)
                and not self.source.comments_in(*self.source.span(statement)))

    def uses_of(self, name):
        return (node for node in self.parents if isinstance(node, ast.Name)
                and node.id == name and isinstance(node.ctx, ast.Load))

    def replace_import(self, node, aliases, assignments):
        start, end = self.source.span(node)
        statements = []
        if aliases:
            prefix = "import" if isinstance(node, ast.Import) else f"from {node.module} import"
            names = [f"{a.name} as {a.asname}" if a.asname else a.name for a in aliases]
            statements.append(f"{prefix} {', '.join(names)}")
        statements.extend(assignments)
        comments = self.source.comments_in(start, end)
        replacement = "\n".join([*comments, "; ".join(statements or ["pass"])])
        self.source.edit(start, end, replacement)

    def visit_Import(self, node):
        aliases = []
        for alias in node.names:
            if self.parents[node] is self.tree and alias.name == "math" and not alias.asname:
                if self.math_imported and self.bindings["math"] == self.math_imports:
                    continue
                self.math_imported = True
            member = SUPPRESSED_MODULE_MEMBERS.get(alias.name)
            if member is None:
                aliases.append(alias)
                continue
            name = binding_name(node, alias)
            if (self.parents[node] is self.tree and self.paths.get(name) == alias.name
                    and all(isinstance(self.parents[ref], ast.Attribute)
                            and self.safe_path(self.parents[ref]) == member
                            and not self.source.comments_in(*self.source.span(self.parents[ref]))
                            for ref in self.uses_of(name))):
                continue
            self.warn(node, f"{alias.name} の利用箇所を手動で変換してください")
            aliases.append(alias)
        if len(aliases) != len(node.names):
            self.replace_import(node, aliases, [])

    def visit_ImportFrom(self, node):
        if node.level or self.parents[node] is not self.tree:
            return
        if node.module == "__future__" and all(alias.name in {
            "annotations", "absolute_import", "division", "generator_stop", "generators",
            "nested_scopes", "print_function", "unicode_literals", "with_statement",
        } and alias.asname is None for alias in node.names):
            self.replace_import(node, [], [])
            return
        aliases = []
        assignments = []
        for alias in node.names:
            path = f"{node.module}.{alias.name}"
            name = binding_name(node, alias)
            # Reimporting collections.defaultdict can crash Codon's type checker.
            if path == "collections.defaultdict" and not self.bindings["*"]:
                if name in self.collection_imports:
                    continue
                if self.bindings[name] == sum(
                        binding_name(stmt, a) == name and a.name == alias.name
                        for stmt in self.tree.body if isinstance(stmt, ast.ImportFrom)
                        and not stmt.level and stmt.module == node.module for a in stmt.names):
                    self.collection_imports.add(name)
            if node.module == "typing" and self.paths.get(name) == path:
                references = set(self.uses_of(name))
                if references and references <= self.skip:
                    continue
            if path == "array.array" and self.paths.get(name) == path and self.convert_arrays(name):
                self.warn(alias, "整数の array を list に変換しました。要素の範囲とメモリ使用量を確認してください")
                continue
            if path in MEMOIZATION_WARNINGS:
                if self.paths.get(name) == path and all(ref in self.cache_references for ref in self.uses_of(name)):
                    continue
                self.warn(alias, MEMOIZATION_WARNINGS[path])
            kind = MEMBERS.get(path)
            if kind and self.paths.get(name) == path and path not in self.mutated_paths:
                if path == "warnings.warn" and all(self.removable_warning(self.parents.get(self.parents[ref]))
                                                   for ref in self.uses_of(name)):
                    continue
                assignments.append(f"{name} = {self.shim(kind)}")
                self.note_setting(alias, path)
            else:
                aliases.append(alias)
        if len(aliases) != len(node.names):
            self.replace_import(node, aliases, assignments)

    def convert_arrays(self, name):
        if self.bindings["list"]:
            return False
        edits = []
        for ref in self.uses_of(name):
            parent = self.parents[ref]
            if isinstance(parent, ast.Subscript) and parent.slice is ref and named(parent.value, "list"):
                edits.append((*self.source.span(ref), "list[int]"))
                continue
            if not (isinstance(parent, ast.Call) and parent.func is ref and len(parent.args) in (1, 2)
                    and not parent.keywords and isinstance(parent.args[0], ast.Constant)
                    and parent.args[0].value in ("i", "I", "b", "B", "h", "H", "l", "L", "q", "Q")):
                return False
            if len(parent.args) == 1:
                start, end = self.source.span(parent)
                if self.bindings["int"] or self.source.comments_in(start, end):
                    return False
                edits.append((start, end, "list[int]()"))
                continue
            start, end = self.source.span(ref)[0], self.source.span(parent.args[1])[0]
            if self.source.comments_in(start, end) or self.source.data[self.source.span(parent.args[0])[1]:end].strip() != b",":
                return False
            edits.append((start, end, "list("))
        for edit in edits:
            self.source.edit(*edit)
        return True

    def visit_FunctionDef(self, node):
        if node.name.startswith("_p2c_") and any(
                self.source.segment(node) == template.format(name=node.name).strip()
                for template in SHIMS.values()):
            return
        self.prepare_sequences(node.body)
        self.prepare_signature(node)
        if node in self.plain_functions:
            self.convert_tree_dp(node)
        for child in ast.iter_child_nodes(node):
            reference = child.func if isinstance(child, ast.Call) else child
            if reference not in self.cache_references:
                self.visit(child)

    def convert_tree_dp(self, function):
        """Replace a parent-skipping DFS with a stack of suspended merge loops."""
        args = function.args
        if (len(args.args) != 2 or args.posonlyargs or args.vararg or args.kwonlyargs or args.kwarg
                or len(function.body) < 3 or self.bindings["len"] or self.bindings["*"]
                or DYNAMIC_LOOKUP & self.loaded_names):
            return
        vertex, parent = (arg.arg for arg in args.args)
        *prefix, init, loop, result = function.body
        state = assignment_name(init)
        if (not state or not isinstance(init.value, ast.List) or not init.value.elts
                or not all(isinstance(item, ast.Constant) for item in init.value.elts)
                or not all(isinstance(stmt, ast.Global) for stmt in prefix)
                or not isinstance(result, ast.Return) or not named(result.value, state)
                or not isinstance(loop, ast.For) or loop.orelse or len(loop.body) < 2
                or not isinstance(loop.target, ast.Name) or not isinstance(loop.iter, ast.Subscript)
                or not named(loop.iter.slice, vertex) or not isinstance(loop.iter.value, ast.Name)):
            return
        graph, child = loop.iter.value.id, loop.target.id
        guard, descend = loop.body[:2]
        value = assignment_name(descend)
        if (not value or len({vertex, parent, child, state, value, graph}) != 6
                or not called(descend.value, function.name) or descend.value.keywords
                or len(descend.value.args) != 2 or not named(descend.value.args[0], child)
                or not named(descend.value.args[1], vertex)):
            return
        match guard:
            case ast.If(test=ast.Compare(left=ast.Name(id=left), ops=[ast.Eq()],
                                         comparators=[ast.Name(id=right)]),
                        body=[ast.Continue()], orelse=[]):
                if {left, right} != {parent, child}:
                    return
            case _:
                return
        # Index only known adjacency lists. The saved list and index stand in
        # for the original iterator, even if a merge changes the graph.
        if self.bindings[graph] != 1 or not any(
                assignment_name(stmt) == graph and isinstance(stmt.value, ast.ListComp)
                and isinstance(stmt.value.elt, ast.List) for stmt in self.tree.body):
            return
        # On return the current vertex becomes the parent's loop variable.
        if any(isinstance(item, (ast.Return, ast.Break, ast.Yield, ast.YieldFrom, ast.Lambda,
                                 ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
               or named(item, vertex) and not isinstance(item.ctx, ast.Load)
               or named(item, function.name) and item is not descend.value.func
               for item in ast.walk(loop)):
            return
        if any(name in {state, child, value} for stmt in prefix for name in stmt.names):
            return
        indent = self.source.indentation(loop)
        inner = self.source.indentation(descend)
        start, end = self.source.span(loop)[0], self.source.span(descend)[1]
        if (not indent or indent.strip() or inner.strip() or not inner.startswith(indent)
                or self.source.comments_in(start, end) or init.lineno != init.end_lineno):
            return
        nested = inner + inner[len(indent):]
        stack = self.fresh_name("stack")
        edges = self.fresh_name("edges")
        index = self.fresh_name("index")
        frame = f"{vertex}, {parent}, {state}, {edges}, {index}"
        self.source.edit(start, end, f"""{stack} = []
{indent}{edges} = {graph}[{vertex}]
{indent}{index} = 0
{indent}while True:
{inner}if {index} < len({edges}):
{nested}{child} = {edges}[{index}]
{nested}{index} += 1
{nested}if {left} == {right}: continue
{nested}{stack}.append(({frame}))
{nested}{vertex}, {parent} = {child}, {vertex}
{nested}{self.source.segment(init)}
{nested}{edges} = {graph}[{vertex}]
{nested}{index} = 0
{nested}continue
{inner}if not {stack}: break
{inner}{child}, {value} = {vertex}, {state}
{inner}{frame} = {stack}.pop()""")
        self.warn(function, "木 DP の再帰呼び出しを明示的なスタックに変換しました")

    def prepare_signature(self, node):
        self.convert_keyword_only(node)
        self.prepare_returns(node)
        if node not in self.plain_functions:
            return
        params = node.args.posonlyargs + node.args.args
        if len(params) == 2 and all(isinstance(p.annotation, ast.Subscript)
                                    and named(p.annotation.value, "tuple") for p in params):
            for ref in self.uses_of(node.name):
                call = self.parents[ref]
                if (isinstance(call, ast.Call) and self.safe_path(call.func) == "functools.cmp_to_key"
                        and call.args == [ref] and all(any(isinstance(n, ast.Subscript) and named(n.slice, p.arg)
                                                           for n in function_body_nodes(node.body)) for p in params)):
                    for p in params:
                        start, end = self.source.span(p)
                        if not self.source.comments_in(start, end):
                            self.source.edit(self.source.data.index(b":", start, end), end, "")
                            self.warn(p, "添字に使う比較関数の引数から tuple 注釈を取り除きました")
                    break
        for index, param in enumerate(params):
            hint = param.annotation
            if not (isinstance(hint, ast.Subscript) and named(hint.value, "list")):
                continue
            for call in self.parents:
                if not called(call, node.name) or len(call.args) <= index:
                    continue
                arg = call.args[index]
                if not (self.is_iterator(arg) or isinstance(arg, ast.Call)
                        and isinstance(arg.func, ast.Name) and arg.func.id in self.generators):
                    continue
                start, end = self.source.span(param)
                colon = self.source.data.index(b":", start, end)
                if not self.source.comments_in(colon, end) and not any(
                        colon <= pos < end for pos, *_ in self.source.edits):
                    self.source.edit(colon, end, "")
                    self.warn(param, "イテレータが渡される引数の list 注釈を取り除きました")
                break

    def convert_keyword_only(self, node):
        args = node.args
        if not args.kwonlyargs or args.vararg or not all(args.kw_defaults):
            return
        first = args.kwonlyargs[0]
        start = self.source.span(node)[0]
        end = self.source.span(first)[0]
        marker = re.search(rb"\*\s*,\s*$", self.source.data[start:end])
        if not marker:
            return
        self.source.edit(start + marker.start(), end, "")
        self.warn(first, "キーワード専用引数を通常の引数に変換しました")
        if node not in self.plain_functions:
            return
        for param, default in zip(args.kwonlyargs, args.kw_defaults):
            if param.annotation or not isinstance(default, ast.Constant) or type(default.value) is not bool:
                continue
            # A literal flag can select different return types at compile time.
            branches = [n for n in function_body_nodes(node.body) if isinstance(n, ast.If) and named(n.test, param.arg)]
            if (any(isinstance(branch.body[-1], ast.Return) for branch in branches)
                    and all(isinstance(kw.value, ast.Constant) and type(kw.value.value) is bool
                            for call in self.parents if called(call, node.name)
                            for kw in call.keywords if kw.arg in (param.arg, None))):
                end = self.source.span(param)[1]
                self.source.edit(end, end, ": Static[bool]")

    def prepare_returns(self, node):
        body = list(function_body_nodes(node.body))
        returns = [item for item in body if isinstance(item, ast.Return)]
        if (not node.returns and not self.bindings["float"] and not self.bindings["*"]
                and any(isinstance(n, ast.Div) for n in body)):
            self.prepare_float_arithmetic(node, body, returns)
        fallthrough = (not node.returns and returns and not terminates(node.body)
                       and all(r.value is not None for r in returns)
                       and not any(isinstance(n, (ast.Yield, ast.YieldFrom)) for n in body)
                       and isinstance(node.body[-1], (ast.For, ast.If)))
        if not node.returns and (fallthrough or any(isinstance(r.value, ast.Constant) and r.value.value is None
                                                    for r in returns)):
            for item in returns:
                if isinstance(item.value, (ast.Subscript, ast.Tuple)):
                    self.wrap(item.value, "Optional((", "))")
        if (node.returns not in self.skip and isinstance(node.returns, ast.Subscript) and named(node.returns.value, "list")
                and any(isinstance(r.value, ast.Constant) and r.value.value is None for r in returns)):
            self.wrap(node.returns, "Optional[", "]")
        if fallthrough:
            end = self.source.offsets[node.end_lineno - 1] + len(self.source.lines[node.end_lineno - 1].encode())
            self.source.edit(end, end, "\n" + self.source.indentation(node.body[0]) + "return None")

    def prepare_float_arithmetic(self, function, body, returns):
        # Follow true division through simple arithmetic temporaries.
        params = function.args.posonlyargs + function.args.args
        counts = binding_counts(body)
        floats = set()

        def floating(expr):
            if isinstance(expr, ast.Name):
                return expr.id in floats
            if isinstance(expr, ast.BinOp):
                return (isinstance(expr.op, ast.Div) or isinstance(expr.op, (ast.Add, ast.Sub, ast.Mult))
                        and (floating(expr.left) or floating(expr.right)))
            return isinstance(expr, ast.Constant) and type(expr.value) is float

        for stmt in body:
            name = assignment_name(stmt)
            if name and counts[name] == 1 and floating(stmt.value):
                floats.add(name)
        # A search bound initially written as 0 can acquire a fractional
        # midpoint in a later iteration. Fix its type at initialization.
        bounds = set()
        for loop in function.body:
            if not isinstance(loop, ast.While) or not isinstance(loop.test, ast.Compare):
                continue
            tested = {n.id for n in ast.walk(loop.test) if isinstance(n, ast.Name)}
            midpoints = {assignment_name(s) for s in loop.body if assignment_name(s)
                         and isinstance(s.value, ast.BinOp) and isinstance(s.value.op, ast.Div)}
            for update in function_body_nodes(loop.body):
                name = assignment_name(update)
                if name in tested and (floating(update.value) or isinstance(update.value, ast.Name)
                                       and update.value.id in midpoints):
                    bounds.add(name)
        for stmt in function.body:
            if assignment_name(stmt) in bounds and isinstance(stmt.value, ast.Constant) and integer_value(stmt.value) == 0:
                self.replace(stmt.value, "0.0")
                self.warn(stmt, "小数で更新される探索区間の初期値を float に変換しました")
        if bounds and function in self.plain_functions:
            for call in self.parents:
                if called(call, function.name):
                    for param, arg in zip(params, call.args):
                        if (param.arg in bounds and not param.annotation and isinstance(arg, ast.Constant)
                                and integer_value(arg) == 0):
                            self.replace(arg, "0.0")
                            self.warn(arg, "小数で更新される探索区間の引数を float に変換しました")

        # Interpolation functions may return the unchanged endpoints early.
        if len(returns) < 2 or not all(isinstance(r.value, ast.Tuple) for r in returns):
            return
        result = returns[-1].value.elts
        if not result or not all(map(floating, result)):
            return
        names = {p.arg for p in params if not p.annotation}
        for ret in returns[:-1]:
            if (len(ret.value.elts) == len(result)
                    and all(isinstance(v, ast.Name) and v.id in names for v in ret.value.elts)):
                for value in ret.value.elts:
                    self.wrap(value, "float(")
                self.warn(ret, "計算結果と戻り値の型を揃えるためタプルの各要素を float に変換しました")

    def prepare_sequences(self, statements):
        if self.bindings["*"]:
            return
        nodes = list(function_body_nodes(statements))
        counts = binding_counts(n for n in nodes if n not in self.skip)
        assignments = {assignment_name(n): n.value for n in nodes if assignment_name(n)}
        self.prepare_bounded_products(statements, counts)
        self.prepare_divided_sums(nodes, counts, assignments)
        # Resolve function-local aliases only for calls after the binding in
        # the same scope, including loops but excluding nested functions.
        local_readers = {}
        for stmt in statements:
            name = assignment_name(stmt)
            if (name and isinstance(self.parents[stmt], ast.FunctionDef) and counts[name] == 1
                    and isinstance(stmt.value, ast.Attribute) and self.safe_path(stmt.value) in READERS):
                local_readers[name] = stmt.value
        # Resolve reads before converting their enclosing tuple expressions.
        for node in nodes:
            if isinstance(node, ast.Name) and node.id in local_readers and isinstance(node.ctx, ast.Load):
                reader = local_readers[node.id]
                if node.lineno > reader.end_lineno:
                    self.reader_aliases[node] = reader
        self.prepare_empty_lists(nodes, counts, assignments)
        self.prepare_string_lists(assignments, counts)
        self.prepare_dict_defaults(nodes, counts, assignments)
        nonlocals = {name for stmt in nodes if isinstance(stmt, ast.FunctionDef)
                     for n in function_body_nodes(stmt.body) if isinstance(n, ast.Nonlocal) for name in n.names}
        binary = {name for name, value in assignments.items()
                  if counts[name] == 1 and self.from_binary_read(value)}
        buffers = {}
        lists = set()
        for name, value in assignments.items():
            # Tuple slicing requires literal bounds in Codon. Only pass a
            # runtime slice to the sum helper for known list constructions.
            origin = value
            while isinstance(origin, ast.BinOp) and isinstance(origin.op, (ast.Add, ast.Mult)):
                origin = origin.left
            if counts[name] == 1 and (isinstance(origin, (ast.List, ast.ListComp))
                    or any(called(origin, f) and not self.bindings[f] for f in ("list", "sorted"))):
                lists.add(name)
            if isinstance(value, ast.BinOp) and isinstance(value.op, ast.Mult):
                value = value.left
            if called(value, "bytearray") and not self.bindings["bytearray"] and counts[name] == 1:
                buffers[name] = value
        for node in nodes:
            if (called(node, "print") and not self.bindings["print"] and len(node.args) == 1
                    and not node.keywords and not isinstance(node.args[0], ast.Starred)):
                if self.float_output and isinstance(node.args[0], (ast.Name, ast.BinOp, ast.Call)):
                    self.replace(node.func, self.shim("print_number"))
                elif not isinstance(node.args[0], ast.Constant) and self.in_loop(node):
                    self.replace(node.func, self.shim("print_value"))
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "join" and len(node.args) == 1 and not node.keywords
                    and isinstance(node.func.value, ast.Constant) and isinstance(node.func.value.value, str)
                    and isinstance(node.args[0], ast.Name) and not self.bindings["str"]):
                self.prepare_output_list(node, assignments)
            if (isinstance(node, ast.Assign) and len(node.targets) > 1 and isinstance(node.value, ast.Constant)
                    and all(isinstance(t, ast.Name) and t.id in nonlocals for t in node.targets)):
                # Codon aliases the captured storage of chained assignments.
                self.replace(node, "; ".join(f"{t.id} = {self.source.segment(node.value)}" for t in node.targets))
            if (isinstance(node, ast.IfExp) and isinstance(node.body, ast.Tuple)
                    and isinstance(node.orelse, ast.Tuple) and len(node.body.elts) != len(node.orelse.elts)
                    and all(integer_value(t) is not None for t in node.body.elts + node.orelse.elts)):
                name = assignment_name(self.parents[node])
                if name and counts[name] == 1 and all(isinstance(self.parents[n], ast.For)
                        and self.parents[n].iter is n for n in nodes if named(n, name) and isinstance(n.ctx, ast.Load)):
                    for branch in (node.body, node.orelse):
                        self.wrap(branch, "list(")
            if (isinstance(node, ast.For) and isinstance(node.iter, ast.Name)
                    and isinstance(assignments.get(node.iter.id), ast.List)
                    and any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                            and n.func.attr in {"append", "extend"} and named(n.func.value, node.iter.id)
                            for n in function_body_nodes(node.body))):
                self.wrap(node.iter, f"{self.shim('growing_list')}(")
            if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Compare) and not self.bindings["int"]:
                # Index a list with 0 or 1. Keep bool keys in dictionaries.
                root = node.value
                depth = 0
                while isinstance(root, ast.Subscript):
                    root = root.value
                    depth += 1
                if isinstance(root, ast.Name) and root.id in lists:
                    sequence = assignments[root.id]
                    while depth and isinstance(sequence, ast.ListComp):
                        sequence = sequence.elt
                        depth -= 1
                    if isinstance(sequence, ast.BinOp) and isinstance(sequence.op, ast.Mult):
                        sequence = sequence.left
                    if not depth and isinstance(sequence, (ast.List, ast.ListComp)):
                        self.wrap(node.slice, "int(")
            if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
                if node.value.id in lists and isinstance(node.slice, ast.Slice):
                    self.list_slices.add(node)
                if node.value.id in buffers and isinstance(node.slice, ast.Slice):
                    self.byte_buffers.add(node)
                if (node.value.id in binary and isinstance(node.ctx, ast.Load)
                        and not isinstance(node.slice, ast.Slice) and not self.bindings["ord"]):
                    self.wrap(node, "ord(")
            if (isinstance(node, (ast.For, ast.comprehension)) and self.from_binary_read(node.iter)
                    and not self.bindings["ord"] and not self.bindings["map"]):
                self.wrap(node.iter, "map(ord, ")
            if called(node, "zip") and not self.bindings["zip"]:
                self.convert_transpose(node, assignments)
            if isinstance(node, ast.GeneratorExp) and self.is_iterator(node.elt):
                self.convert_tuple(node.elt, node.elt, self.row_width(node, nodes))
            if called(node, "tuple") and not self.bindings["tuple"] and len(node.args) == 1 and not node.keywords:
                self.convert_fixed_tuple(node, nodes, assignments)
        for name, call in buffers.items():
            if self.only_flag_access(name, call):
                self.flag_buffers.add(call)

    def in_loop(self, node):
        while node in self.parents:
            node = self.parents[node]
            if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Lambda)):
                return False
            if isinstance(node, (ast.For, ast.While)):
                return True
        return False

    def prepare_output_list(self, join, assignments):
        # Keep integers unformatted until the final join. Require one append
        # site so that the list still has a single element type in Codon.
        target = join.args[0]
        initial = assignments.get(target.id)
        if (not isinstance(initial, ast.List) or initial.elts or self.bindings[target.id] != 1
                or self.source.comments_in(*self.source.span(join)) or DYNAMIC_LOOKUP & self.loaded_names):
            return
        conversion = None
        for use in self.uses_of(target.id):
            parent = self.parents[use]
            if use is target or isinstance(parent, (ast.If, ast.IfExp)) and parent.test is use:
                continue
            if not isinstance(parent, ast.Attribute) or parent.attr != "append" or conversion:
                return
            call = self.parents[parent]
            if (not isinstance(call, ast.Call) or call.func is not parent or call.keywords
                    or len(call.args) != 1 or not called(call.args[0], "str")):
                return
            conversion = call.args[0]
        if (not conversion or len(conversion.args) != 1 or conversion.keywords
                or isinstance(conversion.args[0], ast.Starred)):
            return
        self.replace(conversion.func, self.shim("output_item"))
        self.replace(join, f"{self.shim('join_values')}({self.source.segment(join.func.value)}, {target.id})")
        self.skip.add(join)

    def only_flag_access(self, name, call):
        # A byte is enough when the buffer never escapes and its elements are
        # only tested for truth or cleared via a slice.
        if (self.bindings[name] != 1 or len(call.args) != 1 or call.keywords
                or not isinstance(call.args[0], ast.Constant) or call.args[0].value not in (b"\0", b"\1")):
            return False
        for use in self.uses_of(name):
            sub = self.parents[use]
            if not isinstance(sub, ast.Subscript) or sub.value is not use:
                return False
            parent = self.parents[sub]
            if isinstance(sub.ctx, ast.Store):
                if sub not in self.byte_buffers or not self.clear_slice_args(parent):
                    return False
            elif not (isinstance(parent, (ast.If, ast.While, ast.IfExp)) and parent.test is sub
                      or isinstance(parent, ast.comprehension) and sub in parent.ifs):
                return False
        return True

    def clear_slice_args(self, node):
        if (not isinstance(node, ast.Assign) or len(node.targets) != 1
                or not called(node.value, "bytes") or self.bindings["bytes"]
                or len(node.value.args) != 1 or node.value.keywords
                or isinstance(node.value.args[0], ast.Starred)
                or self.source.comments_in(*self.source.span(node))):
            return None
        return self.slice_arguments(node.targets[0])

    def prepare_divided_sums(self, nodes, counts, assignments):
        # A running sum of a geometrically decreasing term needs two floats:
        # both the term updated by /= and the accumulator initialized to zero.
        if self.bindings["float"]:
            return
        for update in nodes:
            if not (isinstance(update, ast.AugAssign) and isinstance(update.op, ast.Div)
                    and isinstance(update.target, ast.Name) and self.in_loop(update)):
                continue
            name = update.target.id
            initial = assignments.get(name)
            if not (counts[name] == 2 and isinstance(initial, ast.Name) and initial.id in self.input_integers):
                continue
            uses = [self.parents[n] for n in nodes if named(n, name) and isinstance(n.ctx, ast.Load)]
            sums = [u.target.id for u in uses if isinstance(u, ast.AugAssign) and isinstance(u.op, ast.Add)
                    and isinstance(u.target, ast.Name) and self.parents[u] is self.parents[update]]
            if (len(sums) == 1 and counts[sums[0]] == 2 and integer_value(assignments.get(sums[0])) == 0
                    and all(isinstance(u, (ast.Compare, ast.AugAssign)) for u in uses)):
                self.wrap(initial, "float(")
                self.replace(assignments[sums[0]], "0.0")
                self.warn(update, "除算を繰り返す項とその累積和を float で初期化しました")

    def prepare_bounded_products(self, statements, counts):
        # A typical feasibility check exits immediately when a running product
        # exceeds the bound. Test the wide product before narrowing to int.
        if self.bindings["int"] or self.bindings["Int"]:
            return
        for init, loop in zip(statements, statements[1:]):
            name = assignment_name(init)
            if not (name and counts[name] == 2 and integer_value(init.value) == 1
                    and isinstance(loop, ast.For) and len(loop.body) >= 2):
                continue
            mul, guard = loop.body[:2]
            if not (isinstance(mul, ast.AugAssign) and named(mul.target, name)
                    and isinstance(mul.op, ast.Mult) and isinstance(mul.value, ast.Name)
                    and isinstance(guard, ast.If) and len(guard.body) == 1
                    and isinstance(guard.body[0], ast.Return) and isinstance(guard.body[0].value, ast.Constant)
                    and isinstance(guard.test, ast.Compare) and named(guard.test.left, name)
                    and len(guard.test.ops) == 1 and isinstance(guard.test.ops[0], ast.Gt)
                    and isinstance(guard.test.comparators[0], ast.Name)):
                continue
            limit = guard.test.comparators[0].id
            if name == limit or any(self.source.comments_in(*self.source.span(n)) for n in (mul, guard.test)):
                continue
            exceeded = self.fresh_name("exceeded")
            helper = self.shim("bounded_product")
            self.replace(mul, f"{name}, {exceeded} = {helper}({name}, {mul.value.id}, {limit})")
            self.replace(guard.test, exceeded)
            self.skip.update((mul, guard.test))
            self.warn(mul, "途中の積を 128 ビットで比較します。上限以下の積が int に収まることを確認してください")

    def convert_transpose(self, node, assignments):
        if node.keywords or len(node.args) != 1 or not isinstance(node.args[0], ast.Starred):
            return
        arg = node.args[0]
        if not isinstance(arg.value, ast.Name):
            return
        rows = assignments.get(arg.value.id)
        consumer = self.parents[node]
        # The shim yields lists, so only use it where the columns are unpacked or reduced.
        unpacked = (isinstance(consumer, (ast.For, ast.comprehension)) and isinstance(consumer.target, ast.Tuple)
                    and isinstance(rows, ast.ListComp) and (called(rows.elt, "list")
                    or isinstance(rows.elt, (ast.List, ast.ListComp))))
        reduced = (called(consumer, "map") and len(consumer.args) == 2 and not self.bindings["map"]
                   and any(named(consumer.args[0], f) and not self.bindings[f] for f in ("min", "max", "sum")))
        # Matrix multiplication commonly materializes the columns of a typed matrix.
        matrix = False
        if (called(consumer, "list") and not self.bindings["list"] and len(consumer.args) == 1
                and arg.value.id not in assignments):
            scope = self.parents[node]
            while scope is not self.tree and not isinstance(scope, ast.FunctionDef):
                scope = self.parents[scope]
            if isinstance(scope, ast.FunctionDef):
                for param in scope.args.args + scope.args.posonlyargs:
                    hint = param.annotation
                    if (param.arg == arg.value.id and isinstance(hint, ast.Subscript)
                            and named(hint.value, "list") and isinstance(hint.slice, ast.Subscript)
                            and named(hint.slice.value, "list")):
                        matrix = True
                        self.warn(node, "転置した行列の各列をタプルからリストに変換しました")
        if unpacked or reduced or matrix:
            self.source.edit(*self.source.span(node.func), self.shim("transpose"))
            star = self.source.span(arg)[0]
            self.source.edit(star, star + 1, "")

    def prepare_dict_defaults(self, nodes, counts, assignments):
        global_names = {name for n in nodes if isinstance(n, ast.Global) for name in n.names}
        if global_names:
            self.type_global_counters(nodes, global_names)
        list_maps = set()
        dict_lists = set()
        for name, value in assignments.items():
            if (counts[name] == 1 and isinstance(value, ast.ListComp)
                    and (isinstance(value.elt, ast.Dict) or isinstance(value.elt, ast.Call)
                         and self.safe_path(value.elt.func) == "collections.defaultdict")):
                dict_lists.add(name)
        for call in nodes:
            # A dict view is false when empty. Codon returns a generator instead.
            if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                    and call.func.attr in {"values", "keys", "items"} and not call.args and not call.keywords
                    and isinstance(call.func.value, ast.Subscript) and isinstance(call.func.value.value, ast.Name)
                    and call.func.value.value.id in dict_lists and not self.bindings["len"]):
                parent = self.parents[call]
                if (isinstance(parent, ast.BoolOp) and parent.values[-1] is not call
                        and isinstance(self.parents[parent], (ast.If, ast.While, ast.IfExp))
                        and self.parents[parent].test is parent):
                    end = self.source.span(call.func.value)[1]
                    stop = self.source.span(call)[1]
                    if self.source.data[end:stop].strip() == f".{call.func.attr}()".encode():
                        self.wrap(call.func.value, "(len(", ") != 0)")
                        self.source.edit(end, stop, "")
            if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                    and call.func.attr == "setdefault" and isinstance(call.func.value, ast.Name)
                    and len(call.args) == 2 and isinstance(call.args[1], ast.List)):
                name = call.func.value.id
                if counts[name] == 1 and isinstance(assignments.get(name), ast.Dict):
                    list_maps.add(name)
        if not list_maps:
            return
        for node in nodes:
            if isinstance(node, ast.FunctionDef):
                scope = list(function_body_nodes(node.body))
                hidden = binding_counts([*scope, *ast.walk(node.args)])
                self.convert_dict_get(scope, list_maps - hidden.keys())
        self.convert_dict_get(nodes, list_maps)

    def type_global_counters(self, nodes, global_names):
        # A reset inside a function can be realized before any module-level
        # access to the dictionary has established its key type.
        if any(self.bindings[n] for n in ("int", "dict", "map", "list", "range")):
            return
        arrays = set()
        integers = set(self.input_integers)

        def int_key(expr):
            if isinstance(expr, ast.Name):
                return expr.id in integers
            if isinstance(expr, ast.Subscript):
                return isinstance(expr.value, ast.Name) and expr.value.id in arrays and not isinstance(expr.slice, ast.Slice)
            if isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Mult, ast.FloorDiv, ast.Add, ast.Sub)):
                return int_key(expr.left) and int_key(expr.right)
            return integer_value(expr) is not None

        for stmt in function_body_nodes(self.tree.body):
            if isinstance(stmt, ast.For) and called(stmt.iter, "range") and isinstance(stmt.target, ast.Name):
                integers.add(stmt.target.id)
            name = assignment_name(stmt)
            if not name:
                continue
            value = self.no_arg_return(stmt.value) or stmt.value
            if (called(value, "list") and value.args and called(value.args[0], "map")
                    and value.args[0].args and named(value.args[0].args[0], "int") and self.bindings[name] == 1):
                arrays.add(name)
            elif int_key(value):
                integers.add(name)
            else:
                integers.discard(name)

        for stmt in nodes:
            if not (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
                    and isinstance(stmt.targets[0], ast.Tuple) and isinstance(stmt.value, ast.Tuple)):
                continue
            for target, call in zip(stmt.targets[0].elts, stmt.value.elts):
                if (not isinstance(target, ast.Name) or target.id not in global_names or not isinstance(call, ast.Call)
                        or self.safe_path(call.func) != "collections.defaultdict" or call.keywords
                        or len(call.args) != 1 or not named(call.args[0], "int")):
                    continue
                uses = [self.parents[r] for r in self.uses_of(target.id)]
                if uses and all(isinstance(u, ast.Subscript) and named(u.value, target.id) and int_key(u.slice)
                                for u in uses):
                    self.replace(call, f"{self.source.segment(call.func)}(int, dict[int, int]())")
                    self.warn(call, f"{target.id} の添字から defaultdict のキーを int と推定しました")

    def prepare_string_lists(self, assignments, counts):
        for name, init in assignments.items():
            if counts[name] != 1 or self.bindings[name] != 1 or DYNAMIC_LOOKUP & self.loaded_names:
                continue
            # A dummy row before one-indexed strings is never read as a value.
            if (isinstance(init, ast.BinOp) and isinstance(init.op, ast.Add)
                    and isinstance(init.left, ast.List) and len(init.left.elts) == 1
                    and integer_value(init.left.elts[0]) == -1 and isinstance(init.right, ast.ListComp)
                    and called(init.right.elt, "input") and not init.right.elt.args
                    and (not self.bindings["input"] or self.integer_input_line(init.right.elt))):
                rows = [self.parents[r] for r in self.uses_of(name)]
                if rows and all(isinstance(row, ast.Subscript) and named(row.value, name)
                                and integer_value(row.slice) != 0 and isinstance(self.parents[row], ast.Subscript)
                                and self.parents[row].value is row for row in rows):
                    self.replace(init.left.elts[0], '""')
                    self.warn(init, "文字列リストの先頭のダミーを空文字列に置き換えました")
            if (isinstance(init, ast.ListComp) and isinstance(init.elt, ast.BinOp)
                    and isinstance(init.elt.op, ast.Mult) and isinstance(init.elt.left, ast.List)
                    and len(init.elt.left.elts) == 1 and integer_value(init.elt.left.elts[0]) == -1):
                self.convert_string_grid(name, init.elt.left.elts[0])

    def convert_string_grid(self, name, sentinel):
        # Only change a sentinel that is tested for equality, overwritten
        # with characters and never exposed outside of joined rows.
        tests = []
        joined = written = False
        for ref in self.uses_of(name):
            row = self.parents[ref]
            if not isinstance(row, ast.Subscript) or row.value is not ref:
                return
            cell = self.parents[row]
            if (isinstance(cell, ast.Call) and isinstance(cell.func, ast.Attribute)
                    and cell.func.attr == "join" and cell.args == [row]):
                joined = True
                continue
            if not isinstance(cell, ast.Subscript) or cell.value is not row:
                return
            use = self.parents[cell]
            if (isinstance(use, ast.Compare) and use.left is cell and len(use.ops) == 1
                    and isinstance(use.ops[0], (ast.Eq, ast.NotEq)) and integer_value(use.comparators[0]) == -1):
                tests.append(use.comparators[0])
            elif isinstance(use, ast.Assign) and use.targets == [cell]:
                if isinstance(use.value, ast.Constant) and isinstance(use.value.value, str) and use.value.value:
                    written = True
                elif not isinstance(use.value, ast.Name):
                    return
            else:
                return
        if joined and written and tests:
            for value in [sentinel, *tests]:
                self.replace(value, '""')
            self.warn(sentinel, "文字列の二次元リストで未設定を表す -1 を空文字列に変更しました")

    def convert_dict_get(self, nodes, list_maps):
        for call in nodes:
            if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == "get"
                    and isinstance(call.func.value, ast.Name) and call.func.value.id in list_maps
                    and len(call.args) == 2 and isinstance(call.args[1], ast.Tuple) and not call.args[1].elts):
                self.replace(call.args[1], "[]")

    def prepare_empty_lists(self, nodes, counts, assignments):
        if self.bindings["int"] or self.bindings["list"] or self.bindings["map"]:
            return
        int_lists = {name for name, value in assignments.items() if counts[name] == 1
                     and called(value, "list") and value.args and called(value.args[0], "map")
                     and value.args[0].args and named(value.args[0].args[0], "int")}
        def int_item(value):
            return (isinstance(value, ast.Subscript) and isinstance(value.value, ast.Name)
                    and value.value.id in int_lists and not isinstance(value.slice, ast.Slice))

        def added_integer(value):
            if int_item(value) or integer_value(value) is not None:
                return True
            # Elements taken from buckets populated with range indices.
            if not isinstance(value, ast.Name) or counts[value.id] != 1 or self.bindings["range"]:
                return False
            for loop in nodes:
                if (not isinstance(loop, ast.For) or not named(loop.target, value.id)
                        or not isinstance(loop.iter, ast.Subscript) or not isinstance(loop.iter.value, ast.Name)):
                    continue
                buckets = loop.iter.value.id
                init = assignments.get(buckets)
                if not (counts[buckets] == 1 and isinstance(init, ast.ListComp)
                        and isinstance(init.elt, ast.List) and not init.elt.elts):
                    continue
                for add in nodes:
                    if (isinstance(add, ast.Call) and isinstance(add.func, ast.Attribute)
                            and add.func.attr == "append" and isinstance(add.func.value, ast.Subscript)
                            and named(add.func.value.value, buckets) and len(add.args) == 1):
                        parent = self.parents.get(self.parents[add])
                        if (isinstance(parent, ast.For) and called(parent.iter, "range")
                                and isinstance(parent.target, ast.Name) and named(add.args[0], parent.target.id)):
                            return True
            return False

        for name, call in assignments.items():
            if (counts[name] != 1 or not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name)
                    or call.keywords or call.func.id not in self.constructors):
                continue
            init = self.constructors[call.func.id]
            if len(init.args.args) != 2:
                continue
            if not call.args and init.args.defaults and isinstance(init.args.defaults[0], ast.List):
                writes = [n.args[-1] for n in nodes if isinstance(n, ast.Call) and n.args
                          and isinstance(n.func, ast.Attribute) and named(n.func.value, name)
                          and n.func.attr in {"append", "insert"}]
                adds = [n.args[0] for n in nodes if isinstance(n, ast.Call) and len(n.args) == 1
                        and isinstance(n.func, ast.Attribute) and named(n.func.value, name) and n.func.attr == "add"]
                if (not init.args.defaults[0].elts and (writes or adds) and all(map(int_item, writes))
                        and (not adds or added_integer(adds[0]) and init.args.args[1].annotation in self.skip)):
                    self.replace(call, f"{call.func.id}(list[int]())")
                    self.warn(call, "追加する値から空リストの要素型を int と推定しました")
            elif len(call.args) == 1 and isinstance(call.args[0], ast.List) and not call.args[0].elts:
                fields = {t.attr for stmt in init.body if isinstance(stmt, ast.Assign)
                          and named(stmt.value, init.args.args[1].arg) for t in stmt.targets
                          if isinstance(t, ast.Attribute) and named(t.value, init.args.args[0].arg)}
                if any(isinstance(n, ast.Assign) and isinstance(n.value, ast.ListComp) and int_item(n.value.elt)
                       and any(isinstance(t, ast.Attribute) and named(t.value, name) and t.attr in fields
                               for t in n.targets) for n in nodes):
                    self.replace(call.args[0], "list[int]()")
                    self.warn(call, "属性への代入から空リストの要素型を int と推定しました")

    def row_width(self, rows, nodes):
        name = assignment_name(self.parents[rows])
        if not name:
            return
        widths = set(self.row_widths(nodes, name))
        if self.bindings[name] == 1 and self.parents[self.parents[rows]] is self.tree:
            for ref in self.uses_of(name):
                sub = self.parents[ref]
                stmt = self.parents.get(sub)
                if (isinstance(sub, ast.Subscript) and sub.value is ref and not isinstance(sub.slice, ast.Slice)
                        and isinstance(stmt, ast.Assign) and stmt.value is sub and len(stmt.targets) == 1
                        and isinstance(stmt.targets[0], ast.Tuple)
                        and not any(isinstance(t, ast.Starred) for t in stmt.targets[0].elts)):
                    widths.add(len(stmt.targets[0].elts))
        for use in nodes:
            if not isinstance(use, ast.Call) or not isinstance(use.func, ast.Name):
                continue
            function = self.constructors.get(use.func.id) or self.functions.get(use.func.id)
            if not function:
                continue
            params = function.args.posonlyargs + function.args.args
            if function.name == "__init__":
                params = params[1:]
            for arg, param in zip(use.args, params):
                if not named(arg, name):
                    continue
                widths.update(self.row_widths(function_body_nodes(function.body), param.arg))
                if function.name == "__init__" and isinstance(rows, ast.ListComp):
                    widths.update(len(a.elts) for a in use.args if isinstance(a, ast.Tuple))
        if len(widths) == 1:
            return widths.pop()

    def convert_fixed_tuple(self, call, nodes, assignments):
        value = call.args[0]
        parent = self.parents[call]
        if isinstance(parent, ast.ListComp) and parent.elt is call and self.is_iterator(value):
            self.convert_tuple(call, value, self.row_width(parent, nodes))
            return
        widths = set()
        if self.is_iterator(value) and assignment_name(parent):
            for test in nodes:
                if (isinstance(test, ast.Compare) and named(test.left, assignment_name(parent))
                        and isinstance(test.ops[0], (ast.Eq, ast.NotEq)) and isinstance(test.comparators[0], ast.Tuple)):
                    widths.add(len(test.comparators[0].elts))
        elif (isinstance(value, ast.Name) and isinstance(parent, ast.Call)
              and isinstance(parent.func, ast.Attribute) and isinstance(parent.func.value, ast.Name)
              and any(isinstance(n, ast.Starred) and isinstance(n.ctx, ast.Store)
                      and named(n.value, value.id) for n in nodes)):
            constructor = assignments.get(parent.func.value.id)
            if (isinstance(constructor, ast.Call) and isinstance(constructor.func, ast.Name)
                    and constructor.func.id in self.constructors):
                widths.update(len(a.elts) for a in constructor.args if isinstance(a, ast.Tuple))
        if len(widths) == 1:
            self.convert_tuple(call, value, widths.pop())

    def convert_tuple(self, expression, value, width):
        if width is None or not 1 <= width <= 32:
            return
        self.warn(expression, f"利用箇所から {width} 要素のタプルと推定しました。入力時に長さを検査します")
        if self.convert_integer_input(expression, value, width):
            self.skip.add(expression)
            return
        if width not in self.tuple_helpers:
            self.tuple_helpers[width] = self.fresh_name(f"tuple_{width}")
            self.shim("unpack")
        helper = self.tuple_helpers[width]
        if expression is value:
            self.wrap(expression, f"{helper}(")
        else:
            self.source.edit(*self.source.span(expression.func), helper)

    @staticmethod
    def row_widths(nodes, name):
        for loop in nodes:
            if not isinstance(loop, (ast.For, ast.comprehension)):
                continue
            target = loop.target
            rows = loop.iter
            if (called(rows, "enumerate") and rows.args and isinstance(target, ast.Tuple)
                    and len(target.elts) == 2):
                rows, target = rows.args[0], target.elts[1]
            if (named(rows, name) and isinstance(target, ast.Tuple)
                    and not any(isinstance(item, ast.Starred) for item in target.elts)):
                yield len(target.elts)

    def normalize_constructor_receiver(self, method):
        parameters = method.args.posonlyargs + method.args.args
        if not parameters or parameters[0].arg == "self" or method.decorator_list:
            return
        receiver = parameters[0]
        nodes = [node for statement in method.body for node in ast.walk(statement)]
        local = binding_counts(nodes)
        if (local[receiver.arg] or local["self"] or binding_counts(ast.walk(method.args))["self"]
                or any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda,
                                         ast.JoinedStr, ast.Global, ast.Nonlocal))
                       or isinstance(node, ast.Name) and node.id == "self" for node in nodes)):
            return
        uses = {node for node in nodes if isinstance(node, ast.Name) and node.id == receiver.arg}
        if not any(isinstance(self.parents[use], ast.Attribute)
                   and isinstance(self.parents[use].ctx, ast.Store) for use in uses):
            return
        if any(isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
               and call.func.attr == "__init__"
               and any(option.arg in {receiver.arg, None} for option in call.keywords)
               for call in self.parents):
            return
        start, end = self.source.span(receiver)
        spelling = receiver.arg.encode("utf-8")
        if self.source.data[start:end].partition(b":")[0].rstrip() != spelling:
            return
        self.source.edit(start, start + len(spelling), "self")
        for use in uses:
            self.source.edit(*self.source.span(use), "self")
        self.warn(receiver, "Codon がインスタンス属性の型を推論できるよう、__init__ の第1引数を self に変更しました")
        return True

    def visit_ClassDef(self, node):
        if not (node.decorator_list or node.keywords or DYNAMIC_LOOKUP & self.loaded_names):
            for stmt in node.body:
                name = assignment_name(stmt)
                if (name and isinstance(stmt.value, ast.Name)
                        and (self.safe_path(stmt.value) in {"operator.lt", "operator.gt"}
                             or stmt.value.id in {"min", "max"} and not self.bindings[stmt.value.id])):
                    space = self.source.indentation(stmt)
                    self.replace(stmt, f"@staticmethod\n{space}def {name}(*args): return {stmt.value.id}(*args)")
        if not (node.decorator_list or node.bases or node.keywords or DYNAMIC_LOOKUP & self.loaded_names):
            for method in node.body:
                if isinstance(method, ast.FunctionDef) and method.name == "__init__":
                    self.collect_constructor_moduli(node, method)
                    self.specialize_tuple_keys(node, method)
                    if self.normalize_constructor_receiver(method) or method.args.args and method.args.args[0].arg == "self":
                        self.prepare_fields(node, method)
        self.generic_visit(node)

    def specialize_tuple_keys(self, cls, init):
        # A tuple prefix of variable width has no single Codon type. Fold the
        # single-key branch only if every construction uses the literal 1.
        if self.bindings[cls.name] != 1 or len(init.args.args) < 2 or init.decorator_list:
            return
        uses = [self.parents[ref] for ref in self.uses_of(cls.name)]
        if not uses or not all(called(c, cls.name) and c.args and integer_value(c.args[0]) == 1 for c in uses):
            return
        receiver, width = init.args.args[:2]
        if binding_counts(function_body_nodes(init.body))[width.arg]:
            return
        fields = {t.attr for stmt in init.body if isinstance(stmt, ast.Assign) and named(stmt.value, width.arg)
                  for t in stmt.targets if isinstance(t, ast.Attribute) and named(t.value, receiver.arg)}
        fields = {field for field in fields if sum(isinstance(n, ast.Attribute) and n.attr == field
                  and isinstance(n.ctx, (ast.Store, ast.Del)) for n in self.parents) == 1}
        for method in cls.body:
            if not isinstance(method, ast.FunctionDef) or not method.args.args:
                continue
            for expr in function_body_nodes(method.body):
                if not (isinstance(expr, ast.IfExp) and isinstance(expr.test, ast.Compare)
                        and len(expr.test.ops) == 1 and isinstance(expr.test.ops[0], ast.Eq)
                        and integer_value(expr.test.comparators[0]) == 1
                        and isinstance(expr.body, ast.Subscript) and isinstance(expr.body.value, ast.Name)
                        and integer_value(expr.body.slice) == 0 and isinstance(expr.orelse, ast.Subscript)
                        and named(expr.orelse.value, expr.body.value.id) and isinstance(expr.orelse.slice, ast.Slice)):
                    continue
                key = expr.test.left
                if (method is init and named(key, width.arg) or isinstance(key, ast.Attribute)
                        and key.attr in fields and named(key.value, method.args.args[0].arg)):
                    if self.replace(expr, self.source.segment(expr.body)):
                        self.skip.add(expr)
                        self.warn(expr, "コンストラクタの引数が常に 1 のため、タプルの先頭要素を使います")

    def prepare_fields(self, cls, init):
        # In Codon a field declaration in the class body disables inference from __init__.
        if not init.args.args or init.decorator_list:
            return
        receiver = init.args.args[0].arg
        first = init.body[1] if ast.get_docstring(init) is not None and len(init.body) > 1 else init.body[0]
        indent = self.source.indentation(first)
        if not indent or indent.strip():
            return
        self.prepare_recursive_maps(cls, init, receiver)
        fields = {t.attr for stmt in init.body if isinstance(stmt, ast.Assign)
                  for t in stmt.targets if isinstance(t, ast.Attribute) and named(t.value, receiver)}
        initializers = []
        for stmt in cls.body:
            name = assignment_name(stmt)
            if not name or any(isinstance(ref, ast.Attribute) and ref.attr == name and named(ref.value, cls.name)
                               for ref in self.parents):
                continue
            value = stmt.value
            if name == "__slots__" and isinstance(value, (ast.List, ast.Tuple)):
                if not all(isinstance(item, ast.Constant) and isinstance(item.value, str) for item in value.elts):
                    continue
            elif name in fields and (isinstance(value, ast.Constant) or isinstance(value, ast.List) and not value.elts):
                pass
            elif isinstance(value, ast.Constant) and type(value.value) in (int, bool, float, str):
                if not any(isinstance(n, ast.Attribute) and n.attr == name for n in ast.walk(cls)):
                    continue
                initializers.append(f"self.{name} = {self.source.segment(value)}")
            else:
                continue
            if self.replace(stmt, "pass"):
                self.warn(stmt, f"{cls.name} の {name} をインスタンス属性の型推論に合わせて変換しました")
        if initializers:
            start = self.source.span(first)[0]
            self.source.edit(start, start, "".join(f"{line}\n{indent}" for line in initializers))

    def prepare_recursive_maps(self, cls, init, receiver):
        # A recursive default factory cannot rely on inference of the very
        # class being constructed. Declare every field or leave the class alone.
        if (len(cls.body) != 1 or len(init.args.args) != 1 or self.bindings[cls.name] != 1
                or any(self.bindings[n] for n in ("int", "list", "Function", "TypeWrap", "*"))):
            return
        fields = []
        recursive = False
        for stmt in init.body:
            if not (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
                    and isinstance(stmt.targets[0], ast.Attribute) and named(stmt.targets[0].value, receiver)
                    and isinstance(stmt.value, ast.Call) and len(stmt.value.args) == 1 and not stmt.value.keywords
                    and self.safe_path(stmt.value.func) == "collections.defaultdict"):
                return
            attr = stmt.targets[0].attr
            factory = stmt.value.args[0]
            accesses = [n for n in self.parents if isinstance(n, ast.Subscript)
                        and isinstance(n.value, ast.Attribute) and n.value.attr == attr
                        and isinstance(n.slice, ast.Name) and n.slice.id in self.input_integers]
            if not accesses:
                return
            if named(factory, cls.name):
                recursive = True
                value = cls.name
                kind = f"Function[[], {value}]"
                replacement = f"{kind}(lambda: {value}())"
            elif named(factory, "list"):
                indices = {n.target.id for n in self.parents if isinstance(n, ast.For)
                           and isinstance(n.target, ast.Name) and called(n.iter, "range")}
                if not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                           and n.func.attr == "append" and n.func.value in accesses and len(n.args) == 1
                           and isinstance(n.args[0], ast.Name) and n.args[0].id in indices for n in self.parents):
                    return
                value = replacement = "list[int]"
                kind = "TypeWrap[list[int]]"
            else:
                return
            mapping = self.source.segment(stmt.value.func)
            fields.append((f"{attr}: {mapping}[int, {value}, {kind}]", factory, replacement))
        if recursive:
            start = self.source.span(init)[0]
            indent = self.source.indentation(init)
            for declaration, factory, replacement in fields:
                self.source.edit(start, start, declaration + "\n" + indent)
                self.replace(factory, replacement)
            self.warn(init, "再帰的な defaultdict の型を入力値と追加する要素から推定しました")

    def visit_Raise(self, node):
        if (isinstance(node.exc, ast.Name) and node.exc.id in {"IndexError", "ValueError", "KeyError",
                "RuntimeError", "AssertionError", "StopIteration"} and not self.bindings[node.exc.id]):
            self.replace(node.exc, node.exc.id + "()")
        self.generic_visit(node)

    def visit_Global(self, node):
        # Python can create an unread global on first assignment. Codon
        # requires a module binding even when the value is never read.
        if (len(node.names) == 1 and node.names[0] not in self.loaded_names
                and not DYNAMIC_LOOKUP & self.loaded_names and not self.bindings["__all__"]
                and not binding_counts(function_body_nodes(self.tree.body))[node.names[0]]):
            self.replace(node, "pass")
            self.warn(node, "参照されない変数の global 宣言を取り除きました")

    def visit_While(self, node):
        if isinstance(node.test, ast.Name) and self.bindings[node.test.id] == 1 and not self.bindings["len"]:
            for stmt in self.parents:
                if assignment_name(stmt) != node.test.id or not isinstance(stmt.value, ast.Call):
                    continue
                func = stmt.value.func
                if isinstance(func, ast.Name) and func.id in self.constructors:
                    cls = self.parents[self.constructors[func.id]]
                    methods = {method.name for method in cls.body if isinstance(method, ast.FunctionDef)}
                    if not cls.bases and "__len__" in methods and "__bool__" not in methods:
                        self.wrap(node.test, "len(")
        self.generic_visit(node)

    def visit_Expr(self, node):
        if self.removable_warning(node):
            self.replace(node, "pass")
            self.note_setting(node, "warnings.warn")
            return
        self.generic_visit(node)

    def drop_unused_defaultdict(self, node):
        if self.parents[node] is not self.tree or len(node.targets) != 1:
            return False
        target, = node.targets
        value = node.value
        if (not isinstance(target, ast.Name) or self.bindings[target.id] != 1
                or not isinstance(value, ast.Call) or self.safe_path(value.func) != "collections.defaultdict"
                or len(value.args) != 1 or value.keywords):
            return False
        factory, = value.args
        if (not isinstance(factory, ast.Name) or factory.id != "list" or self.bindings["list"]
                or self.bindings["__all__"]):
            return False
        if target.id in self.loaded_names or DYNAMIC_LOOKUP & self.loaded_names:
            return False
        if self.replace(node, "pass"):
            self.warn(node, f"未使用の {target.id} = defaultdict(list) を取り除きました")
            return True
        return False

    def is_iterator(self, node):
        if isinstance(node, ast.GeneratorExp):
            return True
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name) or self.bindings["*"]:
            return False
        name = node.func.id
        return name in self.iterator_functions or (name in ITERATOR_BUILTINS and not self.bindings[name])

    def no_arg_return(self, call):
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.args or call.keywords:
            return None
        function = self.functions.get(call.func.id)
        if function:
            args = function.args
            if not (args.posonlyargs or args.args or args.kwonlyargs or args.vararg or args.kwarg):
                return single_return_expression(function)

    def integer_input_line(self, read, *, split=True):
        line = self.no_arg_return(read) or read
        suffix = ""
        if (isinstance(line, ast.Call) and isinstance(line.func, ast.Attribute)
                and line.func.attr in {"strip", "rstrip"} and not line.args and not line.keywords):
            # split() ignores whitespace. A direct int() may quote the text in an error.
            if not split:
                suffix = f".{line.func.attr}()"
            line = line.func.value
        if not isinstance(line, ast.Call) or line.args or line.keywords:
            return None
        if split and called(line, "input") and not self.bindings["input"]:
            return "input()"
        reader = self.reader_aliases.get(line.func, line.func)
        # File._iter yields a view of the getline buffer. Only an immediate
        # parse is safe because the next read can overwrite that buffer.
        if (isinstance(reader, ast.Attribute) and reader.attr == "readline"
                and self.safe_path(reader) in READERS and not self.bindings["next"]):
            return f'next({self.reader_stream(reader)}._iter(), ""){suffix}'

    def convert_integer_input(self, expression, mapped, count=-1, *, mode="list"):
        # Only fuse eager reads. Standalone map objects must keep their lazy evaluation.
        indirect = self.no_arg_return(mapped)
        if indirect is not None:
            mapped = indirect
        if (not called(mapped, "map") or len(mapped.args) != 2 or mapped.keywords
                or not named(mapped.args[0], "int")
                or any(self.bindings[name] for name in ("int", "map", "list", "*"))):
            return False
        split = mapped.args[1]
        if (not isinstance(split, ast.Call) or split.args or split.keywords
                or not isinstance(split.func, ast.Attribute) or split.func.attr != "split"):
            return False
        read = split.func.value
        if not isinstance(read, ast.Call):
            return False
        start, end = self.source.span(expression)
        options = f", {count}" if count >= 0 else ""
        if mode != "list":
            options += f', mode="{mode}"'
        if not self.source.comments_in(start, end):
            line = self.integer_input_line(read)
            if line is not None:
                self.source.edit(start, end, f"{self.shim('input_ints')}({line}{options})")
                return True
        # Keep sized reads and prompts at their original site, including any
        # arguments whose names would resolve differently inside a helper.
        if indirect is not None:
            return False
        reader = self.reader_aliases.get(read.func, read.func)
        if not (self.safe_path(reader) in READERS or called(read, "input") and not self.bindings["input"]):
            return False
        read_start, read_end = self.source.span(read)
        if self.source.comments_in(start, read_start) or self.source.comments_in(read_end, end):
            return False
        self.source.edit(start, read_start, f"{self.shim('input_ints')}(")
        self.source.edit(read_end, end, f"{options})")
        self.visit(read)
        return True

    def visit_Assign(self, node):
        if self.drop_unused_defaultdict(node):
            return
        value = node.value
        if node.targets[0] in self.byte_buffers:
            args = self.clear_slice_args(node)
            if args:
                start, end = self.source.span(node)
                size = value.args[0]
                left, right = self.source.span(size)
                self.source.edit(start, left, f"{self.shim('clear_slice')}(")
                self.source.edit(right, end, f", {args})")
                self.visit(size)
                return
        if (len(node.targets) == 1 and isinstance(node.targets[0], (ast.List, ast.Tuple))
                and self.is_iterator(value)):
            items = node.targets[0].elts
            starred = any(isinstance(item, ast.Starred) for item in items)
            if self.convert_integer_input(value, value, -1 if starred else len(items)):
                self.visit(node.targets[0])
                return
            if starred:
                if not self.bindings["list"]:
                    self.wrap(value, "list(")
            else:
                self.wrap(value, f"{self.shim('unpack')}(", f", {len(items)})")
        self.generic_visit(node)

    def visit_ListComp(self, node):
        gen = node.generators[0]
        if (len(node.generators) == 1 and not gen.ifs and not gen.is_async
                and isinstance(gen.target, ast.Name) and called(gen.iter, "range")
                and not any(self.bindings[n] for n in ("range", "list", "Array", "len", "type", "*"))
                and not self.source.comments_in(*self.source.span(node))):
            start, end = self.source.span(node)
            left, right = self.source.span(gen.iter)
            if named(node.elt, gen.target.id):
                self.source.edit(start, left, f"{self.shim('range_list')}(")
                self.source.edit(right, end, ")")
                self.visit(gen.iter)
                return
            if isinstance(node.elt, ast.Constant) and type(node.elt.value) in (int, bool, float):
                item = self.source.segment(node.elt)
                self.source.edit(start, left, f"{self.shim('repeat')}({item}, len(")
                self.source.edit(right, end, "))")
                self.visit(node.elt)
                self.visit(gen.iter)
                return
        self.generic_visit(node)

    def visit_If(self, node):
        # An ASCII string can be indexed directly for comparisons. Use integer
        # codes when the next branch dispatches to an algorithm for byte input.
        if (len(node.body) == 1 and not node.orelse and isinstance(node.test, ast.BoolOp)
                and isinstance(node.test.op, ast.And) and len(node.test.values) == 2
                and not any(self.bindings[n] for n in ("str", "isinstance", "bytes", "bytearray", "ord", "map", "list", "*"))):
            name = assignment_name(node.body[0])
            guard, condition = node.test.values
            if (name and called(guard, "isinstance") and len(guard.args) == 2 and named(guard.args[0], name)
                    and named(guard.args[1], "str")):
                self.convert_encoding(node, name, condition)
        self.generic_visit(node)

    def convert_encoding(self, node, name, condition):
        assignment = node.body[0]
        call = assignment.value
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and named(call.func.value, name)
                and call.func.attr == "encode" and not call.keywords
                and (not call.args or len(call.args) == 1 and isinstance(call.args[0], ast.Constant)
                     and call.args[0].value in ("latin1", "ascii", "utf-8"))):
            return
        fn = self.parents[node]
        if not isinstance(fn, ast.FunctionDef) or node not in fn.body:
            return
        after = fn.body[fn.body.index(node) + 1:]
        if not after:
            return
        following = after[0]
        if (isinstance(following, ast.If) and called(following.test, "isinstance")
                and len(following.test.args) == 2 and named(following.test.args[0], name)
                and isinstance(following.test.args[1], ast.Tuple)
                and {ast.unparse(t) for t in following.test.args[1].elts} == {"bytes", "bytearray"}
                and not following.orelse and len(following.body) == 1 and isinstance(following.body[0], ast.Return)):
            result = following.body[0].value
            if (isinstance(result, ast.Call) and isinstance(result.func, ast.Name) and not result.keywords
                    and result.args and named(result.args[0], name)
                    and all(isinstance(arg, ast.Constant) for arg in result.args[1:])
                    and not self.source.comments_in(*self.source.span(following))
                    and not self.source.comments_in(*self.source.span(assignment))):
                args = [f"list(map(ord, {name}))"] + [self.source.segment(a) for a in result.args[1:]]
                self.replace(assignment, f"return {result.func.id}({', '.join(args)})")
                self.replace(following, "pass")
                self.skip.update((assignment, following))
                self.warn(node, "バイト列用の分岐に ASCII 文字コードのリストを渡します")
        elif (isinstance(condition, ast.Call) and isinstance(condition.func, ast.Attribute)
              and condition.func.attr == "isascii" and named(condition.func.value, name)
              and all(isinstance(self.parents[n], ast.Subscript) and isinstance(self.parents[self.parents[n]], ast.Compare)
                      for n in function_body_nodes(after) if named(n, name))):
            if self.replace(assignment, "pass"):
                self.skip.add(assignment)

    def reader_stream(self, node):
        receiver = node.value
        if isinstance(receiver, ast.Attribute) and self.safe_path(receiver) == BINARY_STDIN:
            self.warn(node, BUFFER_WARNING)
            receiver = receiver.value
        if self.stdin_alias and self.path(receiver) == STDIN:
            return self.stdin_alias
        return self.source.segment(receiver)

    def visit_Attribute(self, node):
        path = self.safe_path(node)
        if self.stdin_alias and path == STDIN and self.replace(node, self.stdin_alias):
            return
        if node.attr in INT_METHODS and isinstance(node.ctx, ast.Load):
            self.int_methods.add(node.attr)
        if path in MEMOIZATION_WARNINGS:
            self.warn(node, MEMOIZATION_WARNINGS[path])
        if isinstance(node.ctx, ast.Load):
            if path in MEMBERS:
                if self.replace(node, self.shim(MEMBERS[path])):
                    self.note_setting(node, path)
                    return
            if path in READERS:
                helper = self.shim(node.attr)
                replacement = f"(lambda size=-1: {helper}({self.reader_stream(node)}, size))"
                if self.replace(node, replacement):
                    return
            if path == BINARY_STDIN:
                if self.replace(node, f"({self.source.segment(node.value)})"):
                    self.warn(node, BUFFER_WARNING)
                    return
        self.generic_visit(node)

    def convert_join(self, node):
        separator = node.func.value
        if (not isinstance(separator, ast.Constant) or not isinstance(separator.value, str)
                or len(node.args) != 1 or node.keywords
                or any(self.bindings[name] for name in ("map", "str", "*"))):
            return False
        mapped = node.args[0]
        if (not called(mapped, "map") or len(mapped.args) != 2 or mapped.keywords
                or not named(mapped.args[0], "str") or isinstance(mapped.args[1], ast.Starred)):
            return False
        values = mapped.args[1]
        start, end = self.source.span(node)
        left, right = self.source.span(values)
        if self.source.comments_in(start, left) or self.source.comments_in(right, end):
            return False
        self.source.edit(start, left, f"{self.shim('join_values')}({self.source.segment(separator)}, ")
        self.source.edit(right, end, ")")
        self.visit(values)
        return True

    def widen_bit_argument(self, node):
        # Only widen a power of two passed to a bit-scanning parameter.
        # Adapt the masks to the parameter type so ordinary calls still work.
        if (self.bindings["Int"] or self.bindings["type"] or self.bindings["*"]
                or integer_value(node.args[0]) != 2 or integer_value(node.args[1]) not in range(63, 127)):
            return
        call = self.parents[node]
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                and call.func.id in self.functions and node in call.args):
            return
        fn = self.functions[call.func.id]
        params = fn.args.posonlyargs + fn.args.args
        pos = call.args.index(node)
        if pos >= len(params) or params[pos].annotation:
            return
        name = params[pos].arg
        masks = []
        for ref in ast.walk(fn):
            if not named(ref, name):
                continue
            parent = self.parents[ref]
            if isinstance(parent, ast.While) and parent.test is ref:
                continue
            if isinstance(parent, ast.BinOp) and isinstance(parent.op, ast.BitAnd) and parent.left is ref:
                mask = parent.right
            elif (isinstance(parent, ast.AugAssign) and isinstance(parent.op, ast.RShift)
                  and parent.target is ref):
                mask = parent.value
            else:
                return
            if integer_value(mask) != 1:
                return
            masks.append(mask)
        if masks and self.replace(node, f"(Int[128](1) << Int[128]({integer_value(node.args[1])}))"):
            for mask in masks:
                if mask not in self.skip and self.replace(mask, f"type({name})(1)"):
                    self.skip.add(mask)
            self.warn(node, "ビット走査の引数を 128 ビットに拡張しました")

    def visit_Call(self, node):
        func = node.func
        if (isinstance(func, ast.Name) and func.id in {"min", "max"} and not self.bindings[func.id]
                and len(node.args) == 1 and not node.keywords
                and self.convert_integer_input(node.args[0], node.args[0])):
            return
        if (named(func, "list") and len(node.args) == 1 and not node.keywords
                and called(node.args[0], "range")
                and not any(self.bindings[n] for n in ("list", "range", "Array", "*"))):
            self.source.edit(*self.source.span(func), self.shim("range_list"))
        if named(func, "sum"):
            replacement = self.sum_slice(node)
            if replacement:
                self.replace(node, replacement)
                return
        if (named(func, "int") and not self.bindings["int"] and not self.bindings["*"]
                and len(node.args) == 1 and not node.keywords and isinstance(node.args[0], ast.Call)
                and not self.source.comments_in(*self.source.span(node.args[0]))):
            line = self.integer_input_line(node.args[0], split=False)
            if line is not None:
                self.source.edit(*self.source.span(node.args[0]), line)
                return
        if isinstance(func, ast.Attribute) and func.attr == "join" and self.convert_join(node):
            return
        if (named(func, "tuple") and len(node.args) == 1 and not node.keywords
                and not any(self.bindings[n] for n in ("tuple", "list", "dict", "*"))):
            keys = node.args[0]
            if (isinstance(keys, ast.Call) and isinstance(keys.func, ast.Attribute)
                    and named(keys.func.value, "dict") and keys.func.attr == "fromkeys"
                    and len(keys.args) == 1 and not keys.keywords and not isinstance(keys.args[0], ast.Starred)):
                self.replace(func, "list")
                self.wrap(keys.args[0], "(", "), None")
                self.warn(node, "dict.fromkeys のキーを可変長のリストで受け取ります")
        if (isinstance(func, ast.Name) and func.id in {"list", "sum", "set", "sorted"}
                and not self.bindings[func.id] and len(node.args) == 1):
            mode = func.id
            if node.keywords:
                option = node.keywords[0]
                if (mode != "sorted" or len(node.keywords) != 1 or option.arg != "reverse"
                        or not isinstance(option.value, ast.Constant) or type(option.value.value) is not bool):
                    self.generic_visit(node)
                    return
                if option.value.value:
                    mode = "reversed"
            if self.convert_integer_input(node, node.args[0], mode=mode):
                return
        if (isinstance(func, ast.Name) and func.id in {"exit", "quit"}
                and not self.bindings[func.id] and not self.bindings["*"]):
            self.source.edit(*self.source.span(func), self.shim("exit"))
        if (isinstance(func, ast.Name) and func.id == "print" and not self.bindings["print"]
                and not self.bindings["*"] and len(node.args) == 1 and isinstance(node.args[0], ast.Starred)
                and all(option.arg in {"sep", "end", "file", "flush"} for option in node.keywords)):
            start, end = self.source.span(func)
            star, _ = self.source.span(node.args[0])
            self.source.edit(start, end, self.shim("print_iterable"))
            self.source.edit(star, star + 1, f"{self.shim('join_values')}, ")
            values = node.args[0].value
            if not node.keywords and self.convert_integer_input(values, values):
                return
            if (isinstance(values, (ast.ListComp, ast.GeneratorExp)) and isinstance(values.elt, ast.IfExp)
                    and len(values.generators) == 1 and not self.bindings["str"] and not self.bindings["range"]):
                gen = values.generators[0]
                a, b = values.elt.body, values.elt.orelse
                if isinstance(a, ast.Constant):
                    a, b = b, a
                if (called(gen.iter, "range") and isinstance(gen.target, ast.Name) and named(a, gen.target.id)
                        and isinstance(b, ast.Constant) and isinstance(b.value, str)):
                    self.wrap(a, "str(")
        if (isinstance(func, ast.Attribute) and func.attr == "decode"
                and self.from_binary_read(func.value) and not node.keywords
                and (not node.args or (len(node.args) == 1 and isinstance(node.args[0], ast.Constant)
                                      and node.args[0].value in ("utf-8", "utf8", "UTF-8")))):
            start = self.source.span(func.value)[1]
            _, end = self.source.span(node)
            if not self.source.comments_in(start, end) and b"\\" not in self.source.data[start:end]:
                dot = self.source.data.index(b".", start, self.source.span(func)[1])
                self.source.edit(dot, end, "")
        if isinstance(func, ast.Name) and func.id in {"pow", "bytes", "bytearray"} and not self.bindings[func.id]:
            if named(func, "pow"):
                self.convert_pow(node)
            elif not self.convert_bytes(node):
                self.warn(node, f"{func.id} は手動で Codon の表現に置き換えてください")
        self.generic_visit(node)

    def convert_pow(self, node):
        args = dict(zip(("base", "exp", "mod"), node.args))
        args.update((kw.arg, kw.value) for kw in node.keywords)
        exponent = integer_value(args.get("exp"))
        negative = exponent is not None and exponent < 0
        if (self.bindings["*"] or any(isinstance(arg, ast.Starred) for arg in node.args)
                or not args.keys() <= {"base", "exp", "mod"}):
            if negative:
                raise SyntaxError("負指数の pow を安全に変換できません。引数と import を明示してください",
                                  (None, node.lineno, None, self.source.lines[node.lineno - 1]))
            return
        if len(node.args) == 2 and not node.keywords and not negative:
            self.widen_bit_argument(node)
        if args.keys() == {"base", "exp"} and negative:
            self.source.edit(*self.source.span(node.func), self.shim("negative_pow"))
        elif args.keys() == {"base", "exp", "mod"} and (not node.keywords or negative):
            self.source.edit(*self.source.span(node.func), self.shim("mod_pow"))
            modulus = args["mod"]
            if isinstance(modulus, ast.Name) and modulus.id in self.input_integers:
                pos = self.source.span(modulus)[1]
                if self.source.data[pos:self.source.span(node)[1] - 1].strip() in (b"", b","):
                    self.source.edit(pos, pos, ", dynamic=True")

    def convert_bytes(self, node):
        if len(node.args) != 1 or node.keywords or self.bindings["*"]:
            return False
        arg = node.args[0]
        if called(node, "bytearray"):
            if isinstance(arg, ast.Constant) and isinstance(arg.value, bytes):
                flags = node in self.flag_buffers
                items = [bool(arg.value[0])] if flags else list(arg.value)
                if not self.replace(node, repr(items)):
                    return False
                self.skip.add(arg)
                if flags:
                    return True
            elif self.from_binary_read(arg) and not any(self.bindings[n] for n in ("list", "map", "ord")):
                self.source.edit(*self.source.span(node.func), "list")
                self.wrap(arg, "map(ord, ")
            else:
                return False
            self.warn(node, "bytearray を整数リストに変換しました。要素の範囲とメモリ使用量を確認してください")
            return True
        parent = self.parents[node]
        if (isinstance(parent, ast.Assign) and parent.value is node and len(parent.targets) == 1
                and parent.targets[0] in self.byte_buffers):
            self.source.edit(*self.source.span(node.func), self.shim("zeros"))
            return True
        return False

    def from_binary_read(self, node):
        while isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if self.safe_path(node.func) in BINARY_READERS:
                return True
            if node.func.attr not in {"strip", "lstrip", "rstrip"}:
                return False
            node = node.func.value
        return isinstance(node, ast.Call) and self.safe_path(node.func) in BINARY_READERS

    def check_integer(self, node):
        parent = self.parents.get(node)
        if isinstance(parent, ast.UnaryOp) and isinstance(parent.op, (ast.UAdd, ast.USub)):
            return
        value = integer_value(node)
        if value is not None and not INT_MIN <= value <= INT_MAX:
            self.warn(node, "整数が Codon の符号付き 64 ビットの範囲を超えます")

    def visit_Constant(self, node):
        self.check_integer(node)
        if isinstance(node.value, bytes):
            self.warn(node, "Codon 0.19.3 はバイト列リテラルを str として扱います")

    def visit_UnaryOp(self, node):
        self.check_integer(node)
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        if (isinstance(node.op, ast.Mod) and isinstance(node.target, ast.Name)
                and isinstance(node.value, ast.Name) and not self.bindings["divmod"] and not self.bindings["*"]):
            name = node.target.id
            self.replace(node, f"{name} = divmod({name}, {node.value.id})[1]")
            return
        self.generic_visit(node)

    def visit_BinOp(self, node):
        self.check_integer(node)
        if (isinstance(node.op, (ast.Add, ast.Sub)) and isinstance(node.left, ast.BinOp)
                and isinstance(node.left.op, ast.Div) and isinstance(node.right, ast.BinOp)
                and isinstance(node.right.op, ast.Mult) and isinstance(node.right.left, ast.Name)
                and node.right.left.id in self.input_integers and isinstance(node.right.right, ast.Name)
                and not self.bindings["float"] and not self.bindings["*"]):
            self.wrap(node.right.left, "float(")
            self.warn(node.right, "除算結果と加減する積をオーバーフロー対策のため float で計算します")
        if (isinstance(node.op, ast.Mult) and isinstance(node.left, ast.List)
                and len(node.left.elts) == 1 and self.repeat_list(node)):
            return
        if (isinstance(node.op, ast.Sub) and isinstance(node.left, ast.Compare)
                and isinstance(node.right, ast.Compare) and not self.bindings["int"] and not self.bindings["*"]):
            self.wrap(node.left, "int(")
            self.wrap(node.right, "int(")
        if isinstance(node.op, ast.Mod) and self.convert_modulo(node):
            return
        if (isinstance(self.parents[node], ast.Compare) and isinstance(node.op, ast.LShift)
                and integer_value(node.left) == 1 and integer_value(node.right) in range(63, 127)):
            parent = self.parents[node]
            if len(parent.ops) == 1 and parent.comparators[0] is node and isinstance(parent.left, ast.Name):
                self.wrap(parent.left, "Int[128](")
                self.replace(node, f"(Int[128](1) << Int[128]({integer_value(node.right)}))")
                return
        self.generic_visit(node)

    def repeat_list(self, node):
        item = node.left.elts[0]
        if not (isinstance(item, ast.Name) or integer_value(item) is not None
                or isinstance(item, ast.Constant) and type(item.value) in (bool, float)):
            return False
        if any(self.bindings[n] for n in ("list", "range", "Array", "type", "*")):
            return False
        start, end = self.source.span(node)
        left, right = self.source.span(node.right)
        if (self.source.comments_in(start, left) or self.source.comments_in(right, end)
                or any(start <= pos < left for pos, *_ in self.source.edits)):
            return False
        self.source.edit(start, left, f"{self.shim('repeat')}({self.source.segment(item)}, ")
        self.source.edit(right, end, ")")
        self.visit(item)
        self.visit(node.right)
        return True

    def slice_arguments(self, node):
        if (not isinstance(node, ast.Subscript) or not isinstance(node.value, ast.Name)
                or not isinstance(node.slice, ast.Slice) or self.bindings["slice"] or self.bindings["*"]):
            return None
        parts = (node.slice.lower, node.slice.upper, node.slice.step)
        if any(part is not None and not isinstance(part, ast.Name) and integer_value(part) is None
               for part in parts):
            return None
        args = ", ".join(self.source.segment(part) if part is not None else "None" for part in parts)
        return f"{node.value.id}, slice({args})"

    def sum_slice(self, node):
        if (not called(node, "sum") or len(node.args) != 1 or node.keywords or self.bindings["sum"]
                or node.args[0] not in self.list_slices
                or self.source.comments_in(*self.source.span(node))):
            return None
        args = self.slice_arguments(node.args[0])
        if args:
            return f"{self.shim('sum_slice')}({args})"

    def convert_modulo(self, node):
        # Widen products before reduction, including the multiply-add in rolling hashes.
        left, right = node.left, node.right
        if isinstance(right, ast.Name):
            modulus = right.id
        elif isinstance(right, ast.Attribute) and isinstance(right.value, ast.Name):
            modulus = right.attr
        else:
            return False
        square = (isinstance(left, ast.BinOp) and isinstance(left.op, ast.Mult)
                  and isinstance(left.left, ast.Name) and named(left.right, left.left.id)
                  and (left.left.id, modulus) in self.modular_powers)
        bound = self.local_moduli.get(right, self.moduli.get(modulus))
        if not square and bound is None:
            return False
        start, end = self.source.span(node)
        if self.source.comments_in(start, end) or any(start <= pos < end for pos, *_ in self.source.edits):
            return False
        # Even a small modulus can have a product of two unreduced sums.
        sums = (isinstance(left, ast.BinOp) and isinstance(left.op, ast.Mult)
                and called(left.left, "sum") and called(left.right, "sum") and not self.bindings["sum"]
                and all(len(call.args) == 1 and isinstance(call.args[0], ast.Subscript) and not call.keywords
                        for call in (left.left, left.right)))
        simple = all(isinstance(n, (ast.Name, ast.Load, ast.Attribute, ast.Subscript,
                                    ast.BinOp, ast.Add, ast.Sub, ast.Mult))
                     or isinstance(n, ast.Constant) and type(n.value) is int for n in ast.walk(left))
        if not square and not sums and bound <= 3037000499:
            if (simple and isinstance(right, ast.Attribute) and isinstance(left, ast.BinOp)
                    and not self.bindings["divmod"] and not self.bindings["*"]):
                return self.replace(node, f"{self.shim('field_mod')}({self.source.segment(left)}, "
                                          f"{self.source.segment(right)}, {bound})")
            if not self.bindings["divmod"] and (isinstance(left, ast.Name) or any(
                    isinstance(item, ast.Sub) for item in ast.walk(left))):
                return self.replace(node, f"divmod({self.source.segment(left)}, {self.source.segment(right)})[1]")
            return False
        if not sums and not simple:
            return False

        def widened(value):
            if isinstance(value, ast.BinOp):
                op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(value.op)]
                return f"({widened(value.left)} {op} {widened(value.right)})"
            return f"Int[128]({self.sum_slice(value) or self.source.segment(value)})"

        return self.replace(node, f"{self.shim('remainder')}({widened(left)}, {self.source.segment(right)})")

    def collect_constructor_moduli(self, cls, init):
        # Only override the global modulus for the parameter and fields initialized from it.
        params = init.args.posonlyargs + init.args.args
        for param, default in zip(reversed(params), reversed(init.args.defaults)):
            value = modulus_value(default)
            if param.arg.lower() != "mod" or value is None:
                continue
            fields = {t.attr for stmt in init.body if isinstance(stmt, ast.Assign) and named(stmt.value, param.arg)
                      for t in stmt.targets if isinstance(t, ast.Attribute) and named(t.value, params[0].arg)}
            for method in cls.body:
                if not isinstance(method, ast.FunctionDef) or not method.args.args:
                    continue
                for expr in function_body_nodes(method.body):
                    if (method is init and named(expr, param.arg) or isinstance(expr, ast.Attribute)
                            and expr.attr in fields and named(expr.value, method.args.args[0].arg)):
                        self.local_moduli[expr] = value

    def collect_moduli(self):
        self.moduli = {}
        self.local_moduli = {}
        self.modular_powers = set()
        self.input_integers = set()
        for node in self.parents:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.value, ast.Call):
                read = self.no_arg_return(node.value) or node.value
                target = node.targets[0]
                if called(read, "int") and len(read.args) == 1 and isinstance(read.args[0], ast.Call):
                    targets = [target]
                elif (called(read, "map") and len(read.args) == 2 and named(read.args[0], "int")
                      and isinstance(target, (ast.Tuple, ast.List))):
                    targets = target.elts
                else:
                    targets = ()
                self.input_integers.update(t.id for t in targets if isinstance(t, ast.Name) and self.bindings[t.id] == 1)
            name = assignment_name(node)
            if not name:
                continue
            value = node.value
            if (called(value, "pow") and not self.bindings["pow"] and len(value.args) == 3
                    and isinstance(value.args[2], ast.Name)):
                self.modular_powers.add((name, value.args[2].id))
            if name.lower() != "mod" or self.parents[node] is not self.tree:
                continue
            modulus = modulus_value(value)
            if modulus is not None:
                self.moduli[name] = modulus

    def prepare_class_aliases(self):
        # Two adjacent definitions can keep the first class alive under an alias.
        body = self.tree.body
        for first, alias, second in zip(body, body[1:], body[2:]):
            name = assignment_name(alias)
            if (not name or not isinstance(first, ast.ClassDef) or not isinstance(second, ast.ClassDef)
                    or first.name != second.name or not named(alias.value, first.name)
                    or first.decorator_list or self.bindings[name] != 1 or self.bindings[first.name] != 2
                    or any(ref.lineno < second.lineno and ref is not alias.value for ref in self.uses_of(first.name))):
                continue
            start = self.source.span(first)[0]
            match = re.match(rb"class\s+(\w+)", self.source.data[start:])
            if match and match[1].decode() == first.name and self.replace(alias, "pass"):
                self.source.edit(start + match.start(1), start + match.end(1), name)
                self.warn(first, f"再定義前のクラス {first.name} を別名 {name} で定義しました")

    def convert(self):
        self.functions = {node.name: node for node in self.plain_functions}
        self.float_output = (not any(self.bindings[n] for n in ("float", "int", "str", "abs", "C", "range"))
                             and any(isinstance(n, ast.Div) or called(n, "float") for n in self.parents))
        self.collect_paths()
        self.erase_generic_class()
        self.collect_moduli()
        self.prepare_class_aliases()
        self.math_imported = False
        self.math_imports = sum(alias.name == "math" and not alias.asname
                                for n in self.tree.body if isinstance(n, ast.Import) for alias in n.names)
        self.constructors = {cls.name: method for cls in self.tree.body if isinstance(cls, ast.ClassDef)
                             for method in cls.body if isinstance(method, ast.FunctionDef) and method.name == "__init__"}
        self.generators = {n.name for n in self.parents if isinstance(n, ast.FunctionDef)
                           and self.bindings[n.name] == 1 and not n.decorator_list
                           and any(isinstance(item, (ast.Yield, ast.YieldFrom)) for item in function_body_nodes(n.body))}
        for function in self.plain_functions:
            if self.is_iterator(single_return_expression(function)):
                self.iterator_functions.add(function.name)
        self.prepare_memoization()
        self.relax_string_annotations()
        self.prepare_sequences(self.tree.body)
        self.visit(self.tree)
        for node in self.tree.body:
            if (isinstance(node, ast.ClassDef) and node.name == "int"
                    and any(isinstance(decorator, ast.Name) and decorator.id == "extend"
                            for decorator in node.decorator_list)):
                self.int_methods.difference_update(method.name for method in node.body
                                                   if isinstance(method, ast.FunctionDef))
        if self.shims or self.int_methods:
            first = self.tree.body[0]
            if ast.get_docstring(self.tree, clean=False) is not None:
                first = self.tree.body[1]
            start, _ = self.source.span(first)
            helpers = [SHIMS[kind].format(name=name).strip() for kind, name in self.shims.items()]
            for width, name in self.tuple_helpers.items():
                elements = ", ".join(f"items[{i}]" for i in range(width))
                helpers.append(f"def {name}(values):\n    items = {self.shims['unpack']}(values, {width})\n"
                               f"    return ({elements},)")
            if self.int_methods:
                methods = "".join(INT_METHODS[name] for name in sorted(self.int_methods))
                helpers.append(f"@extend\nclass int:{methods}".rstrip())
            padding = "\n\n" if first.col_offset else ""
            self.source.edit(start, start, padding + "\n\n\n".join(helpers) + "\n\n\n", generated=True)
        converted, line_map = self.source.render()
        return Conversion(converted, sorted(self.diagnostics), line_map, self.source.lines)


def space_keywords(source):
    # Codon's parser requires spaces even next to some delimiters.
    if not re.search(r"[]})]for\b|\b(?:while|not)\(", source):
        return source
    lines = source.split("\n")
    for token in reversed(list(tokenize.generate_tokens(StringIO(source).readline))):
        row, col = token.start
        if token.type != tokenize.NAME:
            continue
        if token.string in {"while", "not"} and token.line[token.end[1]:].startswith("("):
            col = token.end[1]
        elif not (token.string == "for" and col and token.line[col - 1] in "]})"):
            continue
        line = lines[row - 1]
        lines[row - 1] = line[:col] + " " + line[col:]
    return "\n".join(lines)


def convert_source(source, filename="<input>"):
    """Return the Codon source and diagnostics located in the original source."""
    result = convert_with_locations(source, filename)
    return result.source, result.diagnostics


def convert_with_locations(source, filename="<input>"):
    """Convert source and retain input locations for Codon diagnostics."""
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    tree = ast.parse(source, filename=filename)
    result = Converter(source, tree).convert()
    result.source = space_keywords(result.source)
    after_shebang = source.partition("\n")[2] if source.startswith("#!") else source
    if after_shebang.startswith(CONVERSION_HEADER):
        return result

    original_lines = source.removesuffix("\n").split("\n") if source else []
    comments = "".join(f"# {line}\n" if line else "#\n" for line in original_lines)
    header = f"{CONVERSION_HEADER}{comments}\n"
    if result.source.startswith("#!"):
        shebang, newline, body = result.source.partition("\n")
        result.source = f"{shebang}\n{header}{body}"
        if not newline:
            result.line_map.append(None)
        result.line_map[1:1] = [None] * header.count("\n")
    else:
        result.source = header + result.source
        result.line_map[:0] = [None] * header.count("\n")
    return result


def decode_source(data, *, keep_cookie=False):
    encoding, _ = tokenize.detect_encoding(BytesIO(data).readline)
    source = data.decode(encoding)
    if not keep_cookie and encoding not in {"utf-8", "utf-8-sig"}:
        lines = source.split("\n", 2)
        for i in range(min(2, len(lines))):
            lines[i] = re.sub(r"^([ \t\f]*#.*?coding[:=][ \t]*)[-\w.]+", r"\g<1>utf-8", lines[i])
        source = "\n".join(lines)
    return source


def write_output(path, data):
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def run_command(command, cwd, timeout, label, data=None):
    import subprocess

    result = subprocess.run(command, cwd=cwd, input=data if data is not None else b"",
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    if result.returncode:
        details = (result.stdout + result.stderr).decode("utf-8", errors="replace").rstrip()
        raise ValueError(f"{label}に失敗しました (終了コード {result.returncode})\n{details}")
    if result.stderr:
        sys.stderr.buffer.write(result.stderr)
    return result.stdout


def codon_build_command(codon, source, executable):
    return [codon, "build", "--release", "--color=false", "-o", str(executable), str(source)]


def build_codon(codon, generated, executable, cwd, timeout, conversion, label):
    try:
        run_command(codon_build_command(codon, generated, executable), cwd, timeout, "Codon のコンパイル")
    except ValueError as error:
        raise ValueError(conversion.format_build_error(str(error), generated.name, label)) from error


def verify(args, original, conversion):
    with TemporaryDirectory(prefix="pypy-to-codon-") as directory:
        workspace = Path(directory)
        generated = workspace / "converted.py"
        generated.write_bytes(conversion.source.encode("utf-8"))
        executable = workspace / ("submission.exe" if os.name == "nt" else "submission")
        if args.source == "-":
            original_path = workspace / "original.py"
            original_path.write_bytes(original)
            cwd = Path.cwd()
        else:
            original_path = Path(args.source).absolute()
            cwd = original_path.parent
        build_codon(args.codon, generated, executable, cwd, args.timeout, conversion,
                    "<stdin>" if args.source == "-" else args.source)
        print("Codon のコンパイル成功", file=sys.stderr)
        matched = True
        for case in args.test_input:
            data = case.read_bytes()
            expected = run_command([args.pypy, str(original_path)], cwd, args.timeout,
                                   f"{case} の PyPy 実行", data)
            actual = run_command([str(executable)], cwd, args.timeout, f"{case} の Codon 実行", data)
            if actual == expected:
                print(f"{case} の標準出力が一致しました", file=sys.stderr)
                continue
            matched = False
            first = next((i for i, (a, b) in enumerate(zip(expected, actual)) if a != b),
                         min(len(expected), len(actual)))
            print(f"{case} の標準出力が不一致です (先頭から {first} バイト目)\n"
                  f"  PyPy  {expected[first:first + 100]!r}\n"
                  f"  Codon {actual[first:first + 100]!r}", file=sys.stderr)
        return matched


def main(argv=None):
    import subprocess

    parser = argparse.ArgumentParser(description="競技プログラミングの PyPy コードを Codon 向けに変換します")
    parser.add_argument("source", metavar="SOURCE", help="元の Python ファイル。- で標準入力")
    parser.add_argument("-o", "--output", type=Path, help="変換先。省略時は標準出力")
    parser.add_argument("--check", action="store_true", help="Codon のリリースビルドを試す")
    parser.add_argument("--test-input", metavar="FILE", type=Path, action="append", default=[],
                        help="PyPy と Codon の標準出力を比較する。複数回指定可")
    parser.add_argument("--codon", default="codon", help="Codon 実行ファイル")
    parser.add_argument("--pypy", default="pypy3", help="PyPy 実行ファイル")
    parser.add_argument("--timeout", type=float, default=30, help="各コンパイル・実行の制限秒数")
    args = parser.parse_args(argv)
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout に正の有限値を指定してください")
    for option in ("codon", "pypy"):
        command = getattr(args, option)
        if os.path.dirname(command):
            setattr(args, option, str(Path(command).absolute()))

    try:
        if args.source == "-":
            original = sys.stdin.buffer.read()
            label = "<stdin>"
        else:
            path = Path(args.source)
            if args.output is not None and args.output.exists() and path.samefile(args.output):
                raise ValueError("入力ファイルと同じファイルには出力できません")
            original = path.read_bytes()
            label = args.source
        conversion = convert_with_locations(decode_source(original, keep_cookie=True), label)
        for warning in conversion.diagnostics:
            print(f"{label}:{warning.line}: 警告: {warning.message}", file=sys.stderr)
        data = conversion.source.encode("utf-8")
        if args.output is None:
            sys.stdout.buffer.write(data)
        else:
            write_output(args.output, data)
        if args.check or args.test_input:
            return 0 if verify(args, original, conversion) else 1
    except SyntaxError as error:
        print(f"{error.filename or args.source}:{error.lineno or 1}: {error.msg}", file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired as error:
        print(f"{error.cmd[0]} が制限時間 {error.timeout:g} 秒を超えました", file=sys.stderr)
        return 1
    except (OSError, ValueError, tokenize.TokenError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
