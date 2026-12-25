"""Pictures that know their own facts, so the model does not have to work them out.

An atom knows its electrons, a grid of dice knows its chances. ``claw_facts`` tells the
inspector what is true, so a caption that says something else is noticed.
"""

from __future__ import annotations

import itertools
import math
from fractions import Fraction

import numpy as np
from manim import DOWN, LEFT, RIGHT, TAU, UP, Animation, Circle, Dot, Line, MathTex, Mobject, Polygon, VGroup, linear

from . import theme
from .known import remember
from .layout import building_area, fit, is_wide, runs_across, wrapped_text
from .parts import Listed, Worded, _accent, _icons, _number, ball, box, connect, formula
from .tidy import forgiving

# Symbol, protons, neutrons of the most common kind, electrons per shell.
_ELEMENTS = {name: (symbol, protons, neutrons, shells) for name, symbol, protons, neutrons, *shells in (
    ("hydrogen", "H", 1, 0, 1), ("helium", "He", 2, 2, 2), ("lithium", "Li", 3, 4, 2, 1), ("beryllium", "Be", 4, 5, 2, 2),
    ("boron", "B", 5, 6, 2, 3), ("carbon", "C", 6, 6, 2, 4), ("nitrogen", "N", 7, 7, 2, 5), ("oxygen", "O", 8, 8, 2, 6),
    ("fluorine", "F", 9, 10, 2, 7), ("neon", "Ne", 10, 10, 2, 8), ("sodium", "Na", 11, 12, 2, 8, 1), ("magnesium", "Mg", 12, 12, 2, 8, 2),
    ("aluminium", "Al", 13, 14, 2, 8, 3), ("silicon", "Si", 14, 14, 2, 8, 4), ("phosphorus", "P", 15, 16, 2, 8, 5), ("sulfur", "S", 16, 16, 2, 8, 6),
    ("chlorine", "Cl", 17, 18, 2, 8, 7), ("argon", "Ar", 18, 22, 2, 8, 8), ("potassium", "K", 19, 20, 2, 8, 8, 1), ("calcium", "Ca", 20, 20, 2, 8, 8, 2),
    ("iron", "Fe", 26, 30, 2, 8, 14, 2), ("copper", "Cu", 29, 34, 2, 8, 18, 1), ("silver", "Ag", 47, 60, 2, 8, 18, 18, 1), ("gold", "Au", 79, 118, 2, 8, 18, 32, 18, 1),
)}
_ELEMENTS |= {"aluminum": _ELEMENTS["aluminium"], "sulphur": _ELEMENTS["sulfur"]}


@forgiving
def atom(element, color=None) -> Listed:
    """An atom with its nucleus and its electrons on shells. ``atom("carbon")`` has 6 electrons by itself."""
    wanted = str(element).strip()
    found = next((row for name, row in _ELEMENTS.items() if wanted.lower() == name or wanted == row[0] or wanted == str(row[1])), None)
    if found is None:
        raise ValueError(f"The element {wanted!r} is not known here. Known: {', '.join(n for n in _ELEMENTS if n not in ('aluminum', 'sulphur'))}.")
    symbol, protons, neutrons, shells = found
    nucleus = ball(symbol, 0.6, color or _accent(3), size=38)
    gap = min(0.55, 1.65 / len(shells))
    rings, electrons = VGroup(), VGroup()
    for number, count in enumerate(shells):
        radius = 0.6 + 0.12 + gap * (number + 1)
        rings.add(Circle(radius, color=theme.MUTED, stroke_width=2))
        electrons.add(VGroup(*(Dot(radius * np.array([math.sin(a), math.cos(a), 0]), radius=0.11, color=_accent(0))
                               for a in (TAU * i / count + number * 0.4 for i in range(count)))))
    group = Listed(electrons, rings, nucleus, electrons)
    group.nucleus, group.shells, group.electrons = nucleus, rings, electrons
    group.protons, group.neutrons, group.electron_count, group.per_shell = protons, neutrons, protons, list(shells)
    group.claw_facts = {"electron": {protons, *shells, *itertools.accumulate(shells)}, "proton": {protons}, "neutron": {neutrons}, "shell": {len(shells)}}
    group.claw_outer = shells[-1]
    return remember(group)


class Spin(Animation):
    """Electrons, planets or anything else on rings go around the middle. The inner ones are faster."""

    def __init__(self, thing: Mobject, turns: float = 1, run_time: float = 4, rate_func=linear, **kwargs):
        self.turns = turns
        super().__init__(thing, run_time=run_time, rate_func=rate_func, **kwargs)

    def begin(self) -> None:
        self.groups = list(self.mobject.electrons)
        self.center = self.mobject.nucleus.solid.get_center()
        self.before = [[m.get_center() - self.center for m in group] for group in self.groups]
        super().begin()

    def interpolate_mobject(self, alpha: float) -> None:
        for number, (group, places) in enumerate(zip(self.groups, self.before)):
            # Whole turns only, so everything ends where it began.
            angle = TAU * max(1, round(self.turns * (len(self.groups) - number))) * self.rate_func(alpha)
            c, s = math.cos(angle), math.sin(angle)
            for mob, (x, y, _) in zip(group, places):
                mob.move_to(self.center + np.array([c * x - s * y, s * x + c * y, 0]))


@forgiving
def spin(thing, turns: float = 1, run_time: float = 4) -> Spin:
    """Animation: the electrons of an ``atom`` go around the nucleus."""
    if not hasattr(thing, "electrons"):
        raise ValueError(f"spin() is for an atom(), not for a {type(thing).__name__}. Use Rotate(thing, TAU, about_point=...) instead.")
    return Spin(thing, turns, run_time)


@forgiving
def funnel(data: dict, color=None) -> Listed:
    """Numbers that get smaller step by step, from {"Applied": 200, "Interviewed": 40, "Hired": 5}."""
    names, values = [str(k) for k in data], [float(v) for v in data.values()]
    area, top = building_area(), max(values) or 1
    widest = min(6.4, area.width * (0.5 if is_wide() else 0.62))
    widths = [max(0.5, widest * math.sqrt(max(v, 0) / top)) for v in values]  # the true proportions would make small steps invisible
    height = min(1.15, (area.height - 0.12 * len(values)) / max(1, len(values)))
    rows = VGroup()
    for i, (name, value, width) in enumerate(zip(names, values, widths)):
        below = widths[i + 1] if i + 1 < len(widths) else width * 0.8
        y = -i * (height + 0.12)
        shape = Polygon([-width / 2, y, 0], [width / 2, y, 0], [below / 2, y - height, 0], [-below / 2, y - height, 0],
                        stroke_width=0, fill_color=color or _accent(i), fill_opacity=1)
        number = wrapped_text(_number(value), theme.BODY, 3, color=theme.BACKGROUND, font=theme.FONT, weight="BOLD")
        inside = number.width < min(width, below) * 0.95
        number.move_to(shape) if inside else number.set_color(theme.INK).next_to(shape, RIGHT, buff=0.25)
        label = wrapped_text(name, theme.SMALL + 2, max(1.6, (area.width - widest) / 2 - 0.4), color=theme.INK, font=theme.FONT)
        label.next_to([-widest / 2, y - height / 2, 0], LEFT, buff=0.3)
        rows.add(VGroup(Worded(shape, number.set_z_index(1), outside=not inside), label))
    group = Listed(rows, *rows)
    group.shapes, group.labels = VGroup(*(r[0] for r in rows)), VGroup(*(r[1] for r in rows))
    return group.center()


@forgiving
def pairs(items, color=None) -> Listed:
    """Things that belong together, from [("A", "T"), ("G", "C")]. The same word always gets the same colour."""
    items = [(str(a), str(b)) for a, b in (items.items() if isinstance(items, dict) else items)]
    colors = {word: _accent(i) for i, word in enumerate(dict.fromkeys(w for pair in items for w in pair))}
    width = 2.6 if max(len(w) for w in colors) > 5 else 1.8
    rows = VGroup()
    for a, b in items:
        left, right = box(a, color or colors[a], width, theme.BODY), box(b, color or colors[b], width, theme.BODY)
        right.next_to(left, RIGHT, buff=1.4)
        row = Listed(VGroup(left, right), Line(left.get_right(), right.get_left(), color=theme.MUTED, stroke_width=5), left, right)
        row.left, row.right, row.link = left, right, row.submobjects[0]
        rows.add(row)
    rows.arrange(DOWN, buff=0.3)
    return Listed(rows, *rows)


@forgiving
def machine(inputs, name, outputs, icons=None) -> VGroup:
    """What goes in, what does the work, what comes out: ``machine(["Fuel", "Air"], "Engine", ["Motion"])``."""
    sides = [[s] if isinstance(s, (str, Mobject)) else list(s) for s in (inputs, outputs)]
    across = runs_across()
    low = building_area().height < 6.5 and not across  # little height, so drawings go beside the words
    pictures = _icons([*sides[0], *sides[1]], icons)
    pictures = [pictures[: len(sides[0])], pictures[len(sides[0]):]]
    groups = [VGroup(*(s if isinstance(s, Mobject) else box(s, _accent(i + 3 * side), 2.7, icon=pictures[side][i], beside=low) for i, s in enumerate(things)))
              .arrange(DOWN if across else RIGHT, buff=0.35) for side, things in enumerate(sides)]
    middle = box(name, _accent(1), 2.7, 32)
    VGroup(groups[0], middle, groups[1]).arrange(RIGHT if across else DOWN, buff=1.5 if across else 0.7 if low else 1.1)
    arrows_in = VGroup(*(connect(thing, middle) for thing in groups[0]))
    arrows_out = VGroup(*(connect(middle, thing) for thing in groups[1]))
    group = VGroup(groups[0], arrows_in, middle, arrows_out, groups[1])
    group.inputs, group.arrows_in, group.middle, group.arrows_out, group.outputs = group.submobjects
    group.claw_whole = True
    return remember(group)


@forgiving
def outcomes(*choices, value=None, hit=None) -> Listed:
    """Every possible result as a grid: ``outcomes([1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 6], hit=7)`` for two dice.

    Numbers are added up and words are joined. ``hit`` is the result to look for. The grid knows
    ``hits``, ``count``, ``total``, ``chance``, ``percent`` and a finished ``formula``.
    """
    choices = [list(c) for c in choices]
    if callable(choices[-1:] and choices[-1]):
        raise ValueError("Give the function as value=lambda a, b: ...")
    combine = value or (lambda *parts: sum(parts) if all(isinstance(p, (int, float)) for p in parts) else (" " if any(len(str(p)) > 1 for p in parts) else "").join(map(str, parts)))
    results = [combine(*parts) for parts in itertools.product(*choices)]
    if not 1 < len(results) <= 64:
        raise ValueError(f"This gives {len(results)} results. A grid can show 2 to 64.")
    longest, area = max(len(str(r)) for r in results), building_area()
    cells = VGroup(*(box(r, _accent(0), width=max(1.0, 0.32 * longest + 0.5), size=theme.BODY) for r in results))
    if len(choices) > 1 and len(choices[-1]) > 2:
        columns = len(choices[-1])  # one row for each first choice
    else:  # as large as possible, with full rows
        full = [n for n in range(1, 9) if len(results) % n == 0] or [min(8, len(results))]
        columns = max(full, key=lambda n: min(1, area.width / (n * (cells[0].width + 0.14)), area.height / (len(results) / n * (cells[0].height + 0.14))) + 0.001 * n)
    cells.arrange_in_grid(cols=columns, buff=0.14)
    fit(cells, area)
    wanted = hit if callable(hit) else (lambda r: str(r) == str(hit)) if hit is not None else (lambda r: False)
    grid = Listed(cells, *cells)
    grid.hits = VGroup(*(cell for cell, r in zip(cells, results) if wanted(r)))
    grid.count, grid.total = len(grid.hits), len(results)
    if hit is not None and not callable(hit) and not grid.count:
        raise ValueError(f"The result {hit!r} never happens. The results are {', '.join(map(str, dict.fromkeys(results)))}.")
    share = Fraction(grid.count, grid.total)
    grid.chance, grid.percent = f"{share.numerator}/{share.denominator}", f"{_number(round(100 * float(share), 1))}%"
    steps = ["P", "=", rf"\frac{{{grid.count}}}{{{grid.total}}}"]
    if share.denominator not in (grid.total, 1):
        steps += ["=", rf"\frac{{{share.numerator}}}{{{share.denominator}}}"]
    exact = float(share * 1000).is_integer()
    grid.formula = formula(*steps, "=" if exact else r"\approx", grid.percent)
    grid.claw_chance = share if hit is not None else None
    grid.claw_facts = {"outcome": {grid.total, grid.count}, "result": {grid.total, grid.count}, "way": {grid.count, grid.total}, "combination": {grid.count, grid.total}}
    return remember(grid)
