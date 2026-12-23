"""Rebuild the offline catalog from a reviewed competitive-programming-library checkout."""
import ast
import json
from pathlib import Path
import re
import subprocess
import sys

from pypy_libraries import fingerprint

ROOT = Path(__file__).resolve().parent
REVISION = "001fe0ec8ec47e443f68dcbb403b00834a7eda9a"
PATHS = {
    "UnionFind": "graph/UnionFind",
    "segtree": "data_structure/Segtree",
    "lazy_segtree": "data_structure/LazySegtree",
    "TupleSegtree": "data_structure/TupleSegtree",
    "SortedSet": "data_structure/SortedSet",
    "SortedMultiset": "data_structure/SortedMultiset",
    "SparseTable": "data_structure/SparseTable",
    "CartesianTree": "data_structure/CartesianTree",
    "PackedTupleHeap": "data_structure/PackedTupleHeap",
    "CrossAccumulate": "techniques/CrossAccumulate",
    "Comb": "math/modComb",
    "RollingHash": "string/RollingHash",
    "ZobristHash": "hash/ZobristHash",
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
    "PackedTupleHeap": ["abc481_f_80390616"],
    "CrossAccumulate": ["arc205_a_79310018"],
    "Comb": ["abc459_e_76083227"],
    "ZobristHash": ["abc485_d_81024141"],
}


def generate(repo):
    def read(path):
        return subprocess.check_output(["git", "-C", repo, "show", f"{REVISION}:algorithm_library/{path}"],
                                       encoding="utf-8")

    data = {"generated_by": "update_libraries.py", "revision": REVISION, "classes": {}, "cpp": {}, "codon": {}}

    def cpp(path):
        name = path.stem
        if name in data["cpp"]:
            return
        source = read(f"cpp-from-py/{path}")
        deps = re.findall(r'^#include "(.+)"', source, re.M)
        for dep in deps:
            cpp(path.parent / dep)
        code = re.sub(r'^#include (?:".+"|<bits/stdc\+\+.h>)\n|^using namespace std;\n', '', source, flags=re.M)
        # Public arrays must match the converter's vector<long long> type.
        if name == "UnionFind":
            code = code.replace("vector<int> members", "vector<long long> members").replace(
                "vector<int> roots", "vector<long long> roots").replace(
                "vector<int> res", "vector<long long> res").replace(
                "vector<vector<int>>", "vector<vector<long long>>")
        elif name == "CartesianTree":
            code = code.replace("vector<int> left", "vector<long long> left")
        data["cpp"][name] = {"requires": [Path(dep).stem for dep in deps], "code": code.strip().splitlines()}

    for name, path in PATHS.items():
        cpp(Path(path + ".cpp"))
        variants = [read(f"python/{path}.py")]
        variants.extend((ROOT / "benchmarks/yuuut/solutions" / (task + ".py")).read_text(encoding="utf-8")
                        for task in LEGACY.get(name, []))
        names = {name}
        if name == "TupleSegtree":
            names.update(("Columns2", "Columns3", "Columns4"))
        for source in variants:
            nodes = [n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name in names]
            assert any(n.name == name for n in nodes)
            for node in nodes:
                entry = data["classes"].setdefault(node.name, {"file": Path(path).name, "versions": []})
                key = fingerprint(node)
                if key not in entry["versions"]:
                    entry["versions"].append(key)
        # These Codon implementations have different APIs or numeric semantics.
        if name in {"Comb", "ZobristHash", "RollingHash"}:
            continue
        code = read(f"codon/{path}.py")
        if name == "lazy_segtree":
            code, marker, _ = code.partition("# data の単位元")
            assert marker  # exclude the example operations
        if name == "UnionFind":
            code = code.replace("import defaultdict", "import defaultdict as _p2c_defaultdict").replace(
                "defaultdict(list)", "_p2c_defaultdict(list)")
        if name == "PackedTupleHeap":
            # Adapt the list API to the Python (arity, bits) constructor and tuple return.
            changes = {
                "bits: list[int], values: list[list[int]] = []": "arity: int, bits",
                "self.bits = bits": "self.bits = list(bits)",
                "self.q = [self._pack(x) for x in values]": "self.q = list[Int[128]]()",
                "s._pack(x)": "s._pack(list(x))",
                " -> list[int]:": ":",
                "return x\n": "return _P2C_HEAP_TUPLE_\n",
            }
            for old, new in changes.items():
                assert old in code
                code = code.replace(old, new)
        data["codon"][name] = code.strip().splitlines()
    output = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    (ROOT / "libraries.json").write_text(output, encoding="utf-8")


if __name__ == "__main__":
    generate(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "competitive-programming-library")
