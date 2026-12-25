"""Screen regions, text wrapping and fitting. Everything scales with the video shape."""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass
from statistics import median_high

from clawkit_shapes import SHAPES, parse_shape  # noqa: F401
from manim import DOWN, LEFT, ORIGIN, RIGHT, Mobject, Text, VGroup, config

MARGIN = 0.45
SHORT_SIDE = 8.0
QUALITY = {"480p": 480, "720p": 720, "1080p": 1080, "1440p": 1440, "4k": 2160}


@dataclass(frozen=True)
class Region:
    left: float
    bottom: float
    right: float
    top: float

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.top - self.bottom

    @property
    def center(self):
        return RIGHT * (self.left + self.right) / 2 - DOWN * (self.bottom + self.top) / 2

    def contains(self, point) -> bool:
        return self.left <= point[0] <= self.right and self.bottom <= point[1] <= self.top


def set_shape(shape: str = "16:9", quality: str = "480p", fps: int = 30) -> None:
    """Set the video size. The short side is always 8 units, so text keeps its size."""
    w, h = parse_shape(shape)
    pixels = QUALITY[quality]
    scale = pixels / min(w, h)
    config.pixel_width = round(w * scale / 2) * 2
    config.pixel_height = round(h * scale / 2) * 2
    config.frame_width = SHORT_SIDE * w / min(w, h)
    config.frame_height = SHORT_SIDE * h / min(w, h)
    config.frame_rate = fps


def is_wide() -> bool:
    return config.frame_width > config.frame_height * 1.2


def is_square() -> bool:
    return not is_wide() and config.frame_height < config.frame_width * 1.1


def side_by_side() -> bool:
    """True if "left" and "right" really are left and right. In tall videos they are the top and bottom half."""
    return config.frame_width > config.frame_height * 0.75


def regions() -> dict[str, Region]:
    x, y = config.frame_width / 2 - MARGIN, config.frame_height / 2 - MARGIN
    title, caption, gap = (0.95, 1.05, 0.3) if is_wide() else (0.8, 1.15, 0.25) if is_square() else (1.7, 1.9, 0.3)
    top, bottom = y - title - gap, -y + caption + gap
    parts = {
        "title": Region(-x, y - title, x, y),
        "caption": Region(-x, -y, x, -y + caption),
        "main": Region(-x, bottom, x, top),
    }
    if side_by_side():
        parts["left"] = Region(-x, bottom, -gap / 2, top)
        parts["right"] = Region(gap / 2, bottom, x, top)
    else:  # tall videos stack the two halves
        middle = (top + bottom) / 2
        parts["left"] = Region(-x, middle + gap / 2, x, top)
        parts["right"] = Region(-x, bottom, x, middle - gap / 2)
    return parts


def building_area() -> Region:
    """The space a new picture will get: the main area, or the half next to a person who presents it."""
    from . import known

    return regions()["right" if known.presenter else "main"]


def runs_across() -> bool:
    """True if things in a row should go from left to right here."""
    area = building_area()
    return is_wide() and area.width > area.height * 1.6


def fit(mob: Mobject, region: Region, grow: bool = False) -> Mobject:
    """Shrink (or grow) to the region, then centre in it."""
    if mob.width > 0 or mob.height > 0:
        scale = min(region.width / max(mob.width, 1e-6), region.height / max(mob.height, 1e-6))
        if scale < 1 or grow:
            mob.scale(scale)
    return mob.move_to(region.center)


def fit_picture(mob: Mobject, region: Region) -> Mobject:
    """Like ``fit``, but a drawing without words keeps a margin, so labels have a place."""
    from .geometry import items_on

    if any(item.kind in ("text", "tick") for item in items_on([mob])):
        return fit(mob, region)
    room = 0.5
    return fit(mob, Region(region.left + room, region.bottom + room, region.right - room, region.top - room))


def _break(content: str, per_line: int) -> list[str]:
    return textwrap.wrap(content, per_line, break_long_words=False, break_on_hyphens=False)


def _evenly(content: str, per_line: int) -> int:
    """The shortest line length that needs no extra line, so no word is left alone on the last one."""
    count = len(_break(content, per_line))
    while per_line > 5 and len(_break(content, per_line - 1)) == count:
        per_line -= 1
    return per_line


def baseline(line: Mobject) -> float:
    """Height of the line the letters stand on. Letters like "g" and "y" reach below it."""
    return float(median_high([letter.get_bottom()[1] for letter in line if letter.has_points()] or [line.get_bottom()[1]]))


def wrapped_text(content: str, size: float, max_width: float, align=ORIGIN, **style) -> Mobject:
    """Text broken into lines that fit ``max_width``. Words are never split.

    If a single word is too wide, the text gets smaller instead.
    """
    if isinstance(content, Mobject):  # say(box) means the words in the box
        from .geometry import words_in

        if not (words := words_in(content)):
            raise ValueError(f"This needs words, not a {type(content).__name__}.")
        content = words
    content = " ".join(str(content).split()) or " "
    content = re.sub(r"(?<=\d) (?=[°%€$£a-zA-Zµ]{1,3}[²³]?\b|[°%])", "\u00a0", content)  # "18 °C" stays together
    single = Text(content, font_size=size, **style)
    if single.width <= max_width:
        return single
    words = content.split(" ")
    widest = max(Text(word, font_size=size, **style).width for word in sorted(words, key=len)[-3:])
    if widest > max_width:
        size *= max_width / widest * 0.98
        single = Text(content, font_size=size, **style)
        if single.width <= max_width:
            return single
    # Widths are estimated per line, then corrected if a line still turns out too wide.
    per_line = _evenly(content, max(len(max(words, key=len)), int(len(content) * max_width / single.width)))
    pitch = Text("Ágjy", font_size=size, **style).height * 1.12
    while True:
        lines = []
        for index, line in enumerate(_break(content, per_line)):
            # The leading "H" sits on the baseline. It lines the rows up and is then dropped.
            probe = Text("H" + line, font_size=size, **style)
            probe.shift(DOWN * (index * pitch + probe[0].get_bottom()[1]))
            lines.append(VGroup(*probe.submobjects[1:]))
        if per_line <= 4 or all(line.width <= max_width * 1.001 for line in lines):
            break
        per_line -= 1
        if per_line < len(max(words, key=len)):
            break
    group = VGroup(*lines)
    for mob in lines:
        mob.align_to(group, LEFT) if tuple(align) == tuple(LEFT) else mob.set_x(0)
    if group.width > max_width:
        group.scale(max_width / group.width)
    group.claw_text = group.text = content  # like a normal Text object
    return group.center()
