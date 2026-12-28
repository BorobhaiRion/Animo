"""Ready-made pictures. Each function returns a normal Manim object."""

from __future__ import annotations

import math

import numpy as np
from manim import (
    DOWN, LEFT, ORIGIN, PI, RIGHT, TAU, UP, Animation, Arrow, Axes, Circle, CurvedArrow, DashedLine, Dot, Line, MathTex,
    ManimColor, Mobject, Polygon, Rectangle, RoundedRectangle, Sector, Square, Text, VGroup, interpolate_color, linear,
)

from . import theme
from .geometry import contrast, words_in
from .known import remember
from .layout import baseline, building_area, fit_picture, is_square, is_wide, regions, runs_across, side_by_side, wrapped_text
from .tidy import forgiving


def _accent(index: int):
    return theme.ACCENTS[index % len(theme.ACCENTS)]


def _number(value: float) -> str:
    return f"{value:,.0f}" if float(value).is_integer() else f"{value:,.4g}"


def _amount(value: float, unit: str = "") -> str:
    """A number with its unit, as people write it: €3.80, 45% and 12 km."""
    number = f"{value:,.2f}" if unit and unit in "$£€¥" and not float(value).is_integer() else _number(value)
    return f"{unit}{number}" if unit and unit in "$£€¥" else f"{number}{'' if unit in ('', '%') else ' '}{unit}"


def _share(percent: float) -> str:
    """Percentages as people say them: 24 and not 23.81, but 0.4 and not 0."""
    return _number(round(percent) if percent >= 1 or percent == 0 else round(percent, 1))


class Value(float):
    """A number that looks right in a sentence: f"The price is {dot.y}." gives 6 and not 6.000000001."""

    def __str__(self) -> str:
        return _number(round(float(self), 2))

    def __format__(self, spec: str) -> str:
        """Whole numbers stay whole, even if the scene asks for {dot.x:.1f}."""
        return format(float(self), spec) if spec and not round(float(self), 2).is_integer() else str(self)


class Worded(VGroup):
    """A shape with words that belong to it. New colours go to the shape, and the words stay readable."""

    def __init__(self, solid: Mobject, words: Mobject | None = None, outside: bool = False):
        super().__init__(solid, *([words] if words else []))
        self.solid, self.words, self.outside = solid, words, outside

    @property
    def text(self) -> str:
        return words_in(self.words) if self.words is not None else ""

    content = text

    def set_fill(self, color=None, opacity=None, family=True):
        solid = getattr(self, "solid", None)
        if color is None or solid is None or not family:
            return super().set_fill(color, opacity, family)
        # Mixed with the background instead of see-through, so a wire behind a box stays behind it.
        strength = solid.get_fill_opacity() if opacity is None else min(float(opacity), 1)
        if hasattr(self, "picture"):  # only a tint, or a green tree would vanish on a green box
            strength *= 0.4
        fill = interpolate_color(theme.PANEL if hasattr(self, "picture") else theme.BACKGROUND, ManimColor(color), strength)
        solid.set_fill(fill, 1)
        if self.words is not None and not self.outside:
            self.words.set_fill(max((theme.INK, theme.BACKGROUND), key=lambda ink: contrast(ink, fill)))
        return self

    def set_stroke(self, color=None, width=None, opacity=None, background=False, family=True):
        solid = getattr(self, "solid", None)
        if color is None or solid is None or not family:
            return super().set_stroke(color, width, opacity, background, family)
        solid.set_stroke(color, width, opacity, background)
        return self

    def set_color(self, color, family=True):
        solid = getattr(self, "solid", None)
        if solid is None or not family:
            return super().set_color(color, family)
        if solid.get_stroke_width() > 0:  # a box keeps its dark panel and changes its border
            return self.set_stroke(color)
        return self.set_fill(color)


class Listed(VGroup):
    """A picture of several items. ``picture[0]`` and ``for item in picture`` give the items
    people see, such as the boxes, and not the groups the picture is built from."""

    def __init__(self, items: VGroup, *parts: Mobject):
        super().__init__(*parts)
        self.items = items
        remember(self)

    def __getitem__(self, index):
        return self.items[index]

    def __iter__(self):
        return iter(self.items)

    def __len__(self) -> int:
        return len(self.items)


@forgiving
def text(content, size: float = theme.BODY, color=None, width: float | None = None) -> Mobject:
    """Text that wraps by itself."""
    return wrapped_text(content, size, width or building_area().width,
                        color=color or theme.INK, font=theme.FONT)


_JOINING = {"and", "or", "if", "then", "so", "when", "where", "with", "because", "is"}  # words, not variables


@forgiving
def formula(*latex: str, size: float = 80, color=None) -> MathTex:
    """A formula written in LaTeX. Several strings make several parts you can colour or move."""
    latex = [rf"\text{{ {part.strip()} }}" if part.strip().lower() in _JOINING else part for part in latex]
    return MathTex(*latex, font_size=size, color=color or theme.INK)


@forgiving
def box(content, color=None, width: float = 3.0, size: float = theme.SMALL, icon=None, beside: bool = False) -> VGroup:
    """Text inside a rounded box that is always big enough. ``icon="sun"`` adds a colour drawing above the text, or ``beside`` it."""
    from .icons import _draw, find

    color = color or _accent(0)
    found = find(icon) if icon else None
    drawing = _draw(found, 0.75 if beside else min(1.1, 0.4 * width)) if found else None
    room = drawing.width + 0.25 if drawing and beside else 0
    label = wrapped_text(content, size, width - 0.5 - room, color=theme.INK, font=theme.FONT)
    inner = max(label.height, drawing.height if drawing else 0) if beside else label.height + (drawing.height + 0.2 if drawing else 0)
    frame = RoundedRectangle(corner_radius=0.18, width=max(width, label.width + 0.5 + room),
                             height=max(1.0, inner + 0.5), stroke_color=color, stroke_width=4,
                             fill_color=theme.PANEL, fill_opacity=1)
    label.set_z_index(1)  # animating the frame would otherwise bring it in front of its own text
    group = Worded(frame, label.move_to(frame))
    if drawing:
        if beside:
            drawing.next_to(frame.get_left(), RIGHT, buff=0.25)
            label.set_x((drawing.get_right()[0] + frame.get_right()[0]) / 2)
        else:
            label.align_to(frame.get_bottom() + UP * 0.25, DOWN)
            drawing.move_to([frame.get_x(), frame.get_top()[1] - 0.25 - drawing.height / 2, 0])
        drawing.set_z_index(1)
        group.add(drawing)
        group.picture = drawing
    group.frame, group.label = frame, label
    return group


def _icons(items, wanted) -> list:
    """One drawing per item: the ones asked for, or obvious ones if every item has one."""
    from .icons import for_all

    wanted = list(wanted or [])
    return (wanted + [None] * len(items))[: len(items)] if wanted else for_all(items)


@forgiving
def bullets(items, color=None, size: float = theme.BODY, width: float | None = None, gap: float = 0.42) -> VGroup:
    """A list. Rows line up on the left."""
    width = width or building_area().width * 0.9
    rows = VGroup()
    for index, item in enumerate(items):
        body = wrapped_text(item, size, width - 0.6, align=LEFT, color=theme.INK, font=theme.FONT)
        dot = Dot(radius=0.09, color=color or _accent(index)).next_to(body, LEFT, buff=0.3)
        rows.add(VGroup(dot, body))
    # Rows are spaced by their baselines. Spacing them by their outlines looks uneven.
    height = Text("Ágjy", font_size=size, font=theme.FONT).height
    y = 0.0
    for row in rows:
        lines = row[1] if hasattr(row[1], "claw_text") else [row[1]]
        row.shift(UP * (y - baseline(lines[0])))
        row.align_to(ORIGIN, LEFT)
        y = baseline(lines[-1]) - height - gap * 0.55
        row[0].set_y(baseline(lines[0]) + 0.28 * height)
    return rows.center()


@forgiving
def steps(items, color=None, icons=None) -> VGroup:
    """Boxes joined by arrows, in order. Runs across wide videos and down tall ones. ``icons`` has one word per step."""
    items = list(items)
    icons = _icons(items, icons)
    area = building_area()
    across = runs_across() and len(items) <= 5
    gap = 0.75
    if across:
        width = min(3.4, (area.width - gap * (len(items) - 1)) / max(1, len(items)))
    else:
        width = area.width if is_square() else min(area.width, 6.2)
    boxes = VGroup(*(box(item, color or _accent(i), width, icon=icons[i], beside=not across) for i, item in enumerate(items)))
    if across:
        tallest = max(b.height for b in boxes)
        for b in boxes:
            b.frame.stretch_to_fit_height(tallest)
            if hasattr(b, "picture"):  # pictures in one line, the words below them
                b.picture.move_to([b.frame.get_x(), b.frame.get_top()[1] - 0.25 - b.picture.height / 2, 0])
                b.label.move_to([b.frame.get_x(), (b.picture.get_bottom()[1] + b.frame.get_bottom()[1]) / 2, 0])
    boxes.arrange(RIGHT if across else DOWN, buff=gap if across else 0.45)
    arrows = VGroup(*(
        Arrow(a.get_right() if across else a.get_bottom(), b.get_left() if across else b.get_top(),
              buff=0.08, stroke_width=5, color=theme.MUTED, max_tip_length_to_length_ratio=0.4)
        for a, b in zip(boxes, boxes[1:])
    ))
    group = Listed(boxes, boxes, arrows)
    group.boxes, group.arrows = boxes, arrows
    group.side = UP if across else RIGHT  # the side with free space next to every box
    return group


@forgiving
def cycle(items, color=None, icons=None) -> VGroup:
    """Boxes in a ring with arrows, for things that repeat. ``icons`` has one word per box."""
    items = list(items)
    icons = _icons(items, icons)
    area = building_area()
    count = len(items)
    low = area.height < 6.5 and not runs_across()  # little height, so drawings go beside the words
    width = 2.7 if is_wide() or (low and any(icons)) else 2.2
    boxes = VGroup(*(box(item, color or _accent(i), width, icon=icons[i], beside=low) for i, item in enumerate(items)))
    tallest = max(b.height for b in boxes)
    rx, ry = max(0.75 * width, min(4.2, (area.width - width) / 2)), max(0.95 * tallest, min(3.2, (area.height - tallest) / 2))
    points = [np.array([rx * math.sin(TAU * i / count), ry * math.cos(TAU * i / count), 0]) for i in range(count)]
    for b, point in zip(boxes, points):
        b.move_to(point)
    arrows = VGroup()
    for a, b in zip(boxes, [*boxes[1:], boxes[0]]):
        direction = b.get_center() - a.get_center()
        start, end = a.frame.get_boundary_point(direction), b.frame.get_boundary_point(-direction)
        arrows.add(CurvedArrow(start, end, angle=-PI / 5, color=theme.MUTED, stroke_width=5, tip_length=0.2))
    group = Listed(boxes, boxes, arrows)
    group.boxes, group.arrows = boxes, arrows
    return group


@forgiving
def loop(items, color=None, icons=None) -> Listed:
    """A closed wire or pipe with boxes on it, such as a battery and a bulb. ``flow`` makes something run around it."""
    items = list(items)
    area = building_area()
    wide = max(3.4, min(area.width - 2.6, 8.5))  # in a small place it is drawn larger and then shrunk as a whole
    tall = min(area.height - 1.2, 3.2 if is_wide() else 6)
    wire = Rectangle(width=wide, height=tall, color=color or theme.MUTED, stroke_width=8)
    # The first two sit opposite each other, left and right. More of them share the wire evenly.
    places = [wire.get_left(), wire.get_right(), wire.get_top(), wire.get_bottom()] if len(items) in (1, 2, 4) else \
             [wire.point_from_proportion((i / len(items) + 0.25) % 1) for i in range(len(items))]
    if len(items) == 4:
        places = [places[0], places[2], places[1], places[3]]
    icons = _icons(items, icons)
    boxes = VGroup(*(box(item, _accent(i + 1), 2.2, icon=icons[i]) for i, item in enumerate(items)))
    for item, place in zip(boxes, places):
        item.move_to(place)
        item.solid.set_z_index(1)
        for part in item.submobjects[1:]:
            part.set_z_index(2)
    group = Listed(boxes, wire, boxes)
    group.wire, group.boxes = wire, boxes
    return group


class Flow(Animation):
    """Dots that run along a line. They disappear at the end."""

    def __init__(self, path: Mobject, turns: float = 1, color=None, run_time: float = 4, rate_func=linear, **kwargs):
        length = path.get_arc_length() if hasattr(path, "get_arc_length") else 8
        dots = VGroup(*(Dot(radius=0.12, color=color or theme.ACCENTS[0]) for _ in range(max(4, round(length / 1.6)))))
        self.path, self.turns = path, turns
        super().__init__(dots, run_time=run_time, rate_func=rate_func, introducer=True, remover=True, **kwargs)
        self.interpolate_mobject(0)

    def interpolate_mobject(self, alpha: float) -> None:
        for i, dot in enumerate(self.mobject):
            dot.move_to(self.path.point_from_proportion((self.turns * self.rate_func(alpha) + i / len(self.mobject)) % 1))


@forgiving
def flow(path: Mobject, turns: float = 1, color=None, run_time: float = 4) -> Flow:
    """Animation: dots run around a ``loop`` or along a line or arrow. Use it inside self.play."""
    return Flow(getattr(path, "wire", path), turns, color, run_time)


@forgiving
def bars(data: dict, highlight: str | None = None, unit: str = "", color=None) -> VGroup:
    """A bar chart from {"label": value}. Each bar shows its value."""
    area = building_area()
    labels, values = [str(k) for k in data], [float(v) for v in data.values()]
    top = max([abs(v) for v in values] + [1e-9])
    slot = min(2.2, area.width / max(1, len(values)))
    tallest = area.height - 1.7
    columns, names, amounts = VGroup(), VGroup(), VGroup()
    for i, (label, value) in enumerate(zip(labels, values)):
        lit = highlight is not None and label == str(highlight)
        fill = theme.ACCENTS[1] if lit else (color or theme.ACCENTS[0])
        column = Rectangle(width=slot * 0.62, height=max(0.04, tallest * abs(value) / top),
                           stroke_width=0, fill_color=fill, fill_opacity=1 if lit or highlight is None else 0.55)
        column.move_to([i * slot, 0, 0], aligned_edge=DOWN)
        columns.add(column)
        names.add(wrapped_text(label, theme.SMALL, slot * 0.95, color=theme.INK, font=theme.FONT)
                  .next_to(column, DOWN, buff=0.2))
        amounts.add(wrapped_text(_amount(value, unit),
                                 theme.SMALL, slot, color=theme.INK, font=theme.FONT).next_to(column, UP, buff=0.12))
    base = Line(columns.get_corner(DOWN + LEFT) + LEFT * 0.25, columns.get_corner(DOWN + RIGHT) + RIGHT * 0.25,
                color=theme.MUTED)
    group = Listed(columns, base, columns, names, amounts)
    group.base, group.columns, group.names, group.amounts = base, columns, names, amounts
    group.claw_data = dict(zip(labels, values))
    remember(group)
    return group.center()


@forgiving
def pie(data: dict) -> VGroup:
    """A pie chart from {"label": value} with labels outside the slices."""
    total = sum(float(v) for v in data.values()) or 1
    area = building_area()
    radius, angle = min(1.9, (area.height - 1.3) / 2, (area.width - 4.6) / 2), PI / 2
    slices, labels = VGroup(), VGroup()
    for i, (name, value) in enumerate(data.items()):
        sweep = TAU * float(value) / total
        slices.add(Sector(radius=radius, start_angle=angle - sweep, angle=sweep, color=_accent(i),
                          fill_opacity=1, stroke_color=theme.BACKGROUND, stroke_width=3))
        middle = angle - sweep / 2
        side = np.array([math.cos(middle), math.sin(middle), 0])
        label = wrapped_text(f"{name} {_share(100 * float(value) / total)}%", theme.SMALL, 2.2,
                             color=theme.INK, font=theme.FONT)
        reach = radius + 0.3 + abs(side[0]) * label.width / 2 + abs(side[1]) * label.height / 2
        labels.add(label.move_to(side * reach))
        angle -= sweep
    group = Listed(slices, slices, labels)
    group.slices, group.labels = slices, labels
    group.claw_data = {str(k): float(v) for k, v in data.items()}
    remember(group)
    return group


@forgiving
def equal_parts(count, filled=1, label="") -> VGroup:
    """A circle cut into equal parts, with one or more of them in colour. The label stands in every part."""
    count = int(min(max(int(count), 2), 16))
    area = building_area()
    radius, sweep = min(2.2, area.height / 2 * 0.9, area.width / 2 * 0.9), TAU / count
    pieces = VGroup()
    for i in range(count):
        middle = PI / 2 - (i + 0.5) * sweep
        side = np.array([math.cos(middle), math.sin(middle), 0])
        piece = Sector(radius=radius, start_angle=middle - sweep / 2, angle=sweep, color=_accent(0) if i < int(filled) else theme.PANEL, fill_opacity=1, stroke_color=theme.MUTED, stroke_width=3)
        pieces.add(VGroup(piece, *([Text(str(label), font_size=theme.BODY, color=theme.BACKGROUND if i < int(filled) else theme.INK, font=theme.FONT).move_to(side * radius * 0.62)] if str(label) else [])).shift(side * 0.06))
    return pieces


def clock(time="12:00") -> VGroup:
    """The face of a clock that really shows the time, such as "9:15"."""
    hours, minutes = (int(n) for n in str(time).replace(".", ":").split(":")[:2])
    face = Circle(radius=2, color=_accent(0), stroke_width=12).set_fill(theme.PANEL, 1)

    def way(turn: float):
        return np.array([math.sin(TAU * turn), math.cos(TAU * turn), 0])

    marks = VGroup(*(Line(way(i / 12) * (1.45 if i % 3 == 0 else 1.6), way(i / 12) * 1.75, color=theme.INK, stroke_width=8 if i % 3 == 0 else 4) for i in range(12)))
    hands = VGroup(Line(ORIGIN, way((hours % 12 + minutes / 60) / 12) * 0.95, color=theme.INK, stroke_width=14), Line(ORIGIN, way(minutes / 60) * 1.4, color=_accent(1), stroke_width=9))
    return VGroup(face, marks, hands, Dot(ORIGIN, radius=0.12, color=theme.INK))


def grid(rows, columns) -> VGroup:
    """Rows and columns of squares with their numbers at two sides, for multiplying and for the area of a rectangle."""
    rows, columns = (int(min(max(int(n), 1), 14)) for n in (rows, columns))
    area = building_area()
    side = min(area.width * 0.85 / columns, area.height * 0.82 / rows, 0.9)
    squares = VGroup(*(Square(side * 0.94, stroke_width=0).set_fill(_accent(0), 0.95 if (r + c) % 2 else 0.75).move_to([c * side, -r * side, 0]) for r in range(rows) for c in range(columns)))
    down, across = (Text(str(n), font_size=theme.BODY, color=theme.INK, font=theme.FONT) for n in (rows, columns))
    return VGroup(squares, down.next_to(squares, LEFT, buff=0.3), across.next_to(squares, DOWN, buff=0.25))


class Graph(VGroup):
    """Axes with one or more curves. Use ``point(x)`` to find places on the first curve."""

    def __init__(self, function, x_range, y_range, x_label, y_label, color, width, height, numbers=True, name=""):
        xs = np.linspace(x_range[0], x_range[1], 400)
        self.function = function
        self.labels = (str(x_label), str(y_label))
        self.curves = 0
        if y_range is None:
            with np.errstate(all="ignore"):
                ys = np.array([float(function(x)) for x in xs])
            ys = ys[np.isfinite(ys)]
            low, high = (float(ys.min()), float(ys.max())) if len(ys) else (-1.0, 1.0)
            low, high = min(low, 0.0), max(high, 0.0)
            pad = (high - low or 1) * 0.12
            y_range = (low - (pad if low < 0 else 0), high + pad)
        self.x_range, self.y_range = tuple(x_range[:2]), tuple(y_range[:2])
        steps = _nice_step(self.x_range), _nice_step(self.y_range)
        self.axes = Axes(
            x_range=[*self.x_range, steps[0]], y_range=[*self.y_range, steps[1]],
            x_length=width, y_length=height, tips=False,
            axis_config={"color": theme.MUTED, "font_size": theme.SMALL},
        )
        for axis, span, step in zip(self.axes, (self.x_range, self.y_range), steps):
            ticks = [k * step for k in range(math.ceil(span[0] / step - 1e-9), math.floor(span[1] / step + 1e-9) + 1)]
            places = max(0, -math.floor(math.log10(step) + 1e-9))
            if numbers:
                axis.add_numbers([v for v in ticks if abs(v) > 1e-9], font_size=theme.SMALL, num_decimal_places=places)
        self.curve = self.plot_on_axes(function, color or theme.ACCENTS[0])
        super().__init__(self.axes, self.curve)
        for label, end, where in ((x_label, (self.x_range[1], 0), RIGHT + DOWN), (y_label, (0, self.y_range[1]), UP)):
            if label:
                anchor = self.axes.c2p(*(np.clip(v, *r) for v, r in zip(end, (self.x_range, self.y_range))))
                mob = wrapped_text(label, theme.SMALL, 3, color=theme.MUTED, font=theme.FONT)
                self.add(mob.next_to(anchor, UP if where is UP else RIGHT, buff=0.15))
        self.named = {}  # name to function, for the inspector
        remember(self)
        if name:
            self.named[str(name)] = function
            self.add(self._name_at_end(function, name, color or theme.ACCENTS[0]))

    def _name_at_end(self, function, name, color) -> Mobject:
        """The name of a curve, next to the last place where it is inside the graph."""
        low, high = self.y_range
        inside = [x for x in np.linspace(*self.x_range, 200) if low <= float(function(x)) <= high]
        x = inside[-1] if inside else self.x_range[1]
        end = self.axes.c2p(x, float(np.clip(function(x), low, high)))
        return wrapped_text(name, theme.SMALL, 2.6, color=color, font=theme.FONT).next_to(end, RIGHT, buff=0.15)

    def plot_on_axes(self, function, color):
        low, high = self.y_range
        curve = self.axes.plot(lambda x: float(np.clip(function(x), low, high)),
                               x_range=[*self.x_range, (self.x_range[1] - self.x_range[0]) / 300],
                               color=color, stroke_width=6, use_smoothing=False)
        xs = np.linspace(*self.x_range, 601)
        with np.errstate(all="ignore"):
            ys = np.array([float(function(x)) for x in xs])
        margin = 1e-9 * (high - low)
        inside = np.isfinite(ys) & (ys >= low - margin) & (ys <= high + margin)
        if inside.any() and not inside.all():  # stop at the edge of the graph instead of running along it
            curve.clear_points()
            for run in np.split(np.arange(len(xs)), np.flatnonzero(np.diff(inside)) + 1):
                if inside[run[0]]:
                    points = [(xs[i], ys[i]) for i in run]
                    for end, i, j in ((0, run[0], run[0] - 1), (len(points), run[-1], run[-1] + 1)):
                        if 0 <= j < len(xs) and np.isfinite(ys[j]) and abs(ys[j] - ys[i]) < (high - low):  # up to the edge itself
                            edge = high if ys[j] > high else low
                            points.insert(end, (xs[i] + (xs[j] - xs[i]) * (edge - ys[i]) / (ys[j] - ys[i]), edge))
                    if len(points) > 1:
                        curve.start_new_path(self.axes.c2p(*points[0]))
                        curve.add_points_as_corners([self.axes.c2p(*p) for p in points[1:]])
        return curve

    @forgiving
    def add_curve(self, function, color=None, name=""):
        """Draw another function on the same axes and return the curve, together with its name."""
        self.curves += 1
        color = color or _accent(self.curves)
        curve = self.plot_on_axes(function, color)
        if name:
            self.named[str(name)] = function
            curve = VGroup(curve, self._name_at_end(function, name, color))
        curve.function = function
        self.add(curve)
        return curve

    @forgiving
    def meet(self, curve, color=None) -> Dot:
        """A dot where the first curve crosses another one from ``add_curve``. It knows its place: ``dot.x`` and ``dot.y``."""
        other = getattr(curve, "function", curve)
        gap = lambda x: float(self.function(x)) - float(other(x))  # noqa: E731
        xs = np.linspace(*self.x_range, 2001)
        for a, b in zip(xs, xs[1:]):
            if gap(a) == 0 or gap(a) * gap(b) < 0:
                for _ in range(40):
                    middle = (a + b) / 2
                    a, b = (a, middle) if gap(a) * gap(middle) <= 0 else (middle, b)
                dot = self.dot(a, color=color or theme.INK)
                dot.claw_crossing = True
                return remember(dot)
        raise ValueError(f"These curves do not cross between x = {self.x_range[0]:g} and {self.x_range[1]:g}.")

    def at(self, x, y):
        """Screen position of the point (x, y)."""
        return self.axes.c2p(x, y)

    def point(self, x):
        """Screen position of the curve at x."""
        return self.axes.c2p(x, float(self.function(x)))

    @forgiving
    def dot(self, x, y=None, color=None) -> Dot:
        """A dot on the curve at x, or at (x, y)."""
        dot = Dot(self.point(x) if y is None else self.at(x, y), radius=0.11, color=color or theme.ACCENTS[1])
        dot.claw_part_of = self
        dot.x, dot.y = Value(x), Value(self.function(x) if y is None else y)
        return dot

    @forgiving
    def tangent(self, x, length: float = 3.0, color=None) -> Line:
        """The tangent line at x."""
        h = (self.x_range[1] - self.x_range[0]) * 1e-4
        a, b = self.at(x - h, float(self.function(x - h))), self.at(x + h, float(self.function(x + h)))
        direction = (b - a) / np.linalg.norm(b - a)
        middle = self.point(x)
        return Line(middle - direction * length / 2, middle + direction * length / 2,
                    color=color or theme.ACCENTS[1], stroke_width=5)


def _nice_step(span) -> float:
    raw = (span[1] - span[0]) / 6
    base = 10 ** math.floor(math.log10(raw))
    return next(base * m for m in (1, 2, 5, 10) if base * m >= raw)


@forgiving
def graph(function, x_range=(-5, 5), y_range=None, x_label="", y_label="", color=None,
          width: float | None = None, height: float | None = None, numbers: bool = True, name: str = "") -> Graph:
    """Plot a Python function. The y range is chosen for you if you leave it out."""
    area = building_area()
    return Graph(function, x_range, y_range, x_label, y_label, color,
                 width or min(area.width - 1.6, 9.5), height or min(area.height - 0.9, 5.2), numbers, name)


@forgiving
def points(places, x_label="", y_label="") -> Graph:
    """Points on a coordinate plane with a line through them. Between two points it also shows how far they are apart."""
    places = sorted((float(x), float(y)) for x, y in places)
    xs, ys = [p[0] for p in places], [p[1] for p in places]
    pad = max((xs[-1] - xs[0]) * 0.25, 0.5)
    slope = [(b[1] - a[1]) / (b[0] - a[0]) if b[0] != a[0] else 0 for a, b in zip(places, places[1:])]

    def line(x):
        if len(places) == 2 or max(slope) - min(slope) < 1e-9:  # on one line, so it goes on in both directions
            return ys[0] + slope[0] * (x - xs[0])
        return float(np.interp(x, xs, ys))

    g = graph(line, x_range=(min(0, xs[0]), xs[-1] + pad), x_label=x_label, y_label=y_label)
    if len(places) == 2 and ys[0] != ys[1]:
        (x0, y0), (x1, y1) = places
        corner, start, end = (g.axes.c2p(*p) for p in ((x1, y0), (x0, y0), (x1, y1)))
        across, up = DashedLine(start, corner, color=_accent(1), stroke_width=4), DashedLine(corner, end, color=_accent(3), stroke_width=4)
        g.add(across, up, Text(_short(x1 - x0), font_size=theme.SMALL, color=_accent(1), font=theme.FONT).next_to(across, DOWN if y1 > y0 else UP, buff=0.12),
              Text(_short(abs(y1 - y0)), font_size=theme.SMALL, color=_accent(3), font=theme.FONT).next_to(up, RIGHT, buff=0.12))
    for x, y in places:
        dot = Dot(g.axes.c2p(x, y), radius=0.1, color=theme.INK)
        g.add(dot, Text(f"({_short(x)}, {_short(y)})", font_size=theme.SMALL, color=theme.INK, font=theme.FONT).next_to(dot, UP + LEFT, buff=0.08))
    return g


def _short(number: float) -> str:
    return f"{number:g}"


@forgiving
def timeline(events) -> VGroup:
    """Events in order from [("2020", "Idea"), ...]."""
    events = [(str(a), str(b)) for a, b in (events.items() if isinstance(events, dict) else events)]
    area, wide = building_area(), is_wide()
    count = max(1, len(events))
    span = area.width / count if wide else max(area.height / count, 1.5)
    marks, line_ends = VGroup(), []
    for i, (when, what) in enumerate(events):
        dot = Dot(radius=0.14, color=_accent(i)).move_to((RIGHT if wide else DOWN) * i * span)
        limit = span * 0.9 if wide else area.width * 0.7
        date = wrapped_text(when, theme.BODY, limit, color=_accent(i), font=theme.FONT, weight="BOLD")
        note = wrapped_text(what, theme.SMALL, limit, align=ORIGIN if wide else LEFT, color=theme.INK, font=theme.FONT)
        if wide:
            date.next_to(dot, UP, buff=0.3)
            note.next_to(dot, DOWN, buff=0.3)
        else:
            VGroup(date, note).arrange(DOWN, buff=0.12, aligned_edge=LEFT).next_to(dot, RIGHT, buff=0.4)
        marks.add(VGroup(dot, date, note))
        line_ends.append(dot.get_center())
    line = Line(line_ends[0], line_ends[-1], color=theme.MUTED, stroke_width=4) if len(events) > 1 else VGroup()
    group = Listed(marks, line, marks)
    group.line, group.events, group.claw_events = line, marks, events
    return group.center()


@forgiving
def compare(left_title, left_items, right_title, right_items) -> VGroup:
    """Two panels with a list each, next to each other, or stacked in tall videos."""
    parts, sides = regions(), VGroup()
    for i, (name, items) in enumerate(((left_title, left_items), (right_title, right_items))):
        width = parts["left"].width - 1.1
        head = wrapped_text(name, theme.BODY + 4, width, color=_accent(i), font=theme.FONT, weight="BOLD")
        rows = bullets(items, _accent(i), theme.SMALL if is_square() else theme.SMALL + 2, width, 0.32)
        rows.next_to(head, DOWN).shift(UP * (baseline(head) - rows.get_top()[1] - 0.45))
        sides.add(VGroup(head, rows).set_z_index(1))
    across = side_by_side()
    broad, tall = max(s.width for s in sides) + 0.9, max(s.height for s in sides) + 0.7
    for i, side in enumerate(sides):
        panel = RoundedRectangle(corner_radius=0.18, width=broad, height=tall, stroke_color=_accent(i), stroke_width=4,
                                 fill_color=theme.PANEL, fill_opacity=1)
        side.move_to(panel).align_to(panel.get_top() + DOWN * 0.35, UP)
        sides.submobjects[i] = VGroup(panel, *side)
    sides.arrange(RIGHT if across else DOWN, buff=min(1.0, parts["main"].width - 2 * broad) if across else 0.4)
    sides.left, sides.right = sides[0], sides[1]
    return sides


@forgiving
def ball(label="", radius: float = 0.6, color=None, size: float = theme.SMALL) -> VGroup:
    """A filled circle, with the label inside if it fits and above if it does not."""
    disc = Circle(radius=radius, stroke_width=0, fill_color=color or _accent(0), fill_opacity=1)
    mob, outside = None, False
    if label:
        mob = wrapped_text(label, size, 3, color=theme.BACKGROUND, font=theme.FONT, weight="BOLD")
        outside = mob.width > radius * 1.7 or mob.height > radius * 1.4
        if outside:
            mob = wrapped_text(label, size, 3, color=theme.INK, font=theme.FONT).next_to(disc, UP, buff=0.15)
        mob.set_z_index(1)
    group = Worded(disc, mob, outside)
    group.disc = disc
    return group


@forgiving
def label(mob: Mobject, content, side=DOWN, size: float = theme.SMALL, color=None) -> Mobject:
    """Text placed next to an object."""
    words = wrapped_text(content, size, 3.6, color=color or theme.INK, font=theme.FONT).next_to(mob, side, buff=0.2)
    words.claw_owner = words.claw_part_of = mob  # if there is no room on this side, it goes to another side of the same object
    return words


@forgiving
def inside(shape: Mobject, content, size: float = theme.BODY, color=None) -> Mobject:
    """Text in the middle of a shape. A colour that cannot be read there is replaced."""
    behind = interpolate_color(theme.BACKGROUND, shape.get_fill_color(), min(shape.get_fill_opacity(), 1)) if shape.has_points() else theme.BACKGROUND
    color = color or theme.INK
    if contrast(color, behind) < 2:
        color = max((theme.INK, theme.BACKGROUND), key=lambda ink: contrast(ink, behind))
    return wrapped_text(content, size, max(shape.width * 0.9, 0.8), color=color or theme.INK, font=theme.FONT).move_to(shape).set_z_index(1)


@forgiving
def fit_main(mob: Mobject, share: float = 1.0) -> Mobject:
    """Size and centre a picture for the main area without showing it, to bring its parts in one by one."""
    fit_picture(mob, regions()["main"])
    return mob.scale(share, about_point=mob.get_center())


@forgiving
def square_on(a, b, away=None, color=None, area: bool = False) -> VGroup:
    """The square built on the line from point a to point b, on the other side of the point ``away``.

    With ``area`` it shows its own area, worked out from the two points.
    """
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    side = np.array([b[1] - a[1], a[0] - b[0], 0])
    if away is not None and np.dot(side, np.array(away, dtype=float) - a) > 0:
        side = -side
    square = Polygon(a, b, b + side, a + side, color=color or _accent(0), fill_opacity=0.7)
    if not area:
        return square
    number = inside(square, _number(round(float(side @ side), 2)))  # as big as the square allows, whatever its size
    return VGroup(square, number.scale(min(0.24 * np.linalg.norm(side) / number.height, 0.6 * np.linalg.norm(side) / number.width)))


@forgiving
def fall(mob: Mobject, ground: Mobject):
    """Animation: the object drops straight down until it touches the ground. Use it inside self.play."""
    solid = getattr(mob, "solid", mob)
    return mob.animate.shift(DOWN * (solid.get_bottom()[1] - ground.get_top()[1]))


def row(*things: Mobject, gap: float = 1.4) -> VGroup:
    """Things next to each other. In tall videos they go below each other instead, except people."""
    from .figures import StickFigure

    if things and all(isinstance(t, StickFigure) for t in things):
        free = (regions()["main"].width - sum(t.width for t in things)) / max(1, len(things) - 1)
        return VGroup(*things).arrange(RIGHT, buff=max(0.3, min(gap, free - 0.4)))
    return VGroup(*things).arrange(RIGHT if _runs_across() else DOWN, buff=gap if _runs_across() else gap * 0.7)


def stack(*things: Mobject, gap: float = 0.5) -> VGroup:
    """The other direction of ``row``, for groups inside a row."""
    return VGroup(*things).arrange(DOWN if _runs_across() else RIGHT, buff=gap)


def _runs_across() -> bool:
    return runs_across()


@forgiving
def connect(a: Mobject, b: Mobject, color=None) -> Arrow:
    """An arrow from one object to another, starting and ending at their edges."""
    gap = b.get_center() - a.get_center()
    # Leave through the side with the most room between the two objects.
    free = [abs(gap[0]) - (a.width + b.width) / 2, abs(gap[1]) - (a.height + b.height) / 2]
    side = np.array([np.sign(gap[0]), 0, 0]) if free[0] >= free[1] else np.array([0, np.sign(gap[1]), 0])
    return Arrow(a.get_edge_center(side), b.get_edge_center(-side), buff=0.1, color=color or theme.MUTED, stroke_width=5,
                 max_tip_length_to_length_ratio=0.3)


@forgiving
def fit_side(mob: Mobject, side: str = "right") -> Mobject:
    """Like ``fit_main``, for the "left" or "right" half."""
    return fit_picture(mob, regions()["left" if side == "left" else "right"])
