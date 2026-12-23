"""Source-preserving Python IR shared by the Codon and C++ emitters.

Keep the original AST nodes and byte offsets. Resolve names and recognize
idioms once, leaving source edits and runtime representations to each target.
"""

import ast
from collections import Counter, defaultdict
from dataclasses import dataclass


INT_MIN = -(1 << 63)
INT_MAX = (1 << 63) - 1
DYNAMIC_LOOKUP = {"globals", "locals", "vars", "eval", "exec", "getattr", "hasattr", "__import__"}
STDIN = "sys.stdin"
BINARY_STDIN = "sys.stdin.buffer"
BINARY_READERS = {f"{BINARY_STDIN}.read", f"{BINARY_STDIN}.readline"}
READERS = {f"{STDIN}.read", f"{STDIN}.readline", *BINARY_READERS}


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


def simple_arithmetic(left):
    return all(isinstance(n, (ast.Name, ast.Load, ast.Attribute, ast.Subscript,
                            ast.BinOp, ast.Add, ast.Sub, ast.Mult))
             or isinstance(n, ast.Constant) and type(n.value) is int for n in ast.walk(left))


# Individual products of residues may fit in int while their weighted
# sum overflows before the final reduction. Cap the estimate at 2**63.
def residue_bound(expr, bound):
    if isinstance(expr, ast.BinOp):
        a, b = residue_bound(expr.left, bound), residue_bound(expr.right, bound)
        return min(INT_MAX + 1, a * b if isinstance(expr.op, ast.Mult) else a + b)
    return abs(expr.value) if isinstance(expr, ast.Constant) else bound - 1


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


@dataclass(frozen=True)
class TreeDP:
    init: ast.Assign
    loop: ast.For
    descend: ast.Assign
    guard_left: str
    guard_right: str


class Program:
    def __init__(self, source, filename="<input>", *, target="codon"):
        from pypy_libraries import LibraryPlan

        self.source = source.replace("\r\n", "\n").replace("\r", "\n")
        self.tree = tree = ast.parse(self.source, filename=filename)
        self.libraries = LibraryPlan(tree, target)
        self.parents = {child: parent for parent in ast.walk(tree)
                        for child in ast.iter_child_nodes(parent)}
        self.bindings = binding_counts(self.parents)
        self.uses = defaultdict(list)
        self.stores = Counter()
        for node in self.parents:
            if isinstance(node, ast.Name):
                if isinstance(node.ctx, ast.Load):
                    self.uses[node.id].append(node)
                elif isinstance(node.ctx, ast.Store):
                    self.stores[node.id] += 1
        self.loaded_names = set(self.uses)
        self.plain_functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                                and not node.decorator_list and self.bindings[node.name] == 1
                                and not getattr(node, "type_params", ())]
        self.functions = {node.name: node for node in self.plain_functions}
        self.paths = {}
        self.reader_aliases = {}
        self.mutated_paths = set()
        self.stdin_redirect = None
        self.collect_paths()
        self.collect_input_integers()

    def uses_of(self, name):
        return iter(self.uses.get(name, ()))

    def builtin(self, node, name):
        return named(node, name) and not self.bindings[name] and not self.bindings["*"]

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
                if path and not (path == STDIN and self.stdin_redirect):
                    self.mutated_paths.add(path)

    def prepare_stdin_redirect(self, target):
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
                self.stdin_redirect = (stmt, assign, target)
                break

    def no_arg_return(self, call):
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.args or call.keywords:
            return None
        function = self.functions.get(call.func.id)
        if function:
            args = function.args
            if not (args.posonlyargs or args.args or args.kwonlyargs or args.vararg or args.kwarg):
                return single_return_expression(function)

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

    def list_arguments_for_string_parameters(self):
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

        for call in self.parents:
            if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name)
                    or call.func.id not in hinted or call.keywords
                    or any(isinstance(value, ast.Starred) for value in call.args)):
                continue
            for position, parameter in hinted[call.func.id]:
                if position >= len(call.args) or not is_list(call.args[position]):
                    continue
                yield call, parameter

    def tree_dp(self, function):
        """Recognize a parent-skipping DFS with a single, resumable merge."""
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
        return TreeDP(init, loop, descend, left, right)

    def in_loop(self, node):
        while node in self.parents:
            node = self.parents[node]
            if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Lambda)):
                return False
            if isinstance(node, (ast.For, ast.While)):
                return True
        return False

    def output_list_cast(self, join, initial):
        target = join.args[0]
        if (not isinstance(initial, ast.List) or initial.elts or self.bindings[target.id] != 1
                or DYNAMIC_LOOKUP & self.loaded_names):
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
        return conversion

    def collect_input_integers(self):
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

    def divided_sums(self, nodes, counts, assignments):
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
                yield update, initial, assignments[sums[0]]

    def split_integers(self, node):
        """Return the underlying expression for map(int, expression.split())."""
        if (not called(node, "map") or len(node.args) != 2 or node.keywords
                or not named(node.args[0], "int")
                or any(self.bindings[name] for name in ("int", "map", "list", "*"))):
            return None
        split = node.args[1]
        if (isinstance(split, ast.Call) and not split.args and not split.keywords
                and isinstance(split.func, ast.Attribute) and split.func.attr == "split"):
            return split.func.value

    def integer_read(self, read):
        """Identify a no-argument read, keeping any whitespace trim for scalar int()."""
        line = self.no_arg_return(read) or read
        trim = ""
        if (isinstance(line, ast.Call) and isinstance(line.func, ast.Attribute)
                and line.func.attr in {"strip", "rstrip"} and not line.args and not line.keywords):
            trim = line.func.attr
            line = line.func.value
        if isinstance(line, ast.Call) and not line.args and not line.keywords:
            return line, trim

    def repeated_read(self, node):
        while node in self.parents:
            node = self.parents[node]
            if isinstance(node, (ast.For, ast.While, ast.FunctionDef, ast.ListComp, ast.SetComp,
                                 ast.DictComp, ast.GeneratorExp)):
                return True
        return False

    def integer_list_map(self, node):
        """Unwrap list(map(...)), list(ms()) or a one-line li() reader."""
        value = self.no_arg_return(node) or node
        if called(value, "list") and len(value.args) == 1 and not value.keywords:
            mapped = value.args[0]
            if self.split_integers(self.no_arg_return(mapped) or mapped) is not None:
                return mapped

    def row_unpack(self, ref):
        """Return the statement and unpack target for rows[i] or a loop over rows."""
        parent = self.parents[ref]
        seq = ref
        if isinstance(parent, ast.Subscript) and parent.value is ref and isinstance(parent.ctx, ast.Load):
            part = parent.slice
            if not isinstance(part, ast.Slice):
                stmt = self.parents[parent]
                if isinstance(stmt, ast.Assign) and stmt.value is parent and len(stmt.targets) == 1:
                    return stmt, stmt.targets[0]
                return
            if part.lower is None and part.upper is None and integer_value(part.step) == -1:
                seq = parent
        elif (called(parent, "reversed") and self.builtin(parent.func, "reversed")
              and parent.args == [ref] and not parent.keywords):
            seq = parent
        loop = self.parents[seq]
        enum = (called(loop, "enumerate") and self.builtin(loop.func, "enumerate")
                and loop.args == [seq] and not loop.keywords)
        if enum:
            seq, loop = loop, self.parents[loop]
        if not isinstance(loop, ast.For) or loop.iter is not seq:
            return
        target = loop.target
        if enum:
            if not isinstance(target, ast.Tuple) or len(target.elts) != 2:
                return
            target = target.elts[1]
        return loop, target

    def fixed_row_width(self, rows):
        """List rows may become tuples only if their representation never escapes."""
        assignment = self.parents[rows]
        name = assignment_name(assignment)
        if not name or self.bindings[name] != 1 or DYNAMIC_LOOKUP & self.loaded_names:
            return
        scope = self.parents[assignment]
        if not isinstance(scope, (ast.Module, ast.FunctionDef)):
            return
        widths = set()
        traversed = False
        for ref in self.uses_of(name):
            parent = self.parents[ref]
            if isinstance(parent, ast.Attribute) and parent.attr == "sort":
                call = self.parents[parent]
                if isinstance(call, ast.Call) and call.func is parent and not call.args and not call.keywords:
                    continue
            unpack = self.row_unpack(ref)
            if not unpack:
                return
            stmt, target = unpack
            if not isinstance(target, ast.Tuple) or not all(isinstance(t, ast.Name) for t in target.elts):
                return
            widths.add(len(target.elts))
            # A conditional or partial pass doesn't establish the width of every row.
            if isinstance(stmt, ast.For) and self.parents[stmt] is scope and stmt.lineno > assignment.lineno:
                through_loop = scope.body[scope.body.index(assignment) + 1:scope.body.index(stmt) + 1]
                if not any(isinstance(n, (ast.Break, ast.Return, ast.Raise, ast.Yield, ast.YieldFrom))
                           or called(n, "exit") or called(n, "quit") or self.safe_path(n) == "sys.exit"
                           for n in function_body_nodes(through_loop)):
                    traversed = True
        if traversed and len(widths) == 1 and 1 <= (width := widths.pop()) <= 32:
            return width

    def print_as_string(self, values):
        """Identify the integer arm of a directly printed mixed comprehension."""
        if (isinstance(values, (ast.ListComp, ast.GeneratorExp)) and isinstance(values.elt, ast.IfExp)
                and len(values.generators) == 1 and not self.bindings["str"] and not self.bindings["range"]):
            gen = values.generators[0]
            a, b = values.elt.body, values.elt.orelse
            if isinstance(a, ast.Constant):
                a, b = b, a
            if (called(gen.iter, "range") and isinstance(gen.target, ast.Name) and named(a, gen.target.id)
                    and isinstance(b, ast.Constant) and isinstance(b.value, str)):
                return a
