"""Read and replace the words in a scene, so people can fix wording without the AI."""

from __future__ import annotations

import ast
import re

_EDITABLE = {"title": "Title", "say": "Caption", "talk": "Speech", "text": "Text", "Text": "Text", "box": "Box", "label": "Label", "inside": "Label",
             "ball": "Label", "bullets": "List", "steps": "Step", "cycle": "Step", "loop": "Box", "timeline": "Event", "compare": "Comparison",
             "machine": "Box", "pairs": "Box", "bars": "Label", "pie": "Label", "round_trip": "Label", "two_sides": "Label", "table": "Cell", "trend": "Label", "groups": "Label", "funnel": "Label", "graph": "Label", "add_curve": "Label", "add": "Label"}
_NAMED = {"name", "x_label", "y_label", "words", "carries", "wall"}
_ONLY_NAMED = ("graph", "add_curve", "add")  # their other words are not on the screen


def _strings(node: ast.AST) -> list[ast.Constant]:
    """The texts of an argument: one string, a list of them, or the names in {"name": number}."""
    if isinstance(node, ast.Constant):
        return [node]
    if isinstance(node, (ast.List, ast.Tuple)):
        return [n for n in ast.walk(node) if isinstance(n, ast.Constant)]
    return [k for k in node.keys if isinstance(k, ast.Constant)] if isinstance(node, ast.Dict) else []


def _found(source: str):
    """Every visible text as (kind, string node), in the order it is written."""
    tree, found = ast.parse(source), {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            if name in _EDITABLE:
                named = [k.value for k in node.keywords if k.arg in _NAMED]
                for argument in [*([] if name in _ONLY_NAMED else node.args), *named]:
                    found |= {id(part): (_EDITABLE[name], part) for part in _strings(argument)}
        elif isinstance(node, (ast.For, ast.Assign)):  # sentences in a list that a loop goes through
            for part in (n for n in ast.walk(node.iter if isinstance(node, ast.For) else node.value) if isinstance(n, (ast.List, ast.Tuple))):
                sentences = [n for n in part.elts if isinstance(n, ast.Constant) and isinstance(n.value, str) and " " in n.value.strip()]
                for sentence in sentences:
                    found.setdefault(id(sentence), ("Caption", sentence))
    texts = [(kind, node) for kind, node in found.values() if isinstance(node.value, str) and node.value.strip()]
    return sorted(texts, key=lambda f: (f[1].lineno, f[1].col_offset))


def with_finished_words(source: str, said: list[dict]) -> str:
    """Replace captions such as f"At {cross.x} trips" by what was really shown, "At 5 trips".

    Otherwise people could not see or edit them. Captions in a loop change every time, so they stay.
    """
    lines = [line.encode() for line in source.splitlines(keepends=True)]
    places = [node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
              and node.func.attr in ("title", "say", "talk")]
    for call in sorted(places, key=lambda n: (n.lineno, n.col_offset), reverse=True):
        shown = [s["text"] for s in said if call.lineno <= s["line"] <= call.end_lineno]
        fstring = next((a for a in call.args if isinstance(a, ast.JoinedStr)), None)
        if fstring is not None and len(shown) == 1:
            first, last = fstring.lineno - 1, fstring.end_lineno - 1
            lines[first:last + 1] = [lines[first][:fstring.col_offset] + repr(shown[0]).encode() + lines[last][fstring.end_col_offset:]]
    return b"".join(lines).decode()


def correct_numbers(source: str, corrections: list) -> str:
    """Replace a wrong result in every visible text, formulas included. The code itself stays as it is."""
    lines = [line.encode() for line in source.splitlines(keepends=True)]
    texts = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.lineno == n.end_lineno]
    for node in sorted(texts, key=lambda n: (n.lineno, n.col_offset), reverse=True):
        old = lines[node.lineno - 1][node.col_offset:node.end_col_offset].decode()
        new = old
        for wrong, right in corrections:
            new = re.sub(rf"(?<![\d.,]){re.escape(str(wrong))}(?![\d]|[.,]\d)", str(right), new)
        lines[node.lineno - 1] = lines[node.lineno - 1][:node.col_offset] + new.encode() + lines[node.lineno - 1][node.end_col_offset:]
    return b"".join(lines).decode()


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
