"""Rebuild the offline catalog from a reviewed competitive-programming-library checkout."""
import argparse
import ast
import json
import posixpath
from functools import lru_cache
from pathlib import Path
import re
import subprocess

from pypy_libraries import LAZY_COLUMNS, fingerprint

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "libraries.json"
# Exclusions are per backend. Files with no matching public symbol are skipped.
# The target versions take different inputs (extra tables, callbacks,
# packing widths, or a non-zero initial multiset).
INCOMPATIBLE = {"WarshallFloyd", "factorization", "megru_bisect", "PackedTupleHeap", "SumTopK"}
EXCLUDE = {
    "codon": INCOMPATIBLE | {"ZobristHash"},
    "cpp": INCOMPATIBLE,
}
# Snippets with an input loop, placeholders or example operations.
SKIP = {"template", "ICPCtemplate", "techniques/Mos_algorithm"}
# Keep recognizing submissions copied from the previous pin (001fe0ec).
# The sync workflow uses a shallow checkout without those Python sources.
PREVIOUS = {
    "data_structure/LazySegtree": ("lazy_segtree", "5fddec7ec347c331e6ad4d2387e7f91f0493ae39cb1b739fbf3a45259e7784e8"),
    "data_structure/TupleLazySegtree": ("TupleLazySegtree", "3ca35d539c1dafe9fd9e5f3b71051d003c395aea2df533e8677e68ffb1362040"),
    "math/modComb": ("Comb", "267de27b41d8f8072e8da2d34806bbb01671ec7f4c59ffe929977732e69a49b3"),
}
# Only these previously reviewed definitions are added to the upstream versions.
LEGACY = {
    "UnionFind": ["abc177_d_76889045"],
    "segtree": ["abc435_f_71516021", "abc457_e_75673975", "abc461_e_77279294",
                "abc478_f_81231182", "abc484_f_80837010"],
    "lazy_segtree": ["abc438_d_72019320", "abc473_f_80285771", "abc483_d_80725749"],
    "TupleSegtree": ["abc483_c_80725586"],
    "SortedSet": ["abc440_d_72665794", "abc449_e_74103152"],
    "SortedMultiset": ["abc441_e_72547273"],
    "CartesianTree": ["abc435_f_71542294"],
    "CrossAccumulate": ["arc205_a_79310018"],
    "Comb": ["abc459_e_76083227"],
    "ZobristHash": ["abc485_d_81024141"],
}


def discover(files):
    for file in sorted(files):
        if not file.startswith("python/") or not file.endswith(".py"):
            continue
        path = file[7:-3]
        if path in SKIP:
            continue
        targets = {target: candidate for target, candidate in (
            ("codon", f"codon/{path}.py"), ("cpp", f"cpp-from-py/{path}.cpp")) if candidate in files}
        if targets:
            yield path, targets


def codon_source(path, source):
    if path == "math/modComb":
        # Python uses modular inverses, including for coprime composite moduli.
        source = source.replace(", mod - 2, mod)", ", -1, mod)")
        # The injected library bypasses the regular expression visitor.
        # Widen products for large moduli, keeping the common 32-bit case fast.
        source = source.replace("self.fact[n] * self.inv[k] % mod * self.inv[n - k] % mod",
                                "_comb_mul(_comb_mul(self.fact[n], self.inv[k], mod), self.inv[n - k], mod)")
        for a, b in (("fact[i - 1]", "i"), ("inv[i]", "i"), ("f[i - 1]", "i"),
                     ("f[i]", "i"), ("ans", "(n - i)")):
            source = source.replace(f"{a} * {b} % mod", f"_comb_mul({a}, {b}, mod)")
        source = """def _comb_mul(a: int, b: int, mod: int) -> int:
    if mod <= 3037000500:
        return a * b % mod
    return int(Int[128](a) * Int[128](b) % Int[128](mod))

""" + source
    if path == "data_structure/LazySegtree":
        source = source.partition("# data の単位元")[0]
    if path == "data_structure/TupleLazySegtree":
        # None defaults break field inference on Codon 0.19.3.
        source = source.replace("columns=None, lazy_columns=None", "columns=0, lazy_columns=0")
    if path in {"string/RollingHash", "string/changeable_RollingHash"}:
        # Preserve Python's constructor keywords and character encoding.
        # Negative codes (e.g. digits) must be reduced before the UInt cast.
        param = "s" if path == "string/RollingHash" else "text"
        source = source.replace(f"self, {param}: str, base: int = 1237):",
                                "self, S: str, base: int = 1237, mod: int = _ROLLING_HASH_MOD):\n"
                                f"        {param} = S\n        base = base % _ROLLING_HASH_MOD")
        source = source.replace("ord(c) + 1", "((ord(c) - 96 + _ROLLING_HASH_MOD) % _ROLLING_HASH_MOD)")
    if path == "techniques/RunLengthCompression":
        source = source.replace("run_length_compression(S: str)", "run_length_compression(S)")
    if path == "graph/UnionFind":
        source = source.replace("import defaultdict", "import defaultdict as _p2c_defaultdict").replace(
            "defaultdict(list)", "_p2c_defaultdict(list)")
    if path in {"data_structure/WaveletMatrix", "data_structure/TwoWayList", "hash/MultisetHash"}:
        # Infer the extra Codon type argument from the list without reading an element.
        source = re.sub(r'def __init__\(self, (\w+): list\[T\](.*), T: type\):',
                        lambda m: f'def __init__(self, {m[1]}{m[2].replace(": list[T]", "")}):\n'
                                  f'        T = type({m[1]}[0])', source)
    return source.strip()


def codon_parts(source):
    # Keep imports and definitions, never copy example calls into submissions.
    # Codon's C imports are the one non-Python syntax in these modules.
    tree = ast.parse(re.sub(r'^from C import .*', 'pass', source, flags=re.M))
    lines = source.splitlines()
    parts = {}
    imports = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.Pass)):
            imports.extend(lines[node.lineno-1:node.end_lineno])
        elif isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.Assign, ast.AnnAssign)):
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                target = node.targets[0] if isinstance(node, ast.Assign) else node.target
                if not isinstance(target, ast.Name) or any(isinstance(n, ast.Call) and not (
                        isinstance(n.func, ast.Name) and n.func.id == "pow") for n in ast.walk(node)):
                    continue
                name = target.id
            else:
                name = node.name
            start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
            parts[name] = (node, lines[start-1:node.end_lineno])
    return imports, parts


def supported_cpp_result(result):
    # Expressions need a concrete return type understood by CppConverter.
    types = {"int", "ll", "bool", "double", "string", "void", "T", "Matrix", "vector", "tuple", "pair"}
    return result == "vector<pair<char,int>>" or set(re.findall(r"\w+", result)) <= types


def cpp_api(source, name, is_function):
    # Record simple, statically typed signatures. Existing adapters handle
    # callbacks, overloads with different return types and special containers.
    if is_function:
        body = source
        indent = ""
    else:
        alias = re.search(rf'^using {name}\s*=\s*(\w+)', source, re.M)
        symbol = alias[1] if alias else name
        match = re.search(rf'\b(?:struct|class)\s+{symbol}\b[^;{{]*\{{(.*?)^}};', source, re.M | re.S)
        if not match:
            return {}
        body = match[1]
        indent = r'[ \t]+'
    result = {}
    body = body.replace("std::", "").replace("= {}", "= []")
    pattern = (rf'^{indent}(?:template\s*<[^>]+>\s*)?(?:inline |static |explicit )*'
               r'([\w<>, ]+? )?(\w+)\s*\(([^(){};]*)\)\s*(?:const\s*)?(?:\{|:)')
    for m in re.finditer(pattern, body, re.M):
        ret, method, args = m.groups()
        if is_function and method != name:
            continue
        if not is_function and method == symbol:
            method, ret = "__init__", name
        if not ret or method in {"for", "if", "while", "switch"}:
            continue
        ret = ret.strip().replace("long long", "ll").replace(" ", "")
        result[method] = [ret, re.sub(r'\s+', ' ', args.strip())]
    return result


def generate(repo, latest=False):
    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args], encoding="utf-8")

    revision = (git("rev-parse", "HEAD").strip() if latest else
                json.loads(CATALOG.read_text(encoding="utf-8"))["revision"])
    root = f"{revision}:algorithm_library"
    files = set(git("ls-tree", "-r", "--name-only", root).splitlines())

    @lru_cache(None)
    def read(path):
        return git("show", f"{root}/{path}")

    data = {"generated_by": "update_libraries.py", "revision": revision, "classes": {}, "cpp": {},
            "codon": {}, "functions": {}}
    seen = set()

    def cpp(path):
        if path in data["cpp"]:
            return
        if path in seen:
            raise ValueError(f"cyclic C++ include: {path}")
        seen.add(path)
        source = read(path)
        deps = [posixpath.normpath(posixpath.join(posixpath.dirname(path), dep))
                for dep in re.findall(r'^#include "(.+)"', source, re.M)]
        for dep in deps:
            cpp(dep)
        code = re.sub(r'^#include (?:".+"|<bits/stdc\+\+.h>)\n|^using namespace std;\n', '', source, flags=re.M)
        if path.endswith("/RunLengthCompression.cpp"):
            # Python accepts both strings and integer sequences.
            code = code.replace("vector<pair<char, int>> run_length_compression(const string& S)",
                                "template<class Seq> auto run_length_compression(const Seq& S)").replace(
                "pair<char, int>", "pair<typename Seq::value_type, int>").replace("char tmp", "auto tmp")
        if path.endswith("/UnionFind.cpp"):
            code = code.replace("vector<int> members", "vector<long long> members").replace(
                "vector<int> roots", "vector<long long> roots").replace(
                "vector<int> res", "vector<long long> res").replace(
                "vector<vector<int>>", "vector<vector<long long>>")
        elif path.endswith("/CartesianTree.cpp"):
            code = code.replace("vector<int> left", "vector<long long> left")
        data["cpp"][path] = {"requires": deps, "code": code.strip().splitlines()}

    for path, targets in discover(files):
        variants = [read(f"python/{path}.py")]
        if path == "data_structure/TupleLazySegtree":
            variants.append((ROOT / "benchmarks/libraries/TupleLazySegtree.py").read_text(encoding="utf-8"))
        definitions = {}
        for source in variants:
            for node in ast.parse(source).body:
                if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
                    definitions.setdefault(node.name, []).append(node)
        imports, parts = [], {}
        if "codon" in targets:
            source = codon_source(path, read(targets["codon"]))
            imports, parts = codon_parts(source)
        for name, nodes in definitions.items():
            function = isinstance(nodes[0], ast.FunctionDef)
            if name.startswith("_") or name == "main" or (function and path == "data_structure/LazySegtree"):
                continue
            column = name in LAZY_COLUMNS
            entry = {"versions": []}
            # Keep the full chain of private helpers, including helpers used
            # only by another helper (e.g. SegtreeBeats -> tree -> node).
            private = {}
            pending = list(nodes)
            while pending:
                for ref in ast.walk(pending.pop()):
                    if (isinstance(ref, ast.Name) and ref.id.startswith("_") and ref.id in definitions
                            and ref.id not in private):
                        helper = definitions[ref.id][0]
                        private[ref.id] = fingerprint(helper)
                        pending.append(helper)
            if private:
                entry["private"] = private
            if "cpp" in targets and not column and name not in EXCLUDE["cpp"]:
                file = targets["cpp"]
                # C++ combines the factorial table and small-k algorithms.
                symbol = name
                if path == "math/modComb" and name == "SmallComb" and "SmallComb" not in read(file):
                    symbol = "Comb"
                api = cpp_api(read(file), symbol, function)
                if function:
                    compatible = name in api and supported_cpp_result(api[name][0])
                else:
                    compatible = api or re.search(rf"\b(?:struct|class) {name}\b", read(file))
                if compatible:
                    cpp(file)
                    entry.update(file=file, api=api)
                    if symbol != name:
                        entry["cpp_name"] = symbol
            if name in parts and not column and name not in EXCLUDE["codon"]:
                needed = {name}
                if name == "TupleSegtree":
                    needed.update(p for p in parts if p in LAZY_COLUMNS)
                for _ in range(len(parts)):
                    deps = {n.id for part in needed for n in ast.walk(parts[part][0])
                            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in parts}
                    if deps <= needed:
                        break
                    needed.update(deps)
                entry["parts"] = [p for p in parts if p in needed]
                if name == "changeable_RollingHash":
                    entry["requires"] = ["string/RollingHash/_ROLLING_HASH_MOD",
                                         "string/RollingHash/_rolling_hash_mul_add",
                                         "data_structure/Segtree/segtree"]
                if imports:
                    entry["imports"] = imports
                for p in entry["parts"]:
                    data["codon"][path + "/" + p] = parts[p][1]
                entry["module"] = path
            if not column and "file" not in entry and "module" not in entry:
                continue
            for task in LEGACY.get(name, []):
                text = (ROOT / "benchmarks/yuuut/solutions" / (task + ".py")).read_text(encoding="utf-8")
                nodes.extend(n for n in ast.parse(text).body if isinstance(n, ast.ClassDef) and n.name == name)
            table = data["functions" if function else "classes"]
            if name in table:
                if not column:
                    # Ambiguous definitions (e.g. integer and floating geometry)
                    # cannot be resolved by name alone.
                    table[name]["ambiguous"] = True
                    continue
                entry = table[name]
            entry["versions"] = list(dict.fromkeys(entry["versions"] + [fingerprint(n) for n in nodes]))
            if path in PREVIOUS and name == PREVIOUS[path][0] and PREVIOUS[path][1] not in entry["versions"]:
                entry["versions"].append(PREVIOUS[path][1])
            table[name] = entry
    for table in (data["classes"], data["functions"]):
        for key in list(table):
            if table[key].get("ambiguous"):
                del table[key]
    used = {entry["module"] + "/" + p for table in (data["classes"], data["functions"])
            for entry in table.values() for p in entry.get("parts", [])}
    data["codon"] = {name: code for name, code in data["codon"].items() if name in used}
    CATALOG.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", default=ROOT.parent / "competitive-programming-library")
    parser.add_argument("--latest", action="store_true", help="use the checkout HEAD instead of the pinned revision")
    args = parser.parse_args()
    generate(args.repo, args.latest)
