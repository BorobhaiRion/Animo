"""Mistakes in model-written code that can be corrected without asking the model again."""

from __future__ import annotations

import ast


# Manim names that models often write in lower case.
_CLASSES = {n.lower(): n for n in ("Arrow", "Circle", "Square", "Line", "Dot", "Rectangle", "Triangle", "Polygon", "Arc", "Ellipse", "VGroup", "Create", "Write")}


def _binds(target: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(target) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}


def _shadowed(function: ast.FunctionDef) -> set[str]:
    """Names like ``steps`` in ``steps = steps([...])``. Python always stops there with an UnboundLocalError."""
    arguments = {a.arg for a in ast.walk(function.args) if isinstance(a, ast.arg)}
    known, found = set(arguments), set()
    statements = sorted((n for n in ast.walk(function) if isinstance(n, (ast.Assign, ast.For, ast.With, ast.AugAssign, ast.AnnAssign, ast.NamedExpr))),
                        key=lambda n: (n.lineno, n.col_offset))
    for node in statements:
        if isinstance(node, ast.Assign):
            bound = set().union(*(_binds(t) for t in node.targets))
            called = {n.func.id for n in ast.walk(node.value) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
            found |= (bound & called) - known
            known |= bound
        else:
            known |= _binds(node)
    return found


def _is_unplayed(node: ast.AST) -> bool:
    """True for a line like ``dot.animate.shift(UP)``. Without self.play it does nothing at all."""
    call = node.value if isinstance(node, ast.Expr) else None
    seen = False
    while isinstance(call, (ast.Call, ast.Attribute)):
        seen = seen or (isinstance(call, ast.Attribute) and call.attr == "animate")
        call = call.func if isinstance(call, ast.Call) else call.value
    return seen


def _play_forgotten(tree: ast.AST, code: str) -> str:
    """Put forgotten animations into self.play. Inside a loop they are quick, because there are many."""
    lines = [line.encode() for line in code.split("\n")]
    found = []

    def visit(node, in_loop):
        for child in ast.iter_child_nodes(node):
            if _is_unplayed(child):
                found.append((child, in_loop))
            visit(child, in_loop or isinstance(child, (ast.For, ast.While)))

    for method in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.args.args and n.args.args[0].arg == "self"):
        visit(method, False)
    for node, in_loop in sorted(found, key=lambda f: (-f[0].lineno, -f[0].col_offset)):
        last = lines[node.end_lineno - 1]
        lines[node.end_lineno - 1] = last[:node.end_col_offset] + (b", run_time=0.25)" if in_loop else b")") + last[node.end_col_offset:]
        first = lines[node.lineno - 1]
        lines[node.lineno - 1] = first[:node.col_offset] + b"self.play(" + first[node.col_offset:]
    return b"\n".join(lines).decode()


def _name_inside_call(tree: ast.AST, code: str) -> str:
    """``FadeIn(bee = icon("bee"))`` is meant to create a variable and use it at once. Python writes that as ``:=``."""
    bound = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    lines = [line.encode() for line in code.split("\n")]
    keywords = [k for n in ast.walk(tree) if isinstance(n, ast.Call) for k in n.keywords
                if k.arg in used and k.arg not in bound and isinstance(k.value, ast.Call) and k.lineno == k.value.lineno]
    for k in sorted(keywords, key=lambda k: (k.lineno, k.col_offset), reverse=True):
        line = lines[k.lineno - 1]
        lines[k.lineno - 1] = line[:k.col_offset] + f"{k.arg} := ".encode() + line[k.value.col_offset:]
    return b"\n".join(lines).decode()


def mend(code: str) -> str:
    """Rename variables that hide the function they are made with, play forgotten animations, keep
    variables made inside a call, and write class names such as ``Arrow`` with a capital letter.

    Everything else, comments included, stays as it is.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code
    for repair in (_name_inside_call, _play_forgotten):
        code = repair(tree, code)
        tree = ast.parse(code)
    taken = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    places: dict[tuple[int, int], tuple[str, str]] = {}
    own = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)} | {a.arg for a in ast.walk(tree) if isinstance(a, ast.arg)}
    for call in (n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)):
        if (name := call.func.id) in _CLASSES and name not in own:
            places[call.func.lineno, call.func.col_offset] = (name, _CLASSES[name])
    for function in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
        for name in _shadowed(function):
            new = name + "_picture"
            while new in taken:
                new += "_"
            called = {id(n.func) for n in ast.walk(function) if isinstance(n, ast.Call)}
            for node in ast.walk(function):
                if isinstance(node, ast.Name) and node.id == name and id(node) not in called:
                    places[node.lineno, node.col_offset] = (name, new)
    lines = [line.encode() for line in code.split("\n")]  # Python counts columns in bytes
    for (line, column), (name, new) in sorted(places.items(), reverse=True):
        text = lines[line - 1]
        lines[line - 1] = text[:column] + new.encode() + text[column + len(name.encode()):]
    return b"\n".join(lines).decode()
