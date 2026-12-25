"""Small layout repairs that need no AI: move a new label to the nearest free place."""

from __future__ import annotations

import functools
import inspect

import numpy as np
from manim import Mobject, config

from .geometry import Item, collide, collide_line, items_on, one_inside_other, runs_through, shared_area

_DIRECTIONS = [np.array([np.cos(a), np.sin(a), 0]) for a in np.deg2rad([270, 90, 0, 180, 315, 225, 45, 135])]
_DISTANCES = np.arange(0.15, 4.0, 0.15)
_EDGE = 0.25
_ROOM = 0.09  # a label that has to move keeps this much distance to everything else


def _moved(item: Item, shift, room: float = 0) -> Item:
    x0, y0, x1, y1 = item.box
    return Item(item.kind, item.name, (x0 + shift[0] - room, y0 + shift[1] - room, x1 + shift[0] + room, y1 + shift[1] + room))


def _inside(item: Item, limits: tuple[float, float, float, float]) -> bool:
    x0, y0, x1, y1 = item.box
    return x0 >= limits[0] and y0 >= limits[1] and x1 <= limits[2] and y1 <= limits[3]


def _is_thin(item: Item) -> bool:
    x0, y0, x1, y1 = item.box
    return min(x1 - x0, y1 - y0) < 0.2


def _places(item: Item) -> list:
    """Where a text could go, as shifts, best first. A label stays close to the object it names."""
    owner = getattr(item.mob, "claw_owner", None)
    if owner is None:
        return [d * direction for d in _DISTANCES for direction in _DIRECTIONS]
    now = item.mob.get_center()
    copy = item.mob.copy()
    return [copy.next_to(owner, np.round(direction), buff=d).get_center() - now for d in (0.1, *(_DISTANCES + 0.1)) for direction in _DIRECTIONS]


def _is_free(item: Item, texts: list[Item], boxes: list[Item], limits, solid: list[Item] = ()) -> bool:
    crosses = any(0.05 * item.area < shared_area(item, box) < 0.97 * item.area for box in boxes)
    covers = any(runs_through(shape, item) if shape.path is not None else collide_line(shape, item) if _is_thin(shape)
                 else shared_area(item, shape) > 0.2 * min(item.area, shape.area) for shape in solid)
    return _inside(item, limits) and not crosses and not covers and not any(collide(item, other) for other in texts)


def settle(new: list[Mobject], on_screen: list[Mobject], area=None) -> int:
    """Move texts in ``new`` that would overlap something or leave the area. Returns how many moved.

    ``area`` is the part of the screen for pictures. Labels stay inside it, away from the title.
    """
    w, h = config.frame_width / 2 - _EDGE, config.frame_height / 2 - _EDGE
    limits = (area.left, area.bottom - 0.12, area.right, area.top + 0.12) if area else (-w, -h, w, h)
    old, fresh = items_on(on_screen), items_on(new)
    shapes = [i for i in (*old, *fresh) if i.kind in ("shape", "box")]
    lines = [i for i in shapes if i.path is not None or _is_thin(i)]
    solid = lines + [i for i in shapes if i.path is None and not _is_thin(i) and i.mob.get_fill_opacity() > 0.3]
    texts = [i for i in old if i.kind in ("text", "tick")]
    boxes = [i for i in (*old, *fresh) if i.kind == "box"]
    moved = 0
    for item in fresh:
        if item.kind != "text":
            texts += [item] if item.kind == "tick" else []
            continue
        inside_own_box = any(b.opaque and one_inside_other(item, b) and b.area > item.area for b in boxes)
        on_purpose = item.mob.z_index > 0  # placed inside a shape with inside(), box() or ball()
        if inside_own_box or on_purpose or item.mob.get_updaters() or _is_free(item, texts, boxes, limits, lines):
            texts.append(item)
            continue
        options = _places(item)
        # First look for a place next to the picture, then accept one on top of a filled shape.
        shift = next((s for room, on in ((_ROOM, solid), (0, solid), (0, lines), (0, ())) for s in options
                      if _is_free(_moved(item, s, room), texts, boxes, limits, on)), None)
        if shift is not None:
            item.mob.shift(shift)
            item = _moved(item, shift)
            moved += 1
        texts.append(item)
    return moved


_ALIASES = {"font_size": "size", "colour": "color", "fill_color": "color", "stroke_color": "color", "max_width": "width"}


def forgiving(function):
    """Ignore keyword arguments a function does not know, instead of failing the whole video.

    Models often add harmless extras such as ``stroke_width=4``. Known synonyms are translated.
    """
    known = inspect.signature(function).parameters

    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        for name in list(kwargs):
            if name not in known:
                value = kwargs.pop(name)
                if (alias := _ALIASES.get(name)) in known:
                    kwargs.setdefault(alias, value)
        return function(*args, **kwargs)

    return wrapper
