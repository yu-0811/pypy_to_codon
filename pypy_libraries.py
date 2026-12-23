"""Recognize reviewed Python library definitions, independently of the emitter."""
import ast
from functools import lru_cache
from hashlib import sha256
import json
import re
from pathlib import Path

from pypy_ir import DYNAMIC_LOOKUP, assignment_name, binding_counts, called, modulus_value, named


def fingerprint(cls):
    # ast.dump's defaults and optional fields vary across Python / Pyodide versions.
    def structure(value):
        if isinstance(value, ast.AST):
            return [type(value).__name__, [(k, structure(v)) for k, v in ast.iter_fields(value)
                                           if v is not None and v != []]]
        if isinstance(value, list):
            return [structure(v) for v in value]
        return repr(value)

    return sha256(json.dumps(structure(cls), separators=(",", ":")).encode()).hexdigest()


@lru_cache(maxsize=1)
def catalog():
    return json.loads(Path(__file__).with_name("libraries.json").read_text(encoding="utf-8"))


SORTED = {"SortedSet", "SortedMultiset"}
LAZY_TREES = {"lazy_segtree", "TupleLazySegtree"}
TREES = LAZY_TREES | {"segtree", "TupleSegtree"}
COLUMNS = {"Columns2", "Columns3", "Columns4"}
LAZY_COLUMNS = COLUMNS | {"Columns5", "Columns6"}
HASH_CLASSES = {"RollingHash", "changeable_RollingHash"}
ORIGIN = "https://github.com/yu-0811/competitive-programming-library"


def cpp_source(classes, functions):
    data = catalog()
    emitted = set()
    parts = [f"// {ORIGIN} @ {data['revision'][:12]}"]

    def include(file):
        if file in emitted:
            return
        entry = data["cpp"][file]
        for dep in entry["requires"]:
            include(dep)
        parts.append("\n".join(entry["code"]))
        emitted.add(file)

    for name in classes:
        include(data["classes"][name]["file"])
    for name in functions:
        include(data["functions"][name]["file"])
    return "\n\n".join(parts) + "\n\n"


def lazy_column_edits(calls, definitions, nodes, bindings):
    # Codon stores tuples directly. Replace the Python-only column types
    # with their widths, keeping argument positions and source lines intact.
    columns = {n.name: n for n in definitions if n.name in LAZY_COLUMNS}
    known = catalog()["classes"]
    if any(bindings[name] != 1 or fingerprint(cls) not in known[name]["versions"]
           for name, cls in columns.items()):
        return None
    edits = {}
    for call in calls:
        if not 6 <= len(call.args) <= 8 or any(k.arg not in {"columns", "lazy_columns"} for k in call.keywords):
            return None
        for arg in call.args[6:] + [k.value for k in call.keywords]:
            if isinstance(arg, ast.Name) and arg.id in columns:
                edits[arg] = arg.id.removeprefix("Columns")
            elif isinstance(arg, ast.Constant) and arg.value is None:
                edits[arg] = "0"
            else:
                return None
    if any(isinstance(n, ast.Name) and n.id in columns and n not in edits for n in nodes):
        return None
    edits.update(dict.fromkeys(columns.values(), ""))
    return edits


def default_hash_modulus(call, constants):
    if len(call.args) > 3 or any(isinstance(a, ast.Starred) for a in call.args):
        return False
    args = dict(zip(("S", "base", "mod"), call.args))
    for kw in call.keywords:
        if kw.arg not in {"S", "base", "mod"} or kw.arg in args:
            return False
        args[kw.arg] = kw.value
    if "S" not in args:
        return False
    if "mod" not in args:
        return True
    value = args["mod"]
    if isinstance(value, ast.Name):
        value = constants.get(value.id)
    return modulus_value(value) == (1 << 61) - 1


def mutable_hash_dependencies(entry, tree, bindings, by_name, extras):
    if bindings["_ROLLING_HASH_MOD"] or bindings["_rolling_hash_mul_add"]:
        return None
    if not bindings["segtree"]:
        return entry
    if bindings["segtree"] != 1:
        return None
    # Reuse a pasted, verified tree. Replace the upstream import with the
    # bundled implementation so the result runs without the Python package.
    seg = by_name.get("segtree")
    if seg and fingerprint(seg) in catalog()["classes"]["segtree"]["versions"]:
        return dict(entry, requires=[p for p in entry["requires"] if not p.endswith("/segtree")])
    for stmt in tree.body:
        if (isinstance(stmt, ast.ImportFrom) and not stmt.level
                and stmt.module == "algorithm_library.python.data_structure.Segtree"
                and len(stmt.names) == 1 and stmt.names[0].name == "segtree" and not stmt.names[0].asname):
            extras[stmt] = ""
            return entry
    return None


class LibraryPlan:
    """Separate library code from the user's AST before binding and type analysis."""

    def __init__(self, tree, target):
        self.classes = {}
        self.functions = {}
        self.emitted = set()
        self.edits = {}
        self.prefixes = {}
        self.warnings = []
        self.bit_length = False
        definitions = [n for n in tree.body if isinstance(n, ast.ClassDef)]
        data = catalog()
        functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in data["functions"]]
        if not definitions and not functions:
            return
        nodes = list(ast.walk(tree))
        bindings = binding_counts(nodes)
        if bindings["*"] or any(isinstance(n, ast.Name) and n.id in DYNAMIC_LOOKUP for n in nodes):
            return
        parents = {c: n for n in nodes for c in ast.iter_child_nodes(n)}
        external = [n for stmt in tree.body if stmt not in definitions for n in ast.walk(stmt)]
        by_name = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        # Preserve source order when two definitions share Codon helpers.
        for cls in sorted(definitions + functions, key=lambda node: node.lineno):
            function = isinstance(cls, ast.FunctionDef)
            known = data["functions" if function else "classes"]
            name = cls.name
            if name not in known or ("file" if target == "cpp" else "module") not in known[name]:
                continue
            if fingerprint(cls) not in known[name]["versions"]:
                if function:
                    continue
                self.warnings.append((cls.lineno, f"{name} の定義が登録版と異なるため差し替えません"))
                continue
            if bindings[name] != 1:
                # Some files contain two alternatives with the same public name.
                pair = [c for c in definitions if c.name == name]
                if not (target == "cpp" and name in {"Comb", "ZobristHash"} and len(pair) == bindings[name] == 2
                        and all(fingerprint(c) in known[name]["versions"] for c in pair)
                        and not any(named(n, name) and n.lineno < pair[1].lineno for n in external)):
                    continue
                if cls is pair[0]:
                    self.edits[cls] = ""
                    continue
            refs = [n for n in nodes if named(n, name) and isinstance(n.ctx, ast.Load)
                    and not cls.lineno <= n.lineno <= cls.end_lineno]
            if name == "MinBIT":
                refs = [r for r in refs if not (isinstance(parents[r], ast.ClassDef)
                        and parents[r].name == "MaxBIT" and r in parents[r].bases
                        and fingerprint(parents[r]) in known.get("MaxBIT", {}).get("versions", []))]
            extras = {}
            calls = [parents[r] for r in refs]
            if any(not isinstance(c, ast.Call) or c.func is not r for c, r in zip(calls, refs)):
                continue
            entry = known[name]
            alias = None
            if target == "codon" and name in HASH_CLASSES and calls:
                # The constructor's own parameter named mod does not shadow
                # a module constant at the call site.
                counts = binding_counts(n for stmt in tree.body
                                        if not (isinstance(stmt, ast.ClassDef) and stmt.name in HASH_CLASSES)
                                        for n in ast.walk(stmt))
                constants = {key: stmt.value for stmt in tree.body
                             if (key := assignment_name(stmt)) and counts[key] == 1}
                eligible = [c for c in calls if default_hash_modulus(c, constants)]
                if not eligible:
                    continue
                if len(eligible) != len(calls):
                    # Leave the Python class available for all other moduli.
                    alias = f"_p2c_{name}"
                    if bindings[alias]:
                        continue
                    calls = eligible
                if name == "changeable_RollingHash":
                    entry = mutable_hash_dependencies(entry, tree, bindings, by_name, extras)
                    if entry is None:
                        continue
            elif name == "TupleLazySegtree":
                extras = lazy_column_edits(calls, definitions, nodes, bindings)
                if extras is None:
                    continue
            elif any(c.keywords for c in calls):
                continue
            if name == "TupleSegtree":
                columns = [n for n in definitions if n.name in COLUMNS]
                if any(bindings[col] > int(any(n.name == col for n in columns)) for col in COLUMNS):
                    continue
                table = next((s for s in tree.body if assignment_name(s) == "COLUMN_TYPES"), None)
                if table:
                    if ast.unparse(table.value) != "{2: Columns2, 3: Columns3}":
                        continue
                    extras[table] = ""
                column_args = {c.args[3] for c in calls if len(c.args) == 4}
                if (any(fingerprint(n) not in known[n.name]["versions"] for n in columns)
                        or any(named(n, "COLUMN_TYPES") and isinstance(n.ctx, ast.Load) for n in external)
                        or any(isinstance(n, ast.Name) and n.id in COLUMNS and n not in column_args
                               and parents.get(parents[n]) not in extras for n in external)):
                    continue
                extras.update(dict.fromkeys(columns, ""))
            private = known[name].get("private", {})
            helpers = [by_name[p] for p in private if p in by_name]
            if any(bindings[p] and (bindings[p] != 1 or p not in by_name
                                    or fingerprint(by_name[p]) != key) for p, key in private.items()):
                continue
            if private and any(isinstance(n, ast.Name) and n.id in private
                               for stmt in tree.body if stmt is not cls and stmt not in helpers
                               for n in ast.walk(stmt)):
                continue
            extras.update(dict.fromkeys(helpers, ""))
            # Never inject a library dependency over an edited sibling or
            # an unrelated binding with the same name.
            if target == "codon" and any(p != name and bindings[p] and p not in private
                    and p not in self.classes and p not in self.functions and by_name.get(p) not in extras
                    for p in known[name]["parts"]):
                continue
            if not function and cls.bases and name != "MaxBIT":
                # Remove a private TypeVar only when it has no other readers.
                index = tree.body.index(cls)
                if not index:
                    continue
                prev = tree.body[index - 1]
                if not (assignment_name(prev) == "T" and called(prev.value, "TypeVar")
                        and len(prev.value.args) == 1 and not prev.value.keywords
                        and isinstance(prev.value.args[0], ast.Constant) and prev.value.args[0].value == "T"
                        and bindings["TypeVar"] == 1 and any(isinstance(n, ast.ImportFrom)
                            and n.module == "typing" and any(a.name == "TypeVar" and not a.asname for a in n.names)
                            for n in tree.body)):
                    continue
                rebound = next((s.end_lineno for s in tree.body[index+1:] if assignment_name(s) == "T"),
                               float("inf"))
                if any(named(n, "T") and isinstance(n.ctx, ast.Load)
                       and cls.end_lineno < n.lineno <= rebound for n in nodes):
                    continue
                extras[prev] = "pass"
            if not refs:
                self.edits.update(extras)
                self.edits[cls] = "pass"
                continue
            if target == "codon":
                code = self.codon_code(name, calls, parents, external, bindings, entry, function)
                if code is None:
                    continue
                if alias:
                    self.prefixes[cls] = code.replace(f"class {name}:", f"class {alias}:")
                    extras.update({c.func: alias for c in calls})
                else:
                    self.edits[cls] = code
            else:
                self.edits[cls] = ""
            self.edits.update(extras)
            registry = self.functions if function else self.classes
            registry[name] = cls
        tree.body[:] = [n for n in tree.body if n not in self.edits]

    def codon_code(self, name, calls, parents, nodes, bindings, entry, function):
        module = entry["module"]
        parts = list(entry.get("requires", ()))
        parts.extend(module + "/" + p for p in entry["parts"])
        code = "\n".join(line for part in parts for line in catalog()["codon"][part])
        # Avoid exposing differences in private attributes of old versions.
        targets = set()
        if not function:
            for call in calls:
                parent = parents[call]
                if name in HASH_CLASSES and isinstance(parent, ast.Attribute) and parent.attr == "get_hash":
                    continue
                targets.add(assignment_name(parent))
        if None in targets:
            return None
        for n in nodes:
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in targets:
                if name == "CartesianTree" and n.attr in {"root", "left", "right", "parent"}:
                    continue
                if not isinstance(parents[n], ast.Call) or f"def {n.attr}(" not in code or n.attr.startswith("_"):
                    return None
        if name == "UnionFind" and bindings["_p2c_defaultdict"]:
            return None
        imports = [line for line in entry.get("imports", []) if line not in self.emitted]
        code = "\n\n".join(imports + ["\n".join(catalog()["codon"][p]) for p in parts if p not in self.emitted])
        if name in SORTED:
            # Infer the element type from the supplied list (including strings).
            if all(c.args for c in calls):
                code = code.replace("a: list[int] = []", "a")
                code = code.replace("x: int) -> Optional[int]", "x)")
        if re.search(r"(?<![.\w])bit_length\(", code):
            helper = "_p2c_library_bit_length"
            if bindings[helper]:
                return None
            code = re.sub(r"(?<![.\w])bit_length\(", helper + "(", code)
            if not self.bit_length:
                code = f"def {helper}(n: int) -> int:\n    return 64 - abs(n).__ctlz__()\n\n" + code
                self.bit_length = True
        self.emitted.update(parts)
        self.emitted.update(imports)
        return f"# {ORIGIN} @ {catalog()['revision'][:12]}\n{code}\n"
