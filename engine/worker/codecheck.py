"""Static check of model-written code, before anything runs.

This is the first of two safety layers. It stops ordinary mistakes and obvious misuse.
It is not a sandbox: the OS sandbox around the worker process is the real boundary.
"""

from __future__ import annotations

import ast

ALLOWED_IMPORTS = {"manim", "clawkit", "math", "numpy", "random", "itertools", "functools", "typing", "collections"}
BLOCKED_NAMES = {
    "open", "exec", "eval", "compile", "__import__", "input", "globals", "locals", "vars", "breakpoint",
    "getattr", "setattr", "delattr", "exit", "quit", "help", "memoryview", "__builtins__", "__loader__",
    "ImageMobject", "SVGMobject", "Manager", "tempconfig", "logger", "register_font",
}
BLOCKED_ATTRIBUTES = {
    "os", "sys", "subprocess", "system", "popen", "socket", "shutil", "importlib", "ctypes", "ctypeslib",
    "load", "save", "savez", "loadtxt", "savetxt", "genfromtxt", "fromfile", "tofile", "memmap", "dump",
    "add_sound", "render", "interactive_embed", "embed", "file_writer", "media_dir", "output_file",
}


class CodeProblem(ValueError):
    """The code may not run. The message is written for the model that will fix it."""


def scene_class(source: str) -> str:
    """Check the source and return the name of the scene to render."""
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        raise CodeProblem(f"Line {error.lineno}: syntax error, {error.msg}.") from None

    scenes = []
    for node in ast.walk(tree):
        line = getattr(node, "lineno", 0)
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or "."]
        else:
            names = []
        for name in names:
            if name.split(".")[0] not in ALLOWED_IMPORTS:
                raise CodeProblem(f"Line {line}: importing {name!r} is not allowed. Use only manim, math and numpy.")
        if isinstance(node, ast.Name) and node.id in BLOCKED_NAMES:
            raise CodeProblem(f"Line {line}: {node.id!r} is not allowed.")
        if isinstance(node, ast.Attribute):
            if node.attr in BLOCKED_ATTRIBUTES or (node.attr.startswith("__") and node.attr != "__init__"):
                raise CodeProblem(f"Line {line}: '.{node.attr}' is not allowed.")
        if isinstance(node, ast.ClassDef):
            bases = [b.id if isinstance(b, ast.Name) else getattr(b, "attr", "") for b in node.bases]
            if any(base.endswith("Scene") for base in bases) or any(base in scenes for base in bases):
                scenes.append(node.name)
    if not scenes:
        raise CodeProblem("No scene found. Write one class that extends the scene class and has construct(self).")
    return scenes[-1]
