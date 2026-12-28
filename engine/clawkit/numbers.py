"""Tables and figures for data that somebody gave: a table with rows that can stand out, a line through time, and bars side by side.

The numbers always come from the program and never from the AI, because small models lose or invent values.
"""

from __future__ import annotations

import math

import numpy as np
from manim import DOWN, LEFT, RIGHT, UP, Circumscribe, Create, Dot, FadeIn, FadeOut, Flash, LaggedStart, Line, Rectangle, RoundedRectangle, Succession, Text, VGroup, VMobject

from . import theme
from .known import remember
from .layout import building_area, is_wide, wrapped_text
from .parts import _amount

MOST_ROWS, MOST_COLUMNS = 8, 5


def _accent(index: int):
    return theme.ACCENTS[(0, 1, 2, 3, 4, 5)[index % 6]]


def _write(words: str, size: float, width: float, color=None, bold: bool = False):
    return wrapped_text(str(words), size, width, color=color or theme.INK, font=theme.FONT, **({"weight": "BOLD"} if bold else {}))


def table(headers, rows) -> VGroup:
    """A table that is easy to read: a coloured head, every second row tinted, numbers on the right."""
    headers = [str(h) for h in headers][:MOST_COLUMNS]
    rows = [[str(c) for c in row][:len(headers)] + [""] * (len(headers) - len(row)) for row in rows][:MOST_ROWS]
    area, count = building_area(), len(headers)
    numeric = [i > 0 and all(any(c.isdigit() for c in row[i]) and len(row[i]) < 14 or not row[i].strip("-– ") for row in rows) for i in range(count)]
    size = theme.BODY - 4 if len(rows) <= 5 and count <= 4 else theme.SMALL
    widest = min(area.width, 12.4)
    natural = [max(Text(max((r[i] for r in [headers, *rows]), key=len) or " ", font_size=size, font=theme.FONT, weight="BOLD").width + 0.7, 1.2) for i in range(count)]
    room = widest / sum(natural)
    widths = [w * min(room, 1.5 if room > 1 else room) for w in natural]
    cells = [[_write(c, size, widths[i] - 0.4, bold=n == 0 or i == 0, color=theme.BACKGROUND if n == 0 else theme.INK) for i, c in enumerate(row)] for n, row in enumerate([headers, *rows])]
    fair = (area.height - 0.1) / len(cells)
    heights = [min(max(max(c.height for c in row) + 0.26, min(fair, 0.72)), 1.6) for row in cells]
    left, y, lines = -sum(widths) / 2, 0.0, VGroup()
    for n, (row, height) in enumerate(zip(cells, heights)):
        back = Rectangle(width=sum(widths), height=height, stroke_width=0, fill_opacity=1, fill_color=theme.ACCENTS[0] if n == 0 else theme.PANEL if n % 2 else theme.BACKGROUND).move_to([0, y - height / 2, 0])
        x = left
        for i, cell in enumerate(row):
            cell.move_to([x + widths[i] / 2, y - height / 2, 0])
            if numeric[i]:
                cell.set_x(x + widths[i] - 0.25 - cell.width / 2)
            else:
                cell.set_x(x + 0.25 + cell.width / 2)
            x += widths[i]
        lines.add(VGroup(back, *row))
        y -= height
    group = VGroup(lines)
    group.rows, group.claw_headers, group.claw_rows = lines, headers, rows
    group.claw_enter = lambda: LaggedStart(*(FadeIn(line, shift=RIGHT * 0.25) for line in lines), lag_ratio=0.35, run_time=min(3.2, 0.9 + 0.35 * len(lines)))
    remember(group)
    return group.center()


def _steps(low: float, high: float) -> list[float]:
    """Round numbers for the side of a chart."""
    span = max(high - low, 1e-9)
    raw = span / 4
    size = 10 ** math.floor(math.log10(raw))
    step = next(size * k for k in (1, 2, 2.5, 5, 10) if size * k >= raw)
    first = math.floor(low / step + 1e-9) * step
    return [first + step * i for i in range(int(math.ceil((high - first) / step - 1e-9)) + 1)]


def _plane(labels: list[str], low: float, high: float, unit: str, middle: bool):
    area = building_area()
    ticks = _steps(low, high)
    marks = [_write(_amount(t, unit), theme.SMALL, 2.4, color=theme.MUTED) for t in ticks]
    margin = max(m.width for m in marks) + 0.3
    wide, tall = min(area.width - margin - 1.6, 10.6), area.height - 1.5
    ground, top = ticks[0], ticks[-1]

    def place(i: float, value: float):
        across = (i + 0.5) / len(labels) if middle else i / max(1, len(labels) - 1)
        return np.array([across * wide, (value - ground) / (top - ground) * tall, 0])

    lines = VGroup(*(Line([0, place(0, t)[1], 0], [wide, place(0, t)[1], 0], color=theme.MUTED, stroke_width=4 if t == (0 if ground <= 0 <= top else ground) else 1.2, stroke_opacity=1 if t == ground else 0.45) for t in ticks))
    for mark, line in zip(marks, lines):
        mark.next_to(line, LEFT, buff=0.15)
    slot = wide / max(1, len(labels) - (0 if middle else 1))
    every = max(1, math.ceil(len(labels) * 0.95 / max(1, wide / 1.0)))
    names = VGroup(*(_write(name, theme.SMALL, max(0.8, slot * every * 0.95)).move_to([place(i, ground)[0], 0, 0]) for i, name in enumerate(labels) if i % every == 0 or i == len(labels) - 1 and i % every > every / 2))
    for name in names:
        name.set_y(-0.2 - name.height / 2)
    return place, VGroup(lines, VGroup(*marks), names), wide, slot


def trend(labels, series: dict, unit: str = "") -> VGroup:
    """One to three lines through time. They draw themselves, and their name and last value stand at the end."""
    labels, series = [str(x) for x in labels], {str(k): [float(v) for v in vs] for k, vs in list(series.items())[:3]}
    every = [v for vs in series.values() for v in vs]
    low, high = min(every), max(every)
    if low >= 0 and low < 0.6 * high:
        low = 0  # a line that starts at 0 shows how much it really changes
    place, frame, wide, _ = _plane(labels, low, high, unit, False)
    lines, dots, ends = VGroup(), VGroup(), VGroup()
    for n, (name, values) in enumerate(series.items()):
        at = [place(i, v) for i, v in enumerate(values)]
        lines.add(VMobject(stroke_color=_accent(n), stroke_width=7).set_points_as_corners(at))
        dots.add(VGroup(*(Dot(p, radius=0.09 if len(at) < 14 else 0.055, color=_accent(n)) for p in at)))
        ends.add(_write(name if len(series) > 1 else _amount(values[-1], unit), theme.SMALL, 1.6, color=_accent(n), bold=True).next_to(at[-1], RIGHT, buff=0.18))
    for a, b in zip(sorted(ends, key=lambda e: e.get_y()), sorted(ends, key=lambda e: e.get_y())[1:]):
        if b.get_bottom()[1] < a.get_top()[1] + 0.05:
            b.shift(UP * (a.get_top()[1] + 0.05 - b.get_bottom()[1]))
    group = VGroup(frame, lines, dots, ends)
    group.dots, group.claw_labels, group.claw_series, group.claw_unit = dots, labels, series, unit
    group.claw_enter = lambda: Succession(FadeIn(frame, run_time=0.7), Create(lines, run_time=2.2, lag_ratio=0), FadeIn(VGroup(dots, ends), run_time=0.5))
    remember(group)
    return group.center()


def groups(labels, series: dict, unit: str = "") -> VGroup:
    """Two or three bars side by side for each label, with their values and one colour for each series."""
    labels, series = [str(x) for x in labels], {str(k): [float(v) for v in vs] for k, vs in list(series.items())[:3]}
    every = [v for vs in series.values() for v in vs]
    place, frame, wide, slot = _plane(labels, min(0, *every), max(0, *every), unit, True)
    each, bars, amounts = min(0.95, slot * 0.8 / len(series)), VGroup(), VGroup()
    for i in range(len(labels)):
        some = VGroup()
        for n, values in enumerate(series.values()):
            zero, end = place(i, 0), place(i, values[i])
            bar = Rectangle(width=each * 0.9, height=max(0.03, abs(end[1] - zero[1])), stroke_width=0, fill_opacity=1, fill_color=_accent(n))
            bar.move_to([zero[0] + (n - (len(series) - 1) / 2) * each, (zero[1] + end[1]) / 2, 0])
            some.add(bar)
            if each >= 0.62:
                amounts.add(_write(_amount(values[i]), theme.SMALL - 4, each * 1.05).next_to(bar, UP if values[i] >= 0 else DOWN, buff=0.07))
        bars.add(some)
    key = VGroup(*(VGroup(RoundedRectangle(corner_radius=0.06, width=0.3, height=0.3, stroke_width=0, fill_opacity=1, fill_color=_accent(n)), _write(name, theme.SMALL, 3.2)).arrange(RIGHT, buff=0.15) for n, name in enumerate(series)))
    key.arrange(RIGHT, buff=0.6) if is_wide() or sum(k.width for k in key) < wide else key.arrange(DOWN, buff=0.12, aligned_edge=LEFT)
    key.next_to(VGroup(frame, bars, amounts), UP, buff=0.18).set_x(wide / 2)
    group = VGroup(frame, bars, amounts, key)
    group.bars, group.claw_labels, group.claw_series, group.claw_unit = bars, labels, series, unit
    group.claw_enter = lambda: Succession(FadeIn(VGroup(frame, key), run_time=0.7), LaggedStart(*(FadeIn(b, shift=UP * 0.3) for b in bars), lag_ratio=0.25, run_time=1.8), FadeIn(amounts, run_time=0.4))
    remember(group)
    return group.center()


def mark(scene, picture: VGroup, label: str) -> None:
    """What the sentence talks about stands out: a row, one cell ("Row|Column"), a point or a group of bars. The rest steps back."""
    name, _, column = (part.strip().lower() for part in str(label).partition("|"))
    if hasattr(picture, "claw_rows"):
        chosen = next((i for i, row in enumerate(picture.claw_rows, 1) if row[0].lower() == name), None)
        if chosen is None:
            return
        where = next((i for i, h in enumerate(picture.claw_headers) if h.lower() == column), None) if column else None
        scene.play(*(line.animate.set_opacity(1 if i in (0, chosen) else 0.35) for i, line in enumerate(picture.rows)), run_time=0.6)
        line = picture.rows[chosen]
        scene.play(Circumscribe(line[1 + where] if where is not None else line, color=theme.ACCENTS[1], buff=0.1, stroke_width=6, run_time=1.4))
        return
    if hasattr(picture, "dots") and len(picture.claw_series) > 1 and name in (names := [n.lower() for n in picture.claw_series]):  # one of several lines, with its first and last value
        this, values = names.index(name), list(picture.claw_series.values())[names.index(name)]
        scene.play(*(VGroup(line, dots, end).animate.set_opacity(1 if i == this else 0.25) for i, (line, dots, end) in enumerate(zip(picture[1], picture.dots, picture[3]))), run_time=0.6)
        above = DOWN if values[0] < max(v[0] for v in picture.claw_series.values()) else UP
        told = VGroup(*(_write(_amount(values[k], picture.claw_unit), theme.SMALL, 2.4, bold=True).next_to(picture.dots[this][k], above if k == 0 else UP, buff=0.14) for k in (0, -1)))
        old = getattr(picture, "claw_told", None)
        picture.claw_told = told
        scene.play(FadeIn(told), *([FadeOut(old)] if old is not None else []), run_time=0.5)
        return
    chosen = next((i for i, n in enumerate(picture.claw_labels) if n.lower() == name), None)
    if chosen is None:
        return
    if hasattr(picture, "bars"):
        scene.play(*(b.animate.set_opacity(1 if i == chosen else 0.35) for i, b in enumerate(picture.bars)), run_time=0.7)
        return
    points = [some[chosen] for some in picture.dots]
    scene.play(*(p.animate.scale(2.1) for p in points), run_time=0.5)
    scene.play(*(Flash(p, color=theme.ACCENTS[1], line_length=0.2, flash_radius=0.28) for p in points), run_time=0.7)
    scene.play(*(p.animate.scale(1 / 1.4) for p in points), run_time=0.3)
