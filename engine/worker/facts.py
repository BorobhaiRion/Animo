"""Compare what a scene says with what it shows.

Only things that can be known for certain are checked: sums and percentages in formulas, the place
where two curves cross, whether a named curve goes up or down, how many electrons an atom has, and
the chance that a grid of outcomes shows. A sentence that fits none of these is left alone.
"""

from __future__ import annotations

import ast
import operator
import re

_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen",
          "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
_COUNT = rf"(\d+|{'|'.join(_WORDS)})"
_NUMBER = r"(\d+(?:,\d{3})*(?:\.\d+)?|\d+,\d+)"
_CROSSING = re.compile(r"cross|meet|equilib|intersect|both|same|break|equal|\bat e\b|at this point|\bhere\b", re.I)
_NOT_A_COUNT = re.compile(r"need|more|gain|los[et]|shar|giv|tak|miss|room|up to|at most|hold|fit|fill", re.I)
_UP, _DOWN = r"ris(?:es|ing)|increas\w+|upwards?|goes up|slop\w* up|going up", r"fall(?:s|ing)|decreas\w+|downwards?|goes down|slop\w* down|going down"
_OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}


def _amount(text: str) -> float:
    text = text.lower()
    if text in _WORDS:
        return _WORDS.index(text)
    return float(re.sub(r",(?=\d{3}(\D|$))", "", text).replace(",", "."))


def _calculate(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_calculate(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        left, right = _calculate(node.left), _calculate(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > 60 or abs(left) > 1e6):
            raise ValueError
        return _OPERATORS[type(node.op)](left, right)
    raise ValueError


def value_of(latex: str) -> float | None:
    """The value of a formula without variables, or None if it has any."""
    text = re.sub(r"\\(left|right|displaystyle|,|;|!|quad|qquad| )", " ", latex)
    text = re.sub(r"\\[dt]?frac\s*(\d)\s*(\d)", r"(\1/\2)", text)
    for _ in range(4):  # from the inside out
        text = re.sub(r"\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"((\1)/(\2))", text)
        text = re.sub(r"\\sqrt\s*\{([^{}]*)\}", r"((\1)**0.5)", text)
        text = re.sub(r"\^\s*\{([^{}]*)\}", r"**(\1)", text)
    text = re.sub(r"\^\s*(\d)", r"**\1", text)
    text = re.sub(r"\\cdot|\\times|×|·", "*", text)
    text = re.sub(r"\\div|÷", "/", text)
    text = re.sub(r"\\?%", "/100", text)
    text = re.sub(r"(?<=\d)[,\s](?=\d{3}(\D|$))", "", text).replace("−", "-")
    text = re.sub(r"\)\s*\(", ")*(", text)
    if not re.search(r"\d", text) or re.search(r"[^\d\s.+\-*/()]", text):
        return None
    try:
        return _calculate(ast.parse(text.strip(), mode="eval").body)
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError):
        return None


def _sides(latex: str) -> list[tuple[str, float]]:
    parts = re.split(r"=|\\approx|≈|\\Rightarrow|\\rightarrow|→", latex)
    return [(p.strip(), v) for p in parts if (v := value_of(p)) is not None]


def _agree(a: tuple[str, float], b: tuple[str, float]) -> bool:
    rounded = any(re.search(r"\.|%", text) for text, _ in (a, b))
    return abs(a[1] - b[1]) <= (0.02 if rounded else 1e-6) * max(abs(a[1]), abs(b[1]), 1e-9)


def wrong_sums(latex: str) -> list[str]:
    """Equations between numbers that do not hold, such as 6/36 = 16.7."""
    found = []
    for line in re.split(r"\\\\|[,;]\s|\\q?quad", latex):  # several equations in one formula
        if re.search(r"[<>≠]|\\ne|\\le|\\ge|\\to|rightarrow", line):
            continue
        sides = _sides(line)
        found += [f"The formula says {a[0]} = {b[0]}, but that is wrong. {a[0]} is {a[1]:.4g}."
                  for a, b in zip(sides, sides[1:]) if not _agree(a, b)]
    return found


def _stem(label: str) -> str:
    word = re.sub(r"[^a-z]", "", label.lower().split(" ")[0]) if label else ""
    return re.escape(re.sub(r"(es|s)$", "", word)) if len(word) > 2 else ""


def _crossing(sentence: str, dot) -> list[str]:
    graph, found = dot.claw_part_of, []
    for label, actual, span in zip(graph.labels, (float(dot.x), float(dot.y)), (graph.x_range, graph.y_range)):
        stem, near = _stem(label), 0.02 * (span[1] - span[0])
        said = []
        if stem and _CROSSING.search(sentence):
            said += re.findall(rf"\b{stem}\w*\W+(?:(?:is|of|equals|are|about|only|at|now|to)\W+)*{_NUMBER}", sentence, flags=re.I)
            said += re.findall(rf"{_NUMBER}\s+{stem}", sentence, flags=re.I)
        if short := re.fullmatch(rf"\s*([A-Za-z])\w*\s*[=:]\s*{_NUMBER}\s*", sentence):
            said += [short[2]] if stem and short[1].lower() == stem[0] else []
        axis = "x" if label == graph.labels[0] else "y"
        # "Cheaper from 7 visits on" is right if the lines cross at 6 visits.
        next_one = 1 if axis == "x" and re.search(r"from|after|more|least|start", sentence, re.I) else 0
        wrong = [s for s in said if not -near <= _amount(s) - actual <= near + next_one]
        if wrong:
            found.append(f'"{sentence}" says {label} {wrong[0]}, but in the picture the curves cross at {label} {actual:.4g}. '
                         f'Take the number from the dot: f"... {{dot.{axis}}} ..."')
    return found


def _trend(sentence: str, graph) -> list[str]:
    found = []
    for name, function in graph.named.items():
        others = "|".join(re.escape(o) for o in graph.named if o != name) or "$^"
        gap = rf"(?:(?!{others}|[.;,]).){{0,30}}?"
        word = re.escape(name)
        said = {direction for direction, words in ((1, _UP), (-1, _DOWN))
                if re.search(rf"\b{word}\b{gap}\b(?:{words})\b", sentence, re.I) or re.search(rf"\b(?:{words})\b{gap}\bis (?:the )?{word}\b", sentence, re.I)}
        a, b = (float(function(x)) for x in graph.x_range)
        actual = (b > a) - (b < a)
        by_nature = {"demand": -1, "supply": 1}.get(name.lower())  # true in every textbook, and small models mix them up
        if by_nature and actual and actual != by_nature:
            found.append(f'The curve "{name}" goes {"up" if actual > 0 else "down"}, but {name} always goes {"up" if by_nature > 0 else "down"}. Swap the two curves and correct the captions.')
        elif len(said) == 1 and actual and actual not in said:
            found.append(f'"{sentence}" is wrong: the curve "{name}" goes {"up" if actual > 0 else "down"} in the picture. Correct the curve or its name.')
    return found


def _counts(sentence: str, facts: dict[str, set]) -> list[str]:
    if _NOT_A_COUNT.search(sentence):
        return []
    found = []
    for noun, allowed in facts.items():
        for said in re.findall(rf"\b{_COUNT}\s+(?:(?!and|or|of)[a-z\-]+\s+){{0,2}}{noun}s?\b", sentence, flags=re.I):
            if _amount(said) > 1 and _amount(said) not in allowed:
                found.append(f'"{sentence}" says {said} {noun}s, but the picture has {" or ".join(str(n) for n in sorted(allowed, reverse=True)[:1])}.')
    return found


_MOST, _LEAST = r"biggest|largest|highest|most|greatest|longest|best|top", r"smallest|lowest|least|fewest|shortest|worst"


def _extremes(sentence: str, data: dict[str, float]) -> list[str]:
    """"Sleep is the biggest part" has to be true for the chart."""
    named = [k for k in data if re.search(rf"\b{re.escape(k.lower())}", sentence.lower())]
    said = re.search(rf"\b(?:is|was|are|were|has|had|takes?|gets?|got|sold|sells)\b[^.]{{0,20}}?\bthe ({_MOST}|{_LEAST})\b", sentence, re.I)
    if len(named) != 1 or not said or re.search(r"second|third|\bnot\b|after|than|except", sentence, re.I):
        return []
    most = bool(re.fullmatch(_MOST, said[1], re.I))
    right = (max if most else min)(data, key=data.get)
    if data[named[0]] == data[right]:
        return []
    return [f'"{sentence}" is wrong. In the chart, {right} is the {said[1]} with {data[right]:g}, and {named[0]} has {data[named[0]]:g}.']


def _growth(sentence: str, data: dict[str, float]) -> list[str]:
    """"It grew 31 cm" has to be a difference between two bars, and not their sum."""
    said = re.search(r"\b(?:grew|grown|rose|risen|increased|gained|went up|fell|dropped|shrank|decreased)\b(?: by)?(?: about)? (\d+(?:\.\d+)?)(?![\d.]*\s*(?:%|percent|times|fold|to\b))",
                     sentence, re.I)
    values = list(data.values())
    if not said or len(values) < 2:
        return []
    number, whole, last = float(said[1]), abs(values[-1] - values[0]), abs(values[-1] - values[-2])
    if re.search(r"\b(?:in|during|over) the (?:last|final) (?:week|day|month|year|step)\b", sentence, re.I):
        return [] if number == last else [f'"{sentence}" is wrong. The last change in the chart is from {values[-2]:g} to {values[-1]:g}, so {last:g}.']
    if any(number == abs(b - a) for i, a in enumerate(values) for b in values[i + 1:]):
        return []
    return [f'"{sentence}" is wrong. In the chart it goes from {values[0]:g} to {values[-1]:g}, so the change is {whole:g}.']


def _outer_shell(sentence: str, outer: int) -> list[str]:
    said = re.search(rf"\b({_COUNT}|both)\s+(?:[a-z]+\s+){{0,2}}electrons?\b", sentence, re.I)
    if not said or not re.search(r"outer|valence|last shell", sentence, re.I) or re.search(r"inner|first shell|need|more|gain|lose|shar", sentence, re.I):
        return []
    count = 2 if said[1].lower() == "both" else _amount(said[1])
    return [] if count == outer else [f'"{sentence}" is wrong. The outer shell has {outer} electrons. Use the number from the atom: a.per_shell[-1].']


def _chances(sentence: str, grid) -> list[str]:
    share = float(grid.claw_chance)
    said = [_amount(n) / 100 for n in re.findall(rf"{_NUMBER}\s*(?:%|percent)", sentence, flags=re.I)]
    about = re.search(r"chance|probab|likel|odds|percent|%", sentence, re.I)
    for a, b in re.findall(rf"\b{_COUNT}\s*(?:out of|in|of(?: the)?|/)\s*{_COUNT}\b", sentence, flags=re.I):
        if _amount(b) and (about or _amount(b) == grid.total):
            said.append(_amount(a) / _amount(b))
    wrong = [s for s in said if min(abs(s - share), abs(s - (1 - share))) > 0.006]
    return [f'"{sentence}" is wrong. The picture shows {grid.count} of {grid.total}, so the chance is {grid.chance} or {grid.percent}. '
            "Use grid.chance, grid.percent and grid.formula."] if wrong else []


def corrections(formulas: list[str]) -> list[tuple[str, str]]:
    """Wrong results that can simply be replaced, such as 178 by 168 in 40 + 56 + 14 + 58 = 178."""
    found = []
    for line in (part for latex in formulas for part in latex.split(r"\\")):
        sides = _sides(line)
        if len(sides) >= 2 and re.search(r"[<>≠]", line) is None and re.search(r"[+\-*/]|frac|cdot|times|div|\^", sides[0][0]):
            result, right = sides[-1][0], sides[0][1]
            if re.fullmatch(r"\d+", result) and right > 0 and float(right).is_integer() and float(result) != right:
                found.append((result, f"{right:.0f}"))
    return found


def find_wrong(sentences: list[str], formulas: list[str], things: list) -> list[str]:
    """Everything that contradicts the pictures or plain arithmetic. The messages tell the model what is right."""
    found = [message for latex in formulas for message in wrong_sums(latex)]
    dots = [t for t in things if getattr(t, "claw_crossing", False)]
    graphs = [t for t in things if hasattr(t, "named") and t.named]
    grids = [t for t in things if getattr(t, "claw_chance", None) is not None]
    charts = [t for t in things if getattr(t, "claw_data", None)]
    atoms = [t for t in things if hasattr(t, "claw_outer")]
    facts: dict[str, set] = {}
    for thing in things:
        for noun, allowed in getattr(thing, "claw_facts", {}).items():
            facts.setdefault(noun, set()).update(allowed)
    for sentence in sentences:
        found += wrong_sums(sentence) if re.search(r"\d\s*=\s*\d", sentence) else []
        found += _crossing(sentence, dots[-1]) if dots else []
        found += _trend(sentence, graphs[-1]) if graphs else []
        found += _counts(sentence, facts)
        found += _extremes(sentence, charts[-1].claw_data) + _growth(sentence, charts[-1].claw_data) if charts else []
        found += _outer_shell(sentence, atoms[-1].claw_outer) if len(atoms) == 1 else []
        found += _chances(sentence, grids[-1]) if len(grids) == 1 else []
    if len(grids) == 1:
        for latex in formulas:
            sides = _sides(latex) if latex.lstrip().startswith("P") or "%" in latex else []
            if sides and min(abs(sides[0][1] - s) for s in (float(grids[0].claw_chance), 1 - float(grids[0].claw_chance))) > 0.006:
                found.append(f"The formula gives {sides[0][0]}, but the picture shows {grids[0].count} of {grids[0].total}. Use self.show(grid.formula).")
    return found
