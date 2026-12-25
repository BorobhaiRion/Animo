"""Where things are on screen. Used by the kit to fix layouts and by the inspector to check them."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from manim import (
    Axes, DecimalNumber, ManimColor, MarkupText, MathTex, Mobject, NumberLine, NumberPlane, Paragraph, Rectangle, Text, VMobject,
)
from manim.mobject.text.tex_mobject import SingleStringMathTex

TEXT_TYPES = (Text, MarkupText, Paragraph, SingleStringMathTex, DecimalNumber)
MIN_TEXT_HEIGHT = 0.17  # tallest letter, in units where the short side of the video is 8
OVERLAP = 0.12  # share of the smaller object's width and height that may overlap
EDGE = 0.08


@dataclass
class Item:
    kind: str  # "text", "tick", "box" or "shape"
    name: str
    box: tuple[float, float, float, float]
    letter: float = 0.0
    opaque: bool = False
    order: int = 0
    mob: Mobject | None = None
    path: np.ndarray | None = None  # points along an outline that is not filled, such as a curve

    @property
    def area(self) -> float:
        x0, y0, x1, y1 = self.box
        return max(x1 - x0, 1e-3) * max(y1 - y0, 1e-3)


def brightness(color) -> float:
    """Relative luminance, from 0 for black to 1 for white (WCAG)."""
    parts = np.array(ManimColor(color).to_rgb())
    return float(np.dot(np.where(parts <= 0.04045, parts / 12.92, ((parts + 0.055) / 1.055) ** 2.4), [0.2126, 0.7152, 0.0722]))


def contrast(a, b) -> float:
    """1 for two equal colours, 21 for black on white."""
    low, high = sorted((brightness(a), brightness(b)))
    return (high + 0.05) / (low + 0.05)


def outline(mob: VMobject, step: float = 0.08) -> np.ndarray:
    """Points along the drawn line of an object, close together."""
    curves = mob.points[: len(mob.points) // 4 * 4].reshape(-1, 4, 3)[:, :, :2]
    if not len(curves):
        return np.empty((0, 2))
    longest = np.linalg.norm(np.diff(curves, axis=1), axis=2).sum(axis=1).max()
    t = np.linspace(0, 1, int(np.clip(longest / step, 2, 200)))[:, None, None]
    p0, p1, p2, p3 = (curves[None, :, i] for i in range(4))
    return ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t**2 * p2 + t**3 * p3).reshape(-1, 2)


def is_visible(mob: Mobject) -> bool:
    if not isinstance(mob, VMobject) or not mob.has_points():  # a ValueTracker has points but is not drawn
        return False
    fill = getattr(mob, "get_fill_opacity", lambda: 1)()
    stroke = getattr(mob, "get_stroke_opacity", lambda: 0)() if getattr(mob, "stroke_width", 0) else 0
    return max(fill or 0, stroke or 0) > 0.05


def _bounds(members: list[Mobject]):
    points = np.concatenate([m.points for m in members])
    low, high = points.min(axis=0), points.max(axis=0)
    return float(low[0]), float(low[1]), float(high[0]), float(high[1])


def _is_upright(mob: Mobject) -> bool:
    """False for tilted rectangles, whose bounding box says little about what they cover."""
    x, y = np.array(mob.get_vertices())[:, 0], np.array(mob.get_vertices())[:, 1]
    area = abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2
    return area > 0.9 * np.ptp(x) * np.ptp(y)


def text_of(mob: Mobject) -> str:
    for attribute in ("claw_text", "original_text", "text", "tex_string"):
        value = getattr(mob, attribute, None)
        if isinstance(value, str) and value.strip():
            return " ".join(value.split())
    return str(mob.get_value()) if isinstance(mob, DecimalNumber) else "text"


def words_in(mob: Mobject) -> str:
    """Everything that can be read in a picture, except the numbers on axes."""
    return " ".join(text_of(item.mob) for item in items_on([mob]) if item.kind == "text")


def formulas_in(mobjects) -> list[str]:
    """The LaTeX of every visible formula."""
    return [m.tex_string for top in mobjects for m in top.get_family()
            if isinstance(m, MathTex) and any(is_visible(p) for p in m.get_family())]


def collect(mob: Mobject, items: list[Item], in_axes: bool, in_plane: bool) -> None:
    if isinstance(mob, TEXT_TYPES) or hasattr(mob, "claw_text"):
        members = [m for m in mob.get_family() if is_visible(m)]
        if members:
            letter = max(float(np.ptp(m.points[:, 1])) for m in members)
            items.append(Item("tick" if in_axes else "text", text_of(mob)[:40], _bounds(members), letter, order=len(items), mob=mob))
        return
    if hasattr(mob, "claw_icon"):  # one drawing, however many shapes it is made of
        members = [m for m in mob.get_family() if is_visible(m)]
        if members:
            largest = max(members, key=lambda m: m.width * m.height)
            items.append(Item("shape", f"{mob.claw_icon} picture", _bounds(members), order=len(items), mob=largest))
        return
    in_plane = in_plane or isinstance(mob, NumberPlane)
    in_axes = in_axes or isinstance(mob, (Axes, NumberLine))
    if is_visible(mob) and not in_plane:
        kind = "box" if isinstance(mob, Rectangle) and _is_upright(mob) else "shape"
        opaque = kind == "box" and mob.get_fill_opacity() > 0.6
        path = outline(mob) if kind == "shape" and mob.get_fill_opacity() < 0.05 else None
        items.append(Item(kind, type(mob).__name__, _bounds([mob]), opaque=opaque, order=len(items), mob=mob, path=path))
    for child in mob.submobjects:
        collect(child, items, in_axes, in_plane)


def overlap(a: Item, b: Item) -> tuple[float, float]:
    """Width and height of the shared rectangle."""
    w = min(a.box[2], b.box[2]) - max(a.box[0], b.box[0])
    h = min(a.box[3], b.box[3]) - max(a.box[1], b.box[1])
    return max(w, 0), max(h, 0)


def shared_area(a: Item, b: Item) -> float:
    w, h = overlap(a, b)
    return w * h


def collide(a: Item, b: Item) -> bool:
    w, h = overlap(a, b)
    width = min(a.box[2] - a.box[0], b.box[2] - b.box[0])
    height = min(a.box[3] - a.box[1], b.box[3] - b.box[1])
    return w > OVERLAP * width and h > OVERLAP * height


def collide_line(shape: Item, text: Item) -> bool:
    """True if a shape, even a thin line, clearly reaches into a text."""
    w, h = overlap(shape, text)
    return h > 0.3 * (text.box[3] - text.box[1]) and w > min(0.05, 0.5 * (shape.box[2] - shape.box[0]))


def runs_through(line: Item, text: Item, shift=(0, 0)) -> bool:
    """True if a drawn line or curve passes through a text."""
    if line.path is None:
        return False
    x0, y0, x1, y1 = text.box
    dx, dy = 0.05 * (x1 - x0), 0.12 * (y1 - y0)
    x, y = line.path[:, 0] - shift[0], line.path[:, 1] - shift[1]
    return bool(np.any((x > x0 + dx) & (x < x1 - dx) & (y > y0 + dy) & (y < y1 - dy)))


def one_inside_other(a: Item, b: Item) -> bool:
    """True if one of the two contains the other."""
    return shared_area(a, b) > 0.97 * min(a.area, b.area)


def items_on(mobjects) -> list[Item]:
    """Every visible text and shape in a list of objects, in drawing order."""
    items: list[Item] = []
    for mob in mobjects:
        collect(mob, items, False, False)
    # Manim draws by z-index first, then by order.
    items.sort(key=lambda item: item.mob.z_index)
    for order, item in enumerate(items):
        item.order = order
    return items
