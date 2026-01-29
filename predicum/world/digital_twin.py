import ast
from typing import Dict, List, Optional, Set, Tuple

from predicum.types import TwinEdge, TwinNode


class _ComplexityVisitor(ast.NodeVisitor):
    """
    Very small heuristic complexity:
    +1 for branching/loops/boolean ops/try/with.
    """
    def __init__(self) -> None:
        self.score = 1

    def _bump(self, n: int = 1) -> None:
        self.score += n

    def visit_If(self, node: ast.If) -> None:
        self._bump()
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        self._bump()
        self.generic_visit(node)

    def visit_While(self, node: ast.While) -> None:
        self._bump()
        self.generic_visit(node)

    def visit_BoolOp(self, node: ast.BoolOp) -> None:
        self._bump()
        self.generic_visit(node)

    def visit_Try(self, node: ast.Try) -> None:
        self._bump()
        self.generic_visit(node)

    def visit_With(self, node: ast.With) -> None:
        self._bump()
        self.generic_visit(node)


class DigitalTwin:
    """
    Minimal Digital Twin:
    - Scans Python file with AST
    - Creates nodes for classes/functions/methods
    - Adds basic "calls" edges when it detects function calls inside a function/method
      (best effort, not perfect).
    - Supports manual edges too.
    """

    def __init__(self) -> None:
        self.nodes: Dict[str, TwinNode] = {}
        self.edges: List[TwinEdge] = []
        self._file_roots: Set[str] = set()

    def _make_id(self, file_short: str, parts: List[str]) -> str:
        # IDs look like: sample_code.py::Class.method
        return f"{file_short}::" + ".".join(parts)

    def add_dependency(self, source: str, target: str, relation: str) -> None:
        self.edges.append(TwinEdge(source=source, target=target, relation=relation))

    def scan_file(self, path: str) -> None:
        with open(path, "r", encoding="utf-8") as f:
            code = f.read()

        tree = ast.parse(code, filename=path)
        file_short = path.split("/")[-1]
        self._file_roots.add(file_short)

        # module node
        module_id = f"{file_short}::MODULE"
        self.nodes[module_id] = TwinNode(
            id=module_id,
            file=file_short,
            kind="module",
            name=file_short,
            lineno=1,
            complexity=1,
            docstring=bool(ast.get_docstring(tree)),
        )

        # collect definitions
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                self._scan_class(file_short, node)
            elif isinstance(node, ast.FunctionDef):
                self._scan_function(file_short, node, parent=None)

        # best-effort calls edges (within each function/method)
        self._infer_calls_edges(file_short, tree)

    def _scan_class(self, file_short: str, cls: ast.ClassDef) -> None:
        class_id = self._make_id(file_short, [cls.name])
        self.nodes[class_id] = TwinNode(
            id=class_id,
            file=file_short,
            kind="class",
            name=cls.name,
            parent=None,
            lineno=getattr(cls, "lineno", None),
            complexity=1,
            docstring=bool(ast.get_docstring(cls)),
        )
        self.add_dependency(f"{file_short}::MODULE", class_id, "defines")

        for item in cls.body:
            if isinstance(item, ast.FunctionDef):
                self._scan_function(file_short, item, parent=cls.name)

    def _scan_function(self, file_short: str, fn: ast.FunctionDef, parent: Optional[str]) -> None:
        parts = [fn.name] if not parent else [parent, fn.name]
        kind = "function" if not parent else "method"
        node_id = self._make_id(file_short, parts)

        cv = _ComplexityVisitor()
        cv.visit(fn)

        self.nodes[node_id] = TwinNode(
            id=node_id,
            file=file_short,
            kind=kind,
            name=fn.name,
            parent=parent,
            lineno=getattr(fn, "lineno", None),
            complexity=cv.score,
            docstring=bool(ast.get_docstring(fn)),
        )

        # defines edge
        container = f"{file_short}::MODULE" if not parent else self._make_id(file_short, [parent])
        self.add_dependency(container, node_id, "defines")

    def _infer_calls_edges(self, file_short: str, tree: ast.AST) -> None:
        # map names -> node ids for quick linking (best effort)
        name_to_ids: Dict[str, List[str]] = {}
        for nid, n in self.nodes.items():
            if n.file == file_short and n.kind in ("function", "method"):
                name_to_ids.setdefault(n.name, []).append(nid)

        # for each function/method node, find Call nodes and link by function name
        class CallCollector(ast.NodeVisitor):
            def __init__(self) -> None:
                self.calls: List[str] = []

            def visit_Call(self, node: ast.Call) -> None:
                # function name extraction (best effort)
                fn_name = None
                if isinstance(node.func, ast.Name):
                    fn_name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    fn_name = node.func.attr
                if fn_name:
                    self.calls.append(fn_name)
                self.generic_visit(node)

        for nid, n in list(self.nodes.items()):
            if n.file != file_short or n.kind not in ("function", "method"):
                continue

            # find the AST node again by lineno (simple, best effort)
            target_def = self._find_def_by_lineno(tree, n.lineno, n.kind, n.parent, n.name)
            if not target_def:
                continue

            cc = CallCollector()
            cc.visit(target_def)

            for called_name in cc.calls:
                targets = name_to_ids.get(called_name, [])
                # if multiple matches, connect to all (demo simplicity)
                for tid in targets:
                    if tid != nid:
                        self.add_dependency(nid, tid, "calls")

    def _find_def_by_lineno(
        self, tree: ast.AST, lineno: Optional[int], kind: str, parent: Optional[str], name: str
    ) -> Optional[ast.AST]:
        if lineno is None:
            return None

        for node in getattr(tree, "body", []):
            if isinstance(node, ast.ClassDef) and parent and node.name == parent:
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and getattr(item, "lineno", None) == lineno and item.name == name:
                        return item
            if isinstance(node, ast.FunctionDef) and not parent and getattr(node, "lineno", None) == lineno and node.name == name:
                return node
        return None

    def find_high_complexity_nodes(self, threshold: int) -> List[TwinNode]:
        return [n for n in self.nodes.values() if n.kind in ("function", "method") and n.complexity >= threshold]

    def detect_circular_dependencies(self) -> List[List[str]]:
        # cycles over directed edges among code nodes (ignore "defines" edges)
        graph: Dict[str, List[str]] = {}
        for e in self.edges:
            if e.relation == "defines":
                continue
            graph.setdefault(e.source, []).append(e.target)

        visited: Set[str] = set()
        stack: Set[str] = set()
        cycles: List[List[str]] = []

        def dfs(u: str, path: List[str]) -> None:
            visited.add(u)
            stack.add(u)
            for v in graph.get(u, []):
                if v not in visited:
                    dfs(v, path + [v])
                elif v in stack:
                    # extract cycle
                    if v in path:
                        idx = path.index(v)
                        cycles.append(path[idx:] + [v])
            stack.remove(u)

        for node_id in graph.keys():
            if node_id not in visited:
                dfs(node_id, [node_id])

        # de-duplicate roughly
        unique: List[List[str]] = []
        seen: Set[Tuple[str, ...]] = set()
        for c in cycles:
            t = tuple(c)
            if t not in seen:
                seen.add(t)
                unique.append(c)
        return unique

    def outgoing_edges(self, node_id: str) -> List[TwinEdge]:
        return [e for e in self.edges if e.source == node_id]

    def incoming_edges(self, node_id: str) -> List[TwinEdge]:
        return [e for e in self.edges if e.target == node_id]

    def get_graph_data(self) -> Dict:
        return {
            "nodes": [
                {
                    "id": n.id,
                    "file": n.file,
                    "kind": n.kind,
                    "name": n.name,
                    "parent": n.parent,
                    "lineno": n.lineno,
                    "complexity": n.complexity,
                    "docstring": n.docstring,
                    "tags": n.tags,
                }
                for n in self.nodes.values()
            ],
            "edges": [{"source": e.source, "target": e.target, "relation": e.relation} for e in self.edges],
            "metrics": {
                "node_count": len(self.nodes),
                "edge_count": len(self.edges),
                "files": sorted(list(self._file_roots)),
            },
        }
