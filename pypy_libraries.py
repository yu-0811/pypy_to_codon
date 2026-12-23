"""Recognize reviewed Python library definitions, independently of the emitter."""
import ast
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from pypy_ir import DYNAMIC_LOOKUP, assignment_name, binding_counts, called, named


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
TREES = {"segtree", "lazy_segtree", "TupleSegtree"}
COLUMNS = {"Columns2", "Columns3", "Columns4"}
ORIGIN = "https://github.com/yu-0811/competitive-programming-library"


def cpp_source(classes):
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
    return "\n\n".join(parts) + "\n\n"


class LibraryPlan:
    """Separate library code from the user's AST before binding and type analysis."""

    def __init__(self, tree, target):
        self.classes = {}
        self.edits = {}
        self.warnings = []
        self.bit_length = False
        definitions = [n for n in tree.body if isinstance(n, ast.ClassDef)]
        if not definitions:
            return
        data = catalog()
        known = data["classes"]
        nodes = list(ast.walk(tree))
        bindings = binding_counts(nodes)
        if bindings["*"] or any(isinstance(n, ast.Name) and n.id in DYNAMIC_LOOKUP for n in nodes):
            return
        parents = {c: n for n in nodes for c in ast.iter_child_nodes(n)}
        external = [n for stmt in tree.body if stmt not in definitions for n in ast.walk(stmt)]
        for cls in definitions:
            name = cls.name
            if name not in known:
                continue
            if fingerprint(cls) not in known[name]["versions"]:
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
            if name in COLUMNS:
                continue
            refs = [n for n in nodes if named(n, name) and isinstance(n.ctx, ast.Load)
                    and not cls.lineno <= n.lineno <= cls.end_lineno]
            extras = {}
            calls = [parents[r] for r in refs]
            if any(not isinstance(c, ast.Call) or c.func is not r for c, r in zip(calls, refs)):
                continue
            if any(c.keywords for c in calls) and name != "PackedTupleHeap":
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
            if cls.bases:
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
                if name not in data["codon"]:
                    continue
                code = self.codon_code(name, calls, parents, external, bindings)
                if code is None:
                    continue
                self.edits[cls] = code
            else:
                self.edits[cls] = ""
            self.edits.update(extras)
            self.classes[name] = cls
        tree.body[:] = [n for n in tree.body if n not in self.edits]

    def codon_code(self, name, calls, parents, nodes, bindings):
        code = "\n".join(catalog()["codon"][name])
        # Avoid exposing differences in private attributes of old versions.
        targets = {assignment_name(parents[c]) for c in calls}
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
        if name in SORTED:
            # Infer the element type from the supplied list (including strings).
            if all(c.args for c in calls):
                code = code.replace("a: list[int] = []", "a")
                code = code.replace("x: int) -> Optional[int]", "x)")
        if name == "PackedTupleHeap":
            if len(calls) != 1:
                return None
            c = calls[0]
            if not (len(c.args) == 1 and isinstance(c.args[0], ast.Constant)
                    and type(c.args[0].value) is int and 1 <= c.args[0].value <= 64
                    and len(c.keywords) == 1 and c.keywords[0].arg == "bits"
                    and isinstance(c.keywords[0].value, ast.Tuple)
                    and len(c.keywords[0].value.elts) + 1 == c.args[0].value):
                return None
            width = c.args[0].value
            bits = c.keywords[0].value
            code = code.replace("_P2C_HEAP_TUPLE_", "(" + ", ".join(f"x[{i}]" for i in range(width)) + ",)")
            self.warnings.append((bits.lineno, "PackedTupleHeap の先頭は符号付き64ビット、残りの幅の合計は64以下にしてください"))
        if "bit_length(" in code:
            helper = "_p2c_library_bit_length"
            if bindings[helper]:
                return None
            code = code.replace("bit_length(", helper + "(")
            if not self.bit_length:
                code = f"def {helper}(n: int) -> int:\n    return 64 - abs(n).__ctlz__()\n\n" + code
                self.bit_length = True
        return f"# {ORIGIN} @ {catalog()['revision'][:12]}\n{code}\n"
