"""Plain advice for the mistakes models make most, added to the error message."""

from __future__ import annotations

import re

_MATH = r"sin|cos|tan|sqrt|exp|log|pi|floor|ceil|radians|degrees"
_RULES: list[tuple[str, str]] = [
    (rf"NameError: name '({_MATH})'", r"Write np.\1 instead of \1."),
    (r"NameError: name '(\w+)'", r"\1 does not exist. Define it before this line, or use a standard Manim class."),
    (r"NameError: .*'math'", "Add 'import math'."),
    (r"unexpected keyword argument '(\w+)'", r"Remove the argument \1."),
    (r"'(\w+)' object has no attribute 'animate'", "Only objects on screen have .animate."),
    (r"object has no attribute '(\w+)'", r"There is no .\1 here. Use another way to do this."),
    (r"Cannot render formula", "Use simple LaTeX. Put plain words in text(), not in a formula."),
    (r"'float' object cannot be interpreted as an integer", "range() only takes whole numbers. Use np.arange(...) for steps such as 0.5."),
    (r"takes (?:from )?\d+.* positional arguments? but", "Too many values in the brackets. Name them, such as width=2, height=1, or leave them out."),
    (r"IndexError", "The object has fewer parts than you think. Do not use that index."),
    (r"not iterable|has no len", "This is a single object, not a list."),
    (r"get_graph_label|get_axis_labels", "Leave out the graph labels."),
]


def hint_for(error: str) -> str:
    for pattern, advice in _RULES:
        if match := re.search(pattern, error):
            return match.expand(advice)
    return ""
