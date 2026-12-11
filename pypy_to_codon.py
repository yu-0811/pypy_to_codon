#!/usr/bin/env python3
"""Convert common competitive-programming Python idioms for Codon 0.19.3."""

import argparse
import ast
from bisect import bisect_left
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


SHIMS = {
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
    "print_iterable": '''
def {name}(values, sep=None, end=None, file=None, flush=False):
    separator = " " if sep is None else sep
    ending = "\\n" if end is None else end
    if isinstance(values, Tuple):
        if file is None:
            print(*values, sep=separator, end=ending, flush=flush)
        else:
            print(*values, sep=separator, end=ending, file=file, flush=flush)
        return
    text = separator.join(str(value) for value in list(values))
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
    lo = 0
    hi = min(n, 3037000499) + 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if mid <= n // mid:
            lo = mid
        else:
            hi = mid
    return lo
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
        n = abs(Int[128](self))
        count = 0
        while n != Int[128](0):
            n &= n - Int[128](1)
            count += 1
        return count
''',
    "bit_length": '''
    def bit_length(self) -> int:
        n = abs(Int[128](self))
        length = 0
        while n != Int[128](0):
            n >>= Int[128](1)
            length += 1
        return length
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

    def edit(self, start, end, replacement):
        self.edits.append((start, end, replacement.encode("utf-8")))

    def render(self):
        parts = []
        previous = 0
        for start, end, replacement in sorted(self.edits):
            if start < previous:
                raise ValueError("内部エラー: 変換範囲が重複しています")
            parts.extend((self.data[previous:start], replacement))
            previous = end
        parts.append(self.data[previous:])
        return b"".join(parts).decode("utf-8")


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
        self.shims = {}
        self.int_methods = set()
        self.diagnostics = set()
        self.mutated_paths = set()
        self.cache_references = set()

    def fresh_name(self, base):
        name = f"_p2c_{base}"
        while name in self.source.names or name in self.bindings:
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
                        and path in {STDIN, BINARY_STDIN, *BINARY_READERS}):
                    self.paths[target.id] = path

        for node in self.parents:
            if isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del)):
                path = self.path(node)
                if path:
                    self.mutated_paths.add(path)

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
        list_values = set()

        def is_list(node):
            if isinstance(node, (ast.List, ast.ListComp)):
                return True
            if isinstance(node, ast.Name):
                return node.id in list_values
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                return node.func.id in list_functions or (node.func.id == "list" and not self.bindings["list"])
            return False

        for function in self.plain_functions:
            if is_list(single_return_expression(function)):
                list_functions.add(function.name)
        for node in self.tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                target, = node.targets
                if isinstance(target, ast.Name) and self.bindings[target.id] == 1 and is_list(node.value):
                    list_values.add(target.id)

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

    def visit_FunctionDef(self, node):
        for child in ast.iter_child_nodes(node):
            reference = child.func if isinstance(child, ast.Call) else child
            if reference not in self.cache_references:
                self.visit(child)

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

    def visit_ClassDef(self, node):
        if not (node.decorator_list or node.bases or node.keywords or DYNAMIC_LOOKUP & self.loaded_names):
            for method in node.body:
                if isinstance(method, ast.FunctionDef) and method.name == "__init__":
                    self.normalize_constructor_receiver(method)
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

    def visit_Assign(self, node):
        if self.drop_unused_defaultdict(node):
            return
        value = node.value
        if (len(node.targets) == 1 and isinstance(node.targets[0], (ast.List, ast.Tuple))
                and not any(isinstance(item, ast.Starred) for item in node.targets[0].elts)
                and self.is_iterator(value)):
            start, end = self.source.span(value)
            helper = self.shim("unpack")
            self.source.edit(start, start, f"{helper}(")
            self.source.edit(end, end, f", {len(node.targets[0].elts)})")
        self.generic_visit(node)

    def visit_Attribute(self, node):
        path = self.safe_path(node)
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
                receiver = node.value
                direct_buffer = self.safe_path(receiver) == BINARY_STDIN and isinstance(receiver, ast.Attribute)
                if direct_buffer:
                    receiver = receiver.value
                helper = self.shim(node.attr)
                replacement = f"(lambda size=-1: {helper}({self.source.segment(receiver)}, size))"
                if self.replace(node, replacement):
                    if direct_buffer:
                        self.warn(node, BUFFER_WARNING)
                    return
            if path == BINARY_STDIN:
                if self.replace(node, f"({self.source.segment(node.value)})"):
                    self.warn(node, BUFFER_WARNING)
                    return
        self.generic_visit(node)

    def visit_Call(self, node):
        func = node.func
        if (isinstance(func, ast.Name) and func.id in {"exit", "quit"}
                and not self.bindings[func.id] and not self.bindings["*"]):
            self.source.edit(*self.source.span(func), self.shim("exit"))
        if (isinstance(func, ast.Name) and func.id == "print" and not self.bindings["print"]
                and not self.bindings["*"] and len(node.args) == 1 and isinstance(node.args[0], ast.Starred)
                and all(option.arg in {"sep", "end", "file", "flush"} for option in node.keywords)):
            start, end = self.source.span(func)
            star, _ = self.source.span(node.args[0])
            self.source.edit(start, end, self.shim("print_iterable"))
            self.source.edit(star, star + 1, "")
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
            if func.id in {"bytes", "bytearray"}:
                self.warn(node, f"{func.id} は手動で Codon の表現に置き換えてください")
            elif len(node.args) >= 3 or (len(node.args) == 2 and integer_value(node.args[0]) is not None):
                exponent = integer_value(node.args[1])
                if exponent is not None and exponent < 0:
                    self.warn(node, "負指数を使う pow は Codon 0.19.3 の整数版では未対応です")
        self.generic_visit(node)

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

    def visit_BinOp(self, node):
        self.check_integer(node)
        self.generic_visit(node)

    def convert(self):
        self.collect_paths()
        for function in self.plain_functions:
            if self.is_iterator(single_return_expression(function)):
                self.iterator_functions.add(function.name)
        self.prepare_memoization()
        self.relax_string_annotations()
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
            if self.int_methods:
                methods = "".join(INT_METHODS[name] for name in sorted(self.int_methods))
                helpers.append(f"@extend\nclass int:{methods}".rstrip())
            padding = "\n\n" if first.col_offset else ""
            self.source.edit(start, start, padding + "\n\n\n".join(helpers) + "\n\n\n")
        return self.source.render(), sorted(self.diagnostics)


def convert_source(source, filename="<input>"):
    """Return the Codon source and diagnostics located in the original source."""
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    tree = ast.parse(source, filename=filename)
    converted, diagnostics = Converter(source, tree).convert()
    after_shebang = source.partition("\n")[2] if source.startswith("#!") else source
    if after_shebang.startswith(CONVERSION_HEADER):
        return converted, diagnostics

    original_lines = source.removesuffix("\n").split("\n") if source else []
    comments = "".join(f"# {line}\n" if line else "#\n" for line in original_lines)
    header = f"{CONVERSION_HEADER}{comments}\n"
    if converted.startswith("#!"):
        shebang, _, body = converted.partition("\n")
        return f"{shebang}\n{header}{body}", diagnostics
    return header + converted, diagnostics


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


def verify(args, original, converted):
    with TemporaryDirectory(prefix="pypy-to-codon-") as directory:
        workspace = Path(directory)
        generated = workspace / "converted.py"
        generated.write_bytes(converted)
        executable = workspace / ("submission.exe" if os.name == "nt" else "submission")
        if args.source == "-":
            original_path = workspace / "original.py"
            original_path.write_bytes(original)
            cwd = Path.cwd()
        else:
            original_path = Path(args.source).absolute()
            cwd = original_path.parent
        run_command(codon_build_command(args.codon, generated, executable), cwd, args.timeout, "Codon のコンパイル")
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
        converted, diagnostics = convert_source(decode_source(original, keep_cookie=True), label)
        for warning in diagnostics:
            print(f"{label}:{warning.line}: 警告: {warning.message}", file=sys.stderr)
        data = converted.encode("utf-8")
        if args.output is None:
            sys.stdout.buffer.write(data)
        else:
            write_output(args.output, data)
        if args.check or args.test_input:
            return 0 if verify(args, original, data) else 1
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
