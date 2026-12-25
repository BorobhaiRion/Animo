"""Read and replace the words in a scene, so people can fix wording without the AI."""

from __future__ import annotations

import ast

_EDITABLE = {"title": "Title", "say": "Caption", "text": "Text", "Text": "Text", "box": "Box", "label": "Label", "ball": "Label",
             "bullets": "List", "steps": "Step", "cycle": "Step", "timeline": "Event", "compare": "Comparison"}


def _found(source: str):
    """Yield (kind, string node) for every visible text, in the order it is written."""
    for node in sorted((n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Call)), key=lambda n: (n.lineno, n.col_offset)):
        name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
        if name in _EDITABLE:
            for argument in node.args:
                parts = [argument] if isinstance(argument, ast.Constant) else (
                    [n for n in ast.walk(argument) if isinstance(n, ast.Constant)] if isinstance(argument, (ast.List, ast.Tuple)) else [])
                for part in parts:
                    if isinstance(part.value, str) and part.value.strip():
                        yield _EDITABLE[name], part


def list_texts(source: str) -> list[dict]:
    return [{"id": i, "kind": kind, "text": node.value} for i, (kind, node) in enumerate(_found(source))]


def replace_texts(source: str, changes: dict[int, str]) -> str:
    """Swap texts by id. The rest of the code stays exactly as it was."""
    # Python counts columns in UTF-8 bytes, so the replacement is done on bytes.
    lines = [line.encode() for line in source.splitlines(keepends=True)]
    nodes = [node for _, node in _found(source)]
    for index in sorted(changes, key=lambda i: (nodes[i].lineno, nodes[i].col_offset), reverse=True):
        node, new = nodes[index], repr(str(changes[index])).encode()
        first, last = node.lineno - 1, node.end_lineno - 1
        lines[first:last + 1] = [lines[first][:node.col_offset] + new + lines[last][node.end_col_offset:]]
    return b"".join(lines).decode()
