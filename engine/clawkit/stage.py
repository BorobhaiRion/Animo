"""A stage for things that stand, move and change. Places are words, such as "inside mountain" or "left".

People and models are good at saying where something belongs and bad at coordinates. So a scene only says
"above bank", and this file works out the numbers: nothing overlaps by accident, nothing leaves the screen, and
when something new comes, the others make room.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import partial

import numpy as np
from manim import (
    DOWN, LEFT, ORIGIN, PI, RIGHT, UP, Arrow, Circle, Create, CurvedArrow, Dot, Ellipse, FadeIn, FadeOut, Flash, ImageMobject, LaggedStart, Line, ManimColor, Mobject, MoveAlongPath, Polygon, Rectangle, RegularPolygon, ReplacementTransform, Rotate, Square,
    Text, Triangle, VGroup, Wiggle, interpolate_color, linear, there_and_back,
)

from clawkit_words import SIZES, colour_in, drawing_for, is_shape, scenery_for

from . import film, known, numbers, sound, theme, works
from .cast import Character, cast_in, who
from .geometry import contrast
from .icons import icon
from .layout import fit_picture, regions, wrapped_text

_CELLS = {"left": (-1, 0), "right": (1, 0), "middle": (0, 0), "center": (0, 0), "top": (0, 1), "bottom": (0, -1), "top left": (-1, 1), "top right": (1, 1),
          "bottom left": (-1, -1), "bottom right": (1, -1)}
_BESIDE = {"left of": LEFT, "right of": RIGHT, "next to": RIGHT, "above": UP, "over": UP, "below": DOWN, "under": DOWN, "on": UP}
_WITHIN = ("inside", "in", "in front of", "behind", "around")
_MARKS = re.compile(r"\b(shadow|spot|patch|stain|mark|crater|hole)s?\b")  # they lie on something, and do not stand on top of it
_ORGANS = {"brain": 0.8, "head": 0.8, "eye": 0.75, "mouth": 0.65, "throat": 0.5, "lung": 0.36, "heart": 0.36, "chest": 0.36, "stomach": 0.12, "gut": 0.05}  # how high they are in a body, from the middle to the top
# These drawings look to the left. Somebody who goes to the right turns around first.
_LOOKS_LEFT = frozenset(
    "dog cat guide-dog service-dog poodle horse cow ox water-buffalo bison pig boar ram ewe goat camel two-hump-camel llama giraffe elephant mammoth rhinoceros hippopotamus mouse rat rabbit chipmunk beaver hedgehog kangaroo badger "
    "turkey rooster chicken duck swan flamingo dodo parrot dove bird goose eagle turtle sauropod t-rex whale spouting-whale dolphin fish tropical-fish shark shrimp snail bug ant honeybee tadpole leopard tiger zebra deer skunk unicorn "
    "automobile taxi bus trolleybus minibus ambulance fire-engine police-car delivery-truck articulated-lorry tractor motorcycle motor-scooter bicycle locomotive railway-car sport-utility-vehicle pickup-truck ship motor-boat speedboat "
    "helicopter person-running person-walking person-biking horse-racing submarine".split())
_SHADOW = ManimColor("#4B5563")
_SHAPES = {"circle": Circle, "sphere": Circle, "orb": Circle, "ball": Circle, "dot": Circle, "square": Square, "box": Rectangle, "rectangle": Rectangle, "triangle": Triangle, "ellipse": Ellipse, "oval": Ellipse,
           "pool": Ellipse, "blob": Ellipse, "lump": Ellipse, "line": Line, "ring": Circle, "pipe": Rectangle, "tube": Rectangle, "hose": Rectangle, "stick": Rectangle, "wall": Rectangle, "wire": Line, "cable": Line, "rope": Line, "string": Line, "block": Rectangle, "cube": Square, "sheet": Rectangle, "layer": Rectangle, "skin": Rectangle, "sensor": Rectangle, "metal": Rectangle, "iron": Rectangle, "steel": Rectangle, "surface": Rectangle, "panel": Rectangle, "pentagon": partial(RegularPolygon, 5), "hexagon": partial(RegularPolygon, 6), "octagon": partial(RegularPolygon, 8),
           "honeycomb": partial(RegularPolygon, 6), "hive": partial(RegularPolygon, 6), "arrow": Arrow,
           "artery": Rectangle, "arteries": Rectangle, "vein": Rectangle, "vessel": Rectangle}
_MIXED = {"pink": "#F29CB7", "brown": "#9A6840", "grey": "#9AA5AE", "gray": "#9AA5AE", "white": "#F4F1EA", "black": "#5C6570"}


def _colour(word: str | None):
    """A colour word in the tones of the style, or None."""
    where = {"red": 3, "blue": 0, "yellow": 1, "green": 2, "purple": 4, "orange": 5}.get(word or "")
    return theme.ACCENTS[where] if where is not None else ManimColor(_MIXED[word]) if word in _MIXED else None


def _paint(drawing: Mobject, color) -> Mobject:
    """The same drawing in another colour. Light and dark parts stay lighter and darker."""
    for part in drawing.family_members_with_points():
        bright = sum(part.get_fill_color().to_rgb()) / 3
        part.set_fill(interpolate_color(color, ManimColor("#FFFFFF" if bright > 0.6 else "#000000"), min(0.45, abs(bright - 0.6))), part.get_fill_opacity())
    return drawing


def _dye(thing: Mobject, color) -> None:
    """Somebody gets another shirt or another fur. Skin, hair and eyes stay."""
    for somebody in cast_in([thing]):
        main = max((p for p in somebody.parts if somebody.kind != "person" or p in somebody.clothes), key=lambda p: p.width * p.height).get_fill_color().to_rgb()
        for part in somebody.parts:
            now = part.get_fill_color().to_rgb()
            if np.linalg.norm(now - main) < 0.3:
                part.set_fill(interpolate_color(color, ManimColor("#000000"), float(np.clip((main - now).mean(), 0, 0.4))), 1)


@dataclass
class Actor:
    name: str
    thing: Mobject  # the drawing, without its words
    group: VGroup  # the drawing and its words
    size: float
    where: str
    of: str = ""
    words: tuple[float, float] | None = None  # width and height of the words below it
    squeeze: float = 1.0  # smaller, to fit inside something
    flat: float = 0.0  # height divided by width, for ground, water and roads that become as wide as what stands on them
    stretch: float = 1.0  # how much wider
    turned: bool = False  # it looks to the other side than the artist drew it
    look: str = ""  # the word it was drawn from
    label: str = ""  # its words
    quiet: bool = False  # there is no room for its words
    came: int = 0  # the step in which it came
    seen: int = 0  # the step in which it last did something
    many: bool = False  # several of them, in rows
    dim: bool = False  # it steps back, because the sentence is about something else
    close: bool = False  # it touches what it stands next to, like a nail on a magnet
    beside: bool = False  # the words stand at the side and not below
    spot: np.ndarray = field(default_factory=lambda: ORIGIN.copy())
    scale: float = 1.0


_NEAR = re.compile(r"^(?:very |right |just )?(?:touching|closer to|close to|connected to|connecting to|attached to|at end of|end of|near to|towards?|facing|holding|leaning on|up to)\b")


def _split(place: str, names) -> tuple[str, str]:
    """"inside the mountain" becomes ("inside", "mountain") if there is a mountain."""
    text = re.sub(r"\b(the|a|an|side|part|of the screen)\b", " ", str(place).lower())
    text = " ".join(text.replace("_", " ").replace("-", " ").split())
    text = _NEAR.sub("next to", text)
    for name in sorted(names, key=len, reverse=True):
        if match := re.fullmatch(rf"(.*?)\s*\b{re.escape(name.lower())}s?", text):
            how = match[1].strip() or "on"
            how = {"on top of": "on", "at top of": "on", "in middle of": "inside", "in center of": "inside", "in centre of": "inside", "to left of": "left of", "to right of": "right of", "beside": "next to", "beneath": "below", "underneath": "below",
                   "within": "inside", "into": "inside", "to": "next to", "at": "next to", "near": "next to", "from": "next to", "through": "inside"}.get(how, how)
            if how not in _BESIDE and how not in _WITHIN:  # "coming out of", "flowing down"
                how = "above" if re.search(r"\b(out|up|top|over|rising)\b", how) else "below" if re.search(r"\b(down|bottom|falling|under)\b", how) else "next to"
            return how, name
    text = text.replace("upper", "top").replace("lower", "bottom").replace("centre", "middle")
    words = [w for w in ("top", "bottom", "left", "right", "middle", "center") if re.search(rf"\b{w}\b", text)]
    cell = " ".join(w for w in words if w not in ("middle", "center")) or "middle"
    return (cell if cell in _CELLS else "middle"), ""


def shape(words: str, color=None):
    """"red circle" as a shape, or None if the words name no simple shape."""
    kind = next((c for w, c in _SHAPES.items() if re.search(rf"\b{w}s?\b", words.lower())), None)
    if kind is None:
        return None
    if color is None:
        color = _colour(colour_in(words)) or theme.ACCENTS[0]
    said = set(words.lower().split())
    if kind is Arrow:
        return Arrow(LEFT, RIGHT, buff=0, color=color, stroke_width=8)
    if said & {"pipe", "tube", "hose", "pipes", "tubes", "artery", "arteries", "vein", "veins", "vessel", "vessels"}:  # an outline that something can flow through
        return VGroup(Rectangle(width=3, height=0.7, stroke_width=0).set_fill(color, 0.35), Line([-1.5, 0.35, 0], [1.5, 0.35, 0], color=color, stroke_width=6),
                      Line([-1.5, -0.35, 0], [1.5, -0.35, 0], color=color, stroke_width=6))
    made = kind(width=0.35, height=3) if said & {"stick", "wall"} else kind(width=2, height=1.1) if kind in (Rectangle, Ellipse) else kind()
    if kind is Line or "ring" in words.lower().split():
        return made.set_stroke(color, 8)
    return made.set_fill(color, 1).set_stroke(color, 2)


def _scenery(kind: str, color=None) -> VGroup:
    """A wide strip of water, ground, sky or road."""
    if kind == "water":
        top = [[x, 1 + 0.09 * np.sin(x * 3.2), 0] for x in np.linspace(-3.4, 3.4, 60)]
        body = Polygon(*top, [3.4, -1, 0], [-3.4, -1, 0], stroke_width=0).set_fill(color or theme.ACCENTS[0], 0.72)
        lines = VGroup(*(Line([x, y, 0], [x + 0.9, y, 0], stroke_width=3, color=interpolate_color(color or theme.ACCENTS[0], ManimColor("#FFFFFF"), 0.45))
                         for x, y in ((-2.7, 0.35), (0.6, 0.2), (-1.2, -0.35), (1.7, -0.45))))
        return VGroup(body, lines)
    if kind == "ground":
        return VGroup(Rectangle(width=6.8, height=1.5, stroke_width=0).set_fill(color or ManimColor("#9A6840"), 1),
                      Rectangle(width=6.8, height=0.35, stroke_width=0).set_fill(theme.ACCENTS[2], 1).shift(UP * 0.9))
    if kind == "road":
        return VGroup(Rectangle(width=6.8, height=1.0, stroke_width=0).set_fill(ManimColor("#5B636B"), 1),
                      *(Rectangle(width=0.7, height=0.1, stroke_width=0).set_fill(ManimColor("#F4F1EA"), 1).shift(RIGHT * x) for x in (-2.6, -1.3, 0, 1.3, 2.6)))
    return VGroup(Rectangle(width=6.8, height=3.2, stroke_width=0).set_fill(color or ManimColor("#8CCBEA"), 1))


class Stage:
    def __init__(self, scene):
        self.scene = scene
        self.actors: dict[str, Actor] = {}
        self.step = 0
        self._waiting: list[Actor] = []  # added, but not shown yet
        self._also: dict[str, str] = {}  # water that turned into ice is also called ice
        self._upright = False
        self._height = 1.0  # more, if something has risen or sunk, so that people see the way it went
        self._board: Mobject | None = None  # a chart or formula that takes the whole stage
        self._links: dict[tuple[str, str], VGroup] = {}
        self.free_fall = False  # with it, the top and the bottom of the stage stay where they are, so people see how far something falls
        self.free_way = False  # the same for the left and the right side: a car that drives alone really gets from one side to the other
        self._ringed: set[str] = set()  # groups that stand in a ring, with lines between them
        self._film = scene.film
        self._came_close = -1  # the step in which the camera came closer. Once for each sentence is enough
        self._heard: dict[str, int] = {}  # sounds of drawings, and the step in which they were heard
        self._looked: set[frozenset] = set()  # what it has seen from close by. The same way in and out again would only be restless

    # -- who is there --------------------------------------------------------------------

    def add(self, name: str, drawing=None, at: str = "middle", size: str = "medium", words: str = "", count: int = 1) -> Actor:
        """Something new. ``drawing`` is a word for a colour drawing, a simple shape such as "red circle", or a finished picture.
        With ``count`` there are several of them, in rows."""
        name = str(name).lower().strip()
        if name in self.actors:
            return self.actors[name]
        thing = drawing if isinstance(drawing, Mobject) else self._draw(str(drawing or name), count < 5)
        if isinstance(thing, Arrow) and (way := re.search(r"\b(up|down)(?:wards?)?\b|pointing (?:to the )?(left)", f"{drawing} {at}".lower())):
            thing.rotate({"up": PI / 2, "down": -PI / 2}.get(way[1], PI))
        if count > 1:
            even = [n for n in range(3, count) if count % n == 0 and n >= count // n and n <= 3 * (count // n)]  # six are three and three
            across = count if count <= 5 else even[0] if even else int(np.ceil(np.sqrt(count * 1.8)))
            thing = VGroup(*(thing.copy() for _ in range(min(count, 40)))).arrange_in_grid(cols=across, buff=0.25 * thing.width)
        if isinstance(drawing, str) and scenery_for(drawing):  # wide things look small if only their longer side counts
            size = {"tiny": "small", "small": "medium", "medium": "large"}.get(size, "huge")
        length = (float(size) if isinstance(size, (int, float)) else SIZES.get(str(size).lower(), SIZES["medium"])) * (min(3.0, 1 + 0.4 * (count - 1)) if count > 1 else 1)
        if getattr(thing, "claw_words", False):  # as many letters as there are, all of the same height
            length = max(length, min(6.0, 0.28 * thing.claw_words))
        if getattr(thing, "claw_card", False):
            length = max(thing.width, thing.height) * 0.85  # words are read, so a card has one size
        thing.scale(length / max(thing.width, thing.height, 1e-6))
        group, area = self._with_words(thing, words, length)
        where, of = self._between(name, at) or _split(at, list(self.actors))
        if where == "on" and _MARKS.search(f"{name} {drawing}".lower()) and not self.actors[of].flat:
            where = "inside"
        if where in ("inside", "in", "on") and of in self.actors and getattr(self.actors[of].thing, "claw_card", False):
            where = "below"  # a card is full of its own words
        actor = Actor(name, thing, group, length, where, of, area, flat=thing.height / thing.width if thing.__dict__.get("claw_scenery") else 0.0, many=count > 1, look=str(drawing) if isinstance(drawing, str) else "", label=str(words), came=self.step, seen=self.step)
        self.actors[name] = actor
        self._slip_between(actor)
        self._stand_out(actor)
        self._waiting.append(actor)
        return actor

    @staticmethod
    def _with_words(thing: Mobject, words: str, length: float) -> tuple[VGroup, tuple[float, float] | None]:
        if not words or not known.labels:
            return VGroup(thing), None
        text = wrapped_text(str(words), theme.SMALL, max(2.4, length * 1.2), color=theme.INK, font=theme.FONT)
        return VGroup(thing, text), (text.width, text.height)

    @staticmethod
    def _draw(words: str, lively: bool = True):
        if lively and who(words):  # people and animals can move
            return Character(words)
        if kind := scenery_for(words):
            made = _scenery(kind, _colour(colour_in(words)))
            made.claw_scenery = kind
            return made
        name = drawing_for(words)
        if name is None and is_shape(words):
            return shape(words)
        color, picture = _colour(colour_in(words)), icon(name or words)
        return picture if color is None or not hasattr(picture, "picture") else _paint(picture, color)

    def _stand_out(self, actor: Actor) -> None:
        """Blue dots in blue water would be invisible, so they become light. White words on a yellow face become dark."""
        host = self.actors.get(actor.of)
        if host is None or actor.where not in _WITHIN:
            return
        parts = sorted(host.thing.family_members_with_points(), key=lambda p: -p.width * p.height)
        somebody = next(iter(cast_in([host.thing])), None)
        if somebody:  # what is behind it is a shirt or a fur. The normal words can be read on all of them
            parts = sorted(somebody.clothes or somebody.parts, key=lambda p: -p.width * p.height)
        if len(actor.group) > 1 and parts and not somebody:
            behind = parts[min(1, len(parts) - 1)].get_fill_color() if parts[0].get_fill_opacity() > 0.5 else theme.BACKGROUND
            actor.group[1].set_color(max((theme.INK, theme.BACKGROUND), key=lambda c: contrast(c, behind)))
        if any(hasattr(m, "claw_icon") for m in actor.thing.get_family()):
            return
        if "shadow" in f"{actor.name} {actor.look}".lower():  # a red shadow would be something else
            actor.thing.set_color(_SHADOW)
            return
        its = [p.get_fill_color().to_rgb() for p in parts if p.width * p.height >= 0.2 * parts[0].width * parts[0].height]  # a line has no height
        near = lambda colour: min(np.linalg.norm(colour.to_rgb() - i) for i in its)  # noqa: E731
        if near(max(actor.thing.family_members_with_points(), key=lambda p: p.width * p.height).get_fill_color()) < 0.35:
            choices = (theme.INK, theme.ACCENTS[3], theme.ACCENTS[1], theme.BACKGROUND)
            actor.thing.set_color(next((c for c in choices if near(c) > 0.5), max(choices, key=near)))

    def _between(self, name: str, at: str) -> tuple[str, str] | None:
        """ "between the Sun and the Earth" or "between plates": the place in the middle of two things."""
        found = re.match(r"(?:(?:in )?between|touching|connecting|connected to) (?:the )?(.+?)(?: and (?:the )?(.+))?$", str(at).lower().strip())
        if found and not found[2] and "between" not in str(at).lower():
            return None
        if not found:
            return None
        one, two = (next((a for a in self.actors.values() if a.name == n != name), None) for n in found.groups())
        if two is None:
            both = [a for a in self.actors.values() if a.name != name and a.name.startswith(re.sub(r"s$", "", found[1]))]
            one, two = both if len(both) == 2 else (None, None)
        if one is None or two is None:
            return None
        for a, b in ((one, two), (two, one)):
            if b.of == a.name and b.where in _BESIDE:  # b stood next to a, and now next to the new one
                b.of = name
                return b.where, a.name
        for a, b in ((one, two), (two, one)):  # one of them has the middle for itself, so the place is at its side
            if a.where == "middle" and not a.of and not b.of and b.where != "middle":
                return {"top": "above", "bottom": "below"}.get(b.where, "left of" if "left" in b.where else "right of"), a.name
        return "middle", ""

    def _slip_between(self, actor: Actor) -> None:
        """A fire below a balloon that stands on the ground is between the two, and not under the ground.
        Somebody right of a safe that is inside a bank stands outside, right of the bank."""
        seen = {actor.name}
        while actor.where not in (*_WITHIN, "on") and (host := self.actors.get(actor.of)) and host.where in _WITHIN and host.of in self.actors and host.of not in seen:
            seen.add(actor.of)
            actor.of = host.of
        upper = self.actors.get(actor.of)
        if upper and actor.where in ("below", "under") and upper.where in ("on", "above", "over") and upper.of in self.actors and upper.of != actor.name:
            actor.where, actor.of = "on", upper.of
            upper.where, upper.of = "above", actor.name

    @staticmethod
    def card(words: str) -> Mobject:
        """A tidy card with a name, for something that nobody could draw."""
        from .parts import box

        made = box(words)
        made.claw_card = True
        return made

    @staticmethod
    def number(words: str) -> Mobject:
        """A number or a few words as big as a drawing."""
        words = str(words)
        made = wrapped_text(words, theme.TITLE, 7 if len(words) > 24 else 20, color=theme.INK, font=theme.FONT, weight="BOLD")
        made.claw_words = min(24, len(words))
        return made

    def _get(self, name: str) -> Actor | None:
        name = str(name).lower().strip()
        name = self._also.get(name, name)
        found = self.actors.get(name) or next((a for n, a in self.actors.items() if n in name or name in n), None)
        if found:
            found.seen = self.step
        return found

    # -- where they stand ------------------------------------------------------------------

    def _arrange(self) -> None:
        """Work out a place for everybody: the largest scale at which all of it fits. Words keep their readable size."""
        area = regions()["main"]
        if not self._upright and area.height > area.width:  # in a tall video, left and right may become top and bottom
            lying = self._largest(area)[0]
            self._upright = True
            self._upright = self._largest(area)[0] > 1.1 * lying
        scale, spots, half, low, top = self._largest(area)
        middle = (low + top) / 2
        if self.free_fall:
            tall = (top - low)[1]
            wish = max((_CELLS[a.where][1] for a in self.actors.values() if not a.of and a.where in _CELLS), key=abs, default=0)  # where somebody stands who is at the top or the bottom
            both = {_CELLS[a.where][1] for a in self.actors.values() if not a.of and a.where in _CELLS} >= {1, -1}
            middle[1] -= 0 if both else wish * (area.height - tall) / 2
        if self.free_way and not self._upright:
            sides = {_CELLS[a.where][0] for a in self.actors.values() if not a.of and a.where in _CELLS and not a.flat}
            if len(sides) == 1:
                middle[0] -= sides.pop() * (area.width - (top - low)[0]) / 2
        for a in self.actors.values():
            a.scale, a.spot = scale * a.squeeze, spots[a.name] - middle + np.array([*area.center[:2], 0])
            if self.free_way and a.flat and not a.of and a.where in ("bottom", "top"):  # the road is there from one side to the other
                a.spot[0], a.stretch = area.center[0], max(a.stretch, 0.97 * area.width / (a.size * a.scale))

    def _largest(self, area) -> tuple:
        # A few small things alone would look lost, so they are drawn bigger.
        room = min(((5.0 if a.many else 2.8) / a.size for a in self.actors.values()), default=1)
        scale = max(1.0, min(3.0, room))
        while True:
            spots, half = self._spots(scale, area)
            low = np.min([spots[n] - half[n] for n in spots], axis=0)
            top = np.max([spots[n] + half[n] for n in spots], axis=0)
            if ((top - low)[0] <= area.width and (top - low)[1] <= area.height) or scale < 0.2:
                return scale, spots, half, low, top
            scale *= 0.94

    def _spots(self, scale: float, area) -> tuple[dict, dict]:
        actors = list(self.actors.values())
        for a in actors:
            a.squeeze, a.stretch, a.beside, a.quiet = 1.0, 1.0, self._in_a_tower(a), False
        half = {a.name: self._half(a, scale) for a in actors}
        spots: dict[str, np.ndarray] = {}
        wide, high = max(3.2, area.width * 0.33) * scale, max(2.0, area.height * 0.33) * scale * self._height
        by_cell: dict[str, list[Actor]] = {}
        for a in actors:
            if a.of not in self.actors or a.of == a.name:
                by_cell.setdefault(a.where if a.where in _CELLS else "middle", []).append(a)
        for cell, members in by_cell.items():
            x, y = _CELLS[cell]
            if self._upright and x and not y:
                x, y = 0, -1.4 * x
            gap = 0.4 * scale
            rows: list[list[Actor]] = [[]]
            for a in members:  # like words on paper: what does not fit goes into the next row
                if rows[-1] and sum(2 * half[m.name][0] + gap for m in [*rows[-1], a]) > area.width:
                    rows.append([])
                rows[-1].append(a)
            level = y * high + (sum(2 * max(half[a.name][1] for a in r) + gap for r in rows) - gap) / 2
            for r in rows:
                tall = max(half[a.name][1] for a in r)
                left = x * wide - (sum(2 * half[a.name][0] for a in r) + gap * (len(r) - 1)) / 2
                for a in r:
                    spots[a.name] = np.array([left + half[a.name][0], level - tall, 0])
                    left += 2 * half[a.name][0] + gap
                level -= 2 * tall + gap
        rest = [a for a in actors if a.name not in spots]
        for _ in range(len(rest) + 1):
            for key in dict.fromkeys((a.of, a.where) for a in rest if a.of in spots and a.name not in spots):
                self._around(key, [a for a in rest if (a.of, a.where) == key], half, spots, scale)
        for a in rest:
            spots.setdefault(a.name, np.zeros(3))
        self._push_apart(spots, half)
        self._spread(spots, half)
        return spots, half

    def _spread(self, spots: dict, half: dict) -> None:
        """A road or the ground at the bottom reaches from one side to the other, below everybody."""
        for a in self.actors.values():
            others = [n for n in spots if n != a.name]
            if not a.flat or a.of or a.where not in ("bottom", "top") or not others:
                continue
            low, high = min((spots[n] - half[n])[0] for n in others), max((spots[n] + half[n])[0] for n in others)
            free = all(abs(spots[n][1] - spots[a.name][1]) >= half[n][1] + half[a.name][1] or n in {o.name for o in self.actors.values() if o.of == a.name} for n in others)
            if free:
                spots[a.name][0] = (high + low) / 2
                if high - low > 2 * half[a.name][0]:
                    a.stretch *= (high - low) / (2 * half[a.name][0])
                    half[a.name][0] = (high - low) / 2

    @staticmethod
    def _half(a: Actor, scale: float) -> np.ndarray:
        """Half of the width and height that the drawing and its words need."""
        grow = a.size * scale * a.squeeze / max(a.thing.width, a.thing.height, 1e-6)
        w, h = a.thing.width * grow, a.thing.height * grow
        if a.thing.__dict__.get("claw_words"):  # a 4 and a 5 next to each other are not 45
            w += 0.7 * h if a.thing.claw_words < 6 else 0.5
        if a.flat:
            w, h = a.size * scale * a.squeeze * a.stretch, a.size * scale * a.squeeze * a.flat
        if a.words and a.quiet:
            return np.array([w / 2, h / 2, 0])
        if a.words and a.beside:  # the drawing stays in the middle, so both sides need the space
            w, h = w + 2 * (a.words[0] + 0.15), max(h, a.words[1])
        elif a.words:
            w, h = max(w, a.words[0]), h + a.words[1] + 0.12
        return np.array([w / 2, h / 2, 0])

    def _in_a_tower(self, a: Actor) -> bool:
        """Things above each other need height, and there is little of it in a wide video. Their words go to the side."""
        area = regions()["main"]
        if area.width < 1.4 * area.height or a.where in _WITHIN:
            return False
        upright = ("above", "over", "below", "under", "on", "top", "bottom")
        host = self.actors.get(a.of)
        if host and not host.flat and sum(o.of == a.of and o.where == a.where for o in self.actors.values()) > 1:
            return False  # next to each other they need width
        return a.where in upright or any(o.of == a.name and o.where in upright for o in self.actors.values()) or (
            a.where == "middle" and any(o.where in ("top", "bottom") for o in self.actors.values()))

    def _around(self, key: tuple[str, str], members: list[Actor], half: dict, spots: dict, scale: float) -> None:
        """Everybody with the same relation to the same thing shares the space there in a row."""
        of, where = key
        host, gap = self.actors[of], 0.25 * scale
        centre, anchor = spots[of].copy(), half[of]
        if where in _WITHIN:
            if host.words and not host.quiet and host.beside:
                anchor = anchor - np.array([host.words[0] + 0.15, 0, 0])
            elif host.words and not host.quiet:  # inside means inside the drawing, not on its words
                centre[1] += (host.words[1] + 0.12) / 2
                anchor = anchor - np.array([0, (host.words[1] + 0.12) / 2, 0])
            total = sum(2 * half[a.name][0] for a in members) + gap * (len(members) - 1)
            if total > 2 * anchor[0] and any(a.words for a in members):  # words as wide as what they stand in would hide it
                for a in members:
                    a.quiet = True
                    half[a.name] = self._half(a, scale)
                total = sum(2 * half[a.name][0] for a in members) + gap * (len(members) - 1)
            if where in ("inside", "in"):
                shrink = min(1.0, 1.1 * anchor[0] / total, *(1.0 * anchor[1] / (2 * half[a.name][1]) for a in members))  # about half of it, so it is clearly inside
                for a in members:
                    a.squeeze = shrink
                    half[a.name] = self._half(a, scale)
                total = sum(2 * half[a.name][0] for a in members) + gap * (len(members) - 1)
            x = centre[0] - total / 2
            organs = _ORGANS if host.look and drawing_for(host.look) == "person-standing" else {}
            for a in members:
                high = next((h for w, h in organs.items() if w in f"{a.name} {a.look}".lower()), 0)
                spots[a.name] = np.array([x + half[a.name][0], centre[1] + high * anchor[1], 0])
                x += 2 * half[a.name][0] + gap
            return
        side = _BESIDE[where]
        if self._upright and side[0]:
            side = UP if side[0] < 0 else DOWN
        if side[1]:  # above or below: next to each other
            if where == "on" and host.flat:
                needed = sum(2 * half[a.name][0] for a in members) + gap * (len(members) + 1)
                host.stretch = max(1.0, needed / (host.size * scale * host.squeeze))
                half[of] = self._half(host, scale)
            x = centre[0] - (sum(2 * half[a.name][0] for a in members) + gap * (len(members) - 1)) / 2
            for a in members:
                sinks = 0.8 * half[a.name][1] if where == "on" and host.thing.__dict__.get("claw_scenery") == "water" else 0  # things float in water, not on top of it
                away = anchor[1] + half[a.name][1] + (-sinks if where == "on" else gap)
                spots[a.name] = np.array([x + half[a.name][0], centre[1] + side[1] * away, 0])
                x += 2 * half[a.name][0] + gap
        else:  # left or right: one after the other
            reach = anchor[0]
            for a in members:
                gap = 0.05 if a.close else 0.7 * scale
                spots[a.name] = centre + side * (reach + half[a.name][0] + gap)
                reach += 2 * half[a.name][0] + gap

    def _related(self, a: str, b: str) -> bool:
        """True if one of them is meant to be inside, behind or in front of the other, or to float in it."""
        for one, other in ((a, b), (b, a)):
            if self.actors[one].of == other and self.actors[one].where == "on" and self.actors[other].thing.__dict__.get("claw_scenery") == "water":
                return True
        for one, other in ((a, b), (b, a)):
            seen, now = set(), self.actors[one]
            while now.of in self.actors and now.name not in seen:
                seen.add(now.name)
                if now.where not in _WITHIN:
                    break
                if now.of == other:
                    return True
                now = self.actors[now.of]
        return False

    def _push_apart(self, spots: dict, half: dict) -> None:
        names = list(spots)
        for _ in range(60):
            moved = False
            for i, a in enumerate(names):
                for b in names[i + 1:]:
                    if self._related(a, b):
                        continue
                    apart = spots[b] - spots[a]
                    near = any(self.actors[x].close and self.actors[x].of == y for x, y in ((a, b), (b, a)))
                    over = half[a] + half[b] + (0 if near else 0.12) - np.abs(apart)
                    if over[0] <= 1e-6 or over[1] <= 1e-6:
                        continue
                    axis = 0 if over[0] <= over[1] else 1
                    step = np.zeros(3)
                    step[axis] = (over[axis] / 2 + 1e-3) * (1 if apart[axis] >= 0 else -1)
                    spots[a] = spots[a] - step
                    spots[b] = spots[b] + step
                    moved = True
            if not moved:
                return

    def _place(self, a: Actor, target: VGroup) -> VGroup:
        """The group at its new size and place."""
        thing = target[0]
        for somebody in cast_in([thing]):
            somebody.at_rest()
        if a.flat:
            thing.stretch_to_fit_width(a.size * a.scale * a.stretch).stretch_to_fit_height(a.size * a.scale * a.flat)
        else:
            thing.scale(a.size * a.scale / max(thing.width, thing.height, 1e-6))
        if a.words:
            target[1].set_opacity(0 if a.quiet else 1).scale_to_fit_height(a.words[1]).next_to(thing, RIGHT if a.beside else DOWN, buff=0.15 if a.beside else 0.12)
            if a.beside or a.quiet:
                return target.shift(a.spot - thing.get_center())
        return target.move_to(a.spot)

    # -- what the audience sees -----------------------------------------------------------------

    def show(self) -> None:
        """Bring in everybody who was added. The others make room."""
        new, self._waiting = self._waiting, []
        if self._board is not None:
            board, self._board = self._board, None
            self.scene.play(FadeOut(board), *self._film.whole(0.5), run_time=0.5)
        if not self.actors:
            return
        self._arrange()
        gone = self._wipe_away(new)
        if gone:
            self.scene.play(*(FadeOut(m) for m in gone), run_time=0.5)
        moves = []
        for a in self.actors.values():
            if a in new:
                self._place(a, a.group)
            else:
                target = self._place(a, a.group.copy())
                if np.linalg.norm(target.get_center() - a.group.get_center()) > 0.03 or abs(target.width - a.group.width) > 0.03:
                    moves.append(_to(a.group, target))
        for a in new:
            if a.where == "behind":
                a.group.set_z_index(-1)
            elif a.thing.__dict__.get("claw_scenery") == "water":
                a.thing.set_z_index(1)  # what floats in it is seen through the water
            elif a.where in _WITHIN and a.of in self.actors:
                a.group.set_z_index(2)
        links = [self._link_moves(k) for k in self._links]
        first = len(new) == len(self.actors) and len(new) > 1 and not any(a.of or a.flat for a in new)
        if first and self._film.view.whole:  # the story opens close to the first one, and steps back while the others arrive
            self._film.open_on(new[0].group)
        shots = self._film.whole(0.8 if moves else 0.6 + 0.4 * len(new))
        if moves:
            self.scene.play(*moves, *[m for m in links if m], *shots, run_time=0.8)
            shots = []
        if new:
            arrivals = (film.enter(a.group, drawing_for(a.look), quiet=bool(a.flat or a.of or a.many or getattr(a.thing, "claw_card", False))) for a in new)
            time = 0.7 + 0.45 * len(new)
            for i, a in enumerate(new):
                drawing, when = drawing_for(a.look), time * 0.4 * i / (1 + 0.4 * (len(new) - 1))
                self.scene.hear(film.sign(drawing), when)
                self._hear_it(drawing, when + 0.3)
            self.scene.play(LaggedStart(*arrivals, lag_ratio=0.4, run_time=time), *shots)

    def _hear_it(self, drawing: str | None, after: float = 0.0) -> None:
        """The sound that belongs to a drawing, once in a video, and only two in one sentence."""
        own = sound.of(drawing)
        if own and own not in self._heard and sum(step == self.step for step in self._heard.values()) < 2:
            self._heard[own] = self.step
            self.scene.hear(own, after)

    def alive(self, seconds: float) -> list:
        """While people read, a few things keep moving a little."""
        if hasattr(self._board, "claw_alive") and seconds >= 1:
            return self._board.claw_alive(seconds)
        if self._board is not None or seconds < 1:
            return []
        moving = [(a, how) for a in self.actors.values() if not a.many and not a.of and (how := film.life(drawing_for(a.look))) and not any(o.of == a.name for o in self.actors.values()) and not any(a.name in k for k in self._links)]
        return [film.Alive(a.thing, how, seconds) for a, how in moving[:4]]

    def can_drift(self) -> bool:
        """Tables and formulas are read and not watched, so the camera keeps still."""
        return not known.in_world and (bool(self.actors) or any(hasattr(self._board, name) for name in ("claw_go", "claw_trip", "claw_events", "columns", "slices")))

    def _closer(self, *things, most: float = 1.6, time: float = 1.3) -> list:
        """The camera comes closer to what happens now. In the same sentence it only moves again if that would be outside the picture."""
        if len(self.actors) < 2 or self._came_close == self.step and self._film.sees(things):
            return []
        those = frozenset(map(id, things))
        if those in self._looked:
            return [] if self._film.sees(things) else self._film.whole(time)
        self._looked.add(those)
        self._came_close = self.step
        return self._film.on(things, most, time)

    def focus(self, *names: str) -> None:
        """The sentence is about these. Everybody else becomes pale and stays where they are, so people see at once what matters."""
        about = {a.name for n in names if (a := self.actors.get(str(n).lower().strip()))}
        for _ in range(3):  # what they stand in or on belongs to them, and so does what is inside them
            about |= {a.of for a in self.actors.values() if a.name in about and a.of in self.actors} | {a.name for a in self.actors.values() if a.of in about and a.where in _WITHIN}
        moves = []
        for a in self.actors.values():
            pale = bool(about) and a.name not in about and not a.flat
            if pale != a.dim:
                a.dim = pale
                moves.append(a.group.animate.fade(0.62 if pale else 1 - 1 / 0.38))  # the second one takes the first one back exactly
        if moves:
            self.scene.play(*moves, run_time=0.4)

    def _wipe_away(self, new: list[Actor]) -> list[Mobject]:
        """If everything would get too small, those leave who have done nothing for the longest time, as on a blackboard."""
        gone = []
        while len(self.actors) > 2 and min(a.scale / max(a.squeeze, 1e-6) for a in self.actors.values()) < 0.5:
            idle = [a for a in self.actors.values() if a not in new and a.seen < self.step and not any(o.of == a.name for o in self.actors.values())]
            if not idle:
                break
            old = min(idle, key=lambda a: (a.seen, -a.came))  # who has been in the story for long is its subject
            gone += [old.group, *(self._links.pop(k) for k in list(self._links) if old.name in k)]
            del self.actors[old.name]
            self._arrange()
        return gone

    def move(self, name, to: str) -> None:
        """Somebody goes to another place. If it was inside or on something, that relation ends. Several names in a list go at the same time."""
        names = [name] if isinstance(name, str) else list(name)
        going = [a for n in names if (a := self._get(n))]
        for a in going:
            self._send(a, to)
        if going:
            before = {a.name: a.group.get_center()[0] for a in going}
            self._arrange()
            self._look_ahead([(a, a.spot[0] - before[a.name]) for a in going])
            goals = {o.name: self._place(o, o.group.copy()) for o in self.actors.values()}
            both = [m for a in going for m in (a.group, goals[a.name])] + [goals[a.of] for a in going if a.of in goals]
            shots = self._closer(*both, most=1.45, time=1.6) or ([] if self._film.sees(both) else self._film.whole(1.6))
            for a in going:
                self.scene.hear("hop" if drawing_for(a.look) in film._HOPS else "whoosh")
                self._hear_it(drawing_for(a.look))
            moves = [film.travel(o.group, goals[o.name], drawing_for(o.look), _to, o.thing) if o in going else _to(o.group, goals[o.name]) for o in self.actors.values()]
            self.scene.play(*moves, *[m for k in self._links if (m := self._link_moves(k))], *shots, run_time=1.6)

    def _look_ahead(self, ways: list[tuple[Actor, float]]) -> None:
        """A dog that runs to the right looks to the right."""
        turning = [a for a, way in ways if abs(way) > 0.5 and not a.many and not cast_in([a.thing]) and drawing_for(a.look) in _LOOKS_LEFT and a.turned != (way > 0)]
        for a in turning:
            a.turned = not a.turned
        if turning:
            self.scene.play(*(a.thing.animate.flip() for a in turning), run_time=0.35)

    def _send(self, a: Actor, to: str) -> None:
        """The new place of somebody, before it is drawn."""
        for o in self.actors.values():  # what stood on it or hung below it stays where it is
            if o.of == a.name and o.where in ("on", "above", "over", "below", "under"):
                o.where, o.of = (a.where, a.of) if a.of else (a.where if a.where in _CELLS else "middle", "")
        before = a.where
        a.where, a.of = self._between(a.name, to) or _split(to, [n for n in self.actors if n != a.name])
        if a.where in ("top", "bottom") and not a.of and before in _CELLS and _CELLS[before][0]:  # it falls straight down
            a.where = f"{a.where} {'left' if _CELLS[before][0] < 0 else 'right'}"
        a.close, host = False, self.actors.get(a.of)
        if host and a.where == "next to" and a.spot is not None:  # it stops at the side from which it comes, and does not jump over it
            a.where = "left of" if a.spot[0] < host.spot[0] else "right of"
        if host and not host.flat and a.where in ("on", "next to") and not re.search(r"\b(on|top|next|near|beside)\b", str(to).lower()):
            a.where, a.close = "left of" if a.spot[0] < host.spot[0] else "right of", True  # a nail that goes to a magnet touches it, and does not climb on top
        self._slip_between(a)
        if a.where in ("top", "bottom") and len(self.actors) > 1 and not self.free_fall:
            self._height = 1.9

    def paint(self, name: str, colour: str) -> None:
        """Somebody gets another colour."""
        a, color = self._get(name), _colour(colour_in(colour) or colour)
        if a is None or color is None:
            return
        new = a.thing.copy()
        if cast_in([new]):
            _dye(new, color)
        elif any(hasattr(m, "claw_icon") for m in new.get_family()) or len(new.family_members_with_points()) > 3:
            _paint(new, color)
        else:
            new.set_color(color)
        self.scene.hear("swish")
        self.scene.play(a.thing.animate.become(new), *self._closer(a.group), run_time=1.1)

    def turn(self, name: str, drawing, words: str = "") -> None:
        """Somebody becomes something else in the same place."""
        a = self._get(name)
        if a is None:
            return
        thing = drawing if isinstance(drawing, Mobject) else self._draw(str(drawing))
        thing.scale(a.size / max(thing.width, thing.height, 1e-6))
        named_after_itself = a.label.lower() == a.look.lower()  # a green apple that becomes red is no longer called green
        if a.label and not words and isinstance(drawing, str) and (named_after_itself or not set(a.look.lower().split()) & set(drawing.lower().split())):
            words = drawing[:1].upper() + drawing[1:]  # water that becomes ice is called ice. A door that opens is still the same
        a.label, a.look = words or a.label, str(drawing) if isinstance(drawing, str) else ""
        group, a.words = self._with_words(thing, a.label, a.size)
        if isinstance(drawing, str) and drawing.lower() not in self.actors:
            self._also[drawing.lower().strip()] = a.name
        old, old_thing, a.thing, a.group, a.dim = a.group, a.thing, thing, group, False
        self._arrange()
        self._place(a, group)
        self.scene.hear("become")
        self._hear_it(drawing_for(a.look), 0.7)
        film.become(self.scene, old, group, old_thing, thing, self._closer(a.group, most=1.7, time=0.55))

    def resize(self, name: str, factor: float) -> None:
        a = self._get(name)
        if a:
            a.size *= max(factor, 0.85) if getattr(a.thing, "claw_card", False) else factor  # words have to stay readable
            self._arrange()
            self.scene.hear("whoosh")
            self.scene.play(*[_to(o.group, self._place(o, o.group.copy())) for o in self.actors.values()], *self._film.whole(), run_time=1.2)

    def grow(self, name: str) -> None:
        self.resize(name, 1.5)

    def shrink(self, name: str) -> None:
        self.resize(name, 0.6)

    def leave(self, name: str) -> None:
        a = self._get(name)
        if a is None:
            return
        gone = [k for k in self._links if a.name in k]
        links = [self._links.pop(k) for k in gone]
        del self.actors[a.name]
        self.scene.hear("leave")
        self.scene.play(film.go_away(a.group, drawing_for(a.look)), *[FadeOut(link) for link in links], *self._film.whole(0.7), run_time=0.7)

    def board(self, picture: Mobject) -> Mobject:
        """A chart, a graph or a formula takes the whole stage. Everybody else leaves."""
        self.actors.clear()
        self._links.clear()
        self._waiting.clear()
        if back := self._film.whole(0.7):
            self.scene.play(*back)
        events, before = getattr(picture, "claw_events", None), getattr(self._board, "claw_events", None)
        if events and before and len(events) > len(before) and events[:len(before)] == before:  # the timeline goes on
            old, self._board = self._board, picture
            fit_picture(picture, regions()["main"])
            stay = len(before)
            self.scene.play(*(ReplacementTransform(a, b) for a, b in zip(old.events, picture.events)), *([ReplacementTransform(old.line, picture.line)] if len(old.line.points) else [Create(picture.line)]), run_time=0.8)
            self.scene.hear("tick")
            self.scene.play(*(FadeIn(e) for e in picture.events[stay:]), *self._film.on([*picture.events[max(0, stay - 1):]], 1.5, 0.9, 0.9), run_time=0.9)
            return picture
        sides, there = getattr(picture, "claw_sides", None), getattr(self._board, "claw_sides", None)
        if sides and sides == there:  # the same two sides, but one pushes harder now
            old, self._board = self._board, picture
            fit_picture(picture, regions()["main"])
            works.change_sides(self.scene, old, picture)
        else:
            self._board = self.scene.show(picture)
        if hasattr(picture, "claw_placed"):
            picture.claw_placed()
        if sides:
            works.bounce(self.scene, picture)
        return picture

    def light_up(self, label: str) -> None:
        """One bar of the chart stands out, and the others step back. The chart stays. In a round trip, the way from that place to the next one."""
        if hasattr(self._board, "claw_go"):  # one of the ready-made ways to explain, at its next moment
            number = int(label) if str(label).isdigit() else 0
            for things, most in getattr(self._board, "claw_aim", lambda n: [])(number):
                if shot := self._film.on(things, most, 1.1, 0.92) if things else self._film.whole(1.1):
                    self.scene.hear("near")
                    self.scene.play(*shot)
            self.scene.hear(f"note{number % 6}")
            self._board.claw_go(self.scene, number)
            return
        if hasattr(self._board, "claw_rows") or hasattr(self._board, "claw_series"):
            numbers.mark(self.scene, self._board, label)
            return
        if hasattr(self._board, "slices"):
            lit = next((i for i, name in enumerate(self._board.claw_data) if name.lower() == str(label).lower()), None)
            if lit is not None:
                self.scene.play(*(s.animate.set_opacity(1 if i == lit else 0.35) for i, s in enumerate(self._board.slices)), run_time=0.7)
            return
        if hasattr(self._board, "claw_trip"):
            works.go(self.scene, self._board, label)
            return
        columns, data = getattr(self._board, "columns", None), list(getattr(self._board, "claw_data", {}))
        chosen = next((i for i, name in enumerate(data) if name.lower() == str(label).lower()), None)
        if columns is None or chosen is None:
            return
        self.scene.hear(f"note{chosen % 6}")
        self.scene.play(*self._film.on([columns[chosen]], 1.3, 0.8, 0.95), *(c.animate.set_fill(theme.ACCENTS[1], 1) if i == chosen else c.animate.set_fill(theme.ACCENTS[0], 0.45) for i, c in enumerate(columns)), run_time=0.8)
        self.scene.play(Flash(columns[chosen].get_top(), color=theme.ACCENTS[1], line_length=0.22, num_lines=12, flash_radius=0.3), run_time=0.8)

    def point_out(self, *numbers: str) -> None:
        """The numbers in a chart that the caption talks about become big for a moment."""
        family = self._board.get_family() if self._board is not None else []
        if found := [m for m in family if isinstance(m, Text) and m.text.strip() in numbers]:
            self.scene.play(*(m.animate(rate_func=there_and_back).scale(1.9) for m in found[:3]), run_time=1.6)

    def connect_all(self, name: str) -> int:
        """Lines between all of a group, for example everybody shakes hands with everybody. Returns the number of lines."""
        a = self._get(name)
        items = list(a.thing) if a and a.many else []
        if len(items) < 2 or len(items) > 12 or a.name in self._ringed:
            return 0
        self._ringed.add(a.name)
        ring = VGroup(*(i.copy() for i in items))
        radius = max(1.0, len(items) * 0.28) * max(items[0].width, items[0].height) * 0.95
        for i, item in enumerate(ring):
            angle = np.pi / 2 - 2 * np.pi * i / len(items)
            item.move_to(radius * np.array([np.cos(angle), np.sin(angle), 0]))
        a.size = max(a.size, SIZES["huge"])
        a.thing, before = VGroup(*items), a.group
        measure, a.thing = a.thing, ring
        self._arrange()
        target = self._place(a, VGroup(ring, *(m.copy() for m in before[1:])))
        a.thing = measure
        others = [_to(o.group, self._place(o, o.group.copy())) for o in self.actors.values() if o is not a]
        self.scene.play(*others, *(m for k in self._links if (m := self._link_moves(k))), *(_to(o, t) for o, t in zip([*items, *before[1:]], [*target[0], *target[1:]])), run_time=1.2)
        lines = VGroup(*(Line(items[i].get_center(), items[j].get_center(), color=theme.ACCENTS[1], stroke_width=4)
                         for i in range(len(items)) for j in range(i + 1, len(items)))).set_z_index(-1)
        self.scene.play(LaggedStart(*(Create(line) for line in lines), lag_ratio=0.25, run_time=min(4.0, 0.8 + 0.3 * len(lines))))
        a.thing = VGroup(lines, *items)  # from now on the lines belong to them and go where they go
        words = list(before[1:])
        self.scene.remove(before, lines, *items, *words)
        a.group = VGroup(a.thing, *words)
        self.scene.add(a.group)
        return len(lines)

    def spin(self, name: str) -> None:
        """Once around itself, like the Earth or a wheel."""
        if a := self._get(name):
            self.scene.hear("whoosh")
            self._hear_it(drawing_for(a.look))
            self.scene.play(Rotate(a.thing, angle=-2 * PI, about_point=a.thing.get_center(), rate_func=linear), *self._closer(a.group), run_time=3)

    def shake(self, name: str) -> None:
        if a := self._get(name):
            self.scene.hear("rattle")
            self.scene.play(Wiggle(a.thing, scale_value=1.08, rotation_angle=0.03 * np.pi, run_time=1.2), *self._closer(a.group, time=1.2))

    def glow(self, name: str) -> None:
        if a := self._get(name):
            around = max(a.thing.width, a.thing.height) / 2
            self.scene.hear("chime")
            self._hear_it(drawing_for(a.look), 0.2)
            self.scene.play(a.thing.animate(rate_func=there_and_back, run_time=1).scale(1.12),
                            Flash(a.thing, color=theme.ACCENTS[1], line_length=0.22, num_lines=14, flash_radius=around + 0.12, run_time=1), *self._closer(a.group, time=1.0))

    def connect(self, one: str, other: str, words: str = "") -> None:
        """An arrow from one to the other. It stays, also when they move."""
        a, b = self._get(one), self._get(other)
        if a is None or b is None or a is b or (a.name, b.name) in self._links:
            return
        link = self._make_link(a, b)
        self._links[a.name, b.name] = link
        self.scene.hear("tick")
        self.scene.play(Create(link), *self._closer(a.group, b.group, time=0.9), run_time=0.9)

    def _make_link(self, a: Actor, b: Actor, place=lambda actor: actor.group) -> Arrow:
        start, end = place(a), place(b)
        way = end.get_center() - start.get_center()
        way = way / max(np.linalg.norm(way), 1e-6)
        first, last = _edge(start, way), _edge(end, -way)
        others = [place(o) for o in self.actors.values() if o is not a and o is not b]
        if abs(way[0]) > 0.8 and any(_in_the_way(o, first, last) and not _in_the_way(o, start.get_center(), start.get_center()) for o in others):
            first, last = start.get_top() + UP * 0.1, end.get_top() + UP * 0.1
            room = regions()["main"].top - max(first[1], last[1])  # not up into the title
            bend = np.clip(4 * np.arctan(2 * room / np.linalg.norm(last - first)), 0.3, PI / 2.2)
            return CurvedArrow(first, last, angle=-np.sign(way[0]) * bend, color=theme.MUTED, stroke_width=4, tip_length=0.2)  # over it
        return Arrow(_edge(start, way) + way * 0.1, _edge(end, -way) - way * 0.1, buff=0, color=theme.MUTED, stroke_width=4, max_tip_length_to_length_ratio=0.3, tip_length=0.2)

    def _link_moves(self, key):
        a, b = self.actors.get(key[0]), self.actors.get(key[1])
        if a is None or b is None:
            return None
        return _to(self._links[key], self._make_link(a, b, lambda actor: self._place(actor, actor.group.copy())))

    @staticmethod
    def _way_out(a: Actor, to: str) -> Line:
        """From somebody to a side of the screen, for gas that rises or water that runs away. Without a side it goes to where there is more room."""
        area, start, said = regions()["main"], a.thing.get_center(), str(to).lower()
        x, y = next(((x, y) for word, (x, y) in {"left": (-1, 0), "right": (1, 0), "up": (0, 1), "top": (0, 1), "above": (0, 1), "down": (0, -1), "bottom": (0, -1), "below": (0, -1)}.items() if word in said),
                    (1 if start[0] <= area.center[0] else -1, 0))
        end = np.array([(area.right if x > 0 else area.left) if x else start[0], (area.top if y > 0 else area.bottom) if y else start[1], 0])
        return Line(start, end if np.linalg.norm(end - start) > 0.5 else start + 1.5 * np.array([x, y, 0]))

    def flow(self, one: str, other: str, what: str = "") -> None:
        """Small things travel from one to the other. ``what`` is a word for them, such as "coin", or "red dots"."""
        a, b = self._get(one), self._get(other)
        if a is None or a is b:
            return
        path = self._way_out(a, other) if b is None else Line(a.thing.get_center(), b.thing.get_center())
        small = drawing_for(what) if what and not is_shape(what) else None
        small = None if small == "light-beam" else small  # a beam would have to point the right way
        color = next((c for w in re.findall(r"[a-z]+", str(what).lower()) if (c := _colour(w)) is not None), theme.ACCENTS[1])
        one = icon(small, height=0.42) if small else Dot(radius=0.1, color=color)
        if self.scene.travels is not None:
            start, end = path.get_start(), path.get_end()
            way = (end - start) / max(np.linalg.norm(end - start), 1e-6)
            if b is None:
                start = _edge(a.thing, way)
            elif np.linalg.norm(_edge(b.thing, -way) - _edge(a.thing, way)) > 1:  # else there is no room between them
                start, end = _edge(a.thing, way), _edge(b.thing, -way)
            self.scene.travels += [one.copy().move_to(start + (end - start) * t) for t in (0.1, 0.3, 0.5, 0.7, 0.9)]
        travellers = [one.copy().move_to(path.get_start()) for _ in range(5)]
        for t in travellers:
            t.set_z_index(3)
        self.scene.hear("stream")
        self.scene.play(LaggedStart(*(MoveAlongPath(t, path, rate_func=linear) for t in travellers), lag_ratio=0.22, run_time=2.4), *self._closer(a.group, b.group if b else path))
        gets = [film.arrive(b.thing)] if b and not b.flat and not b.many else []
        self.scene.play(*(FadeOut(t, scale=0.3) for t in travellers), *gets, run_time=0.45)


def _to(group: Mobject, target: Mobject):
    """Animate to a changed copy. Photos cannot be morphed, so they only move and change size."""
    if any(isinstance(m, ImageMobject) for m in group.get_family()):
        return group.animate.scale(target.width / max(group.width, 1e-6)).move_to(target.get_center())
    group.generate_target()
    group.target.become(target)
    from manim import MoveToTarget

    return MoveToTarget(group)


def _in_the_way(mob: Mobject, start: np.ndarray, end: np.ndarray) -> bool:
    """A line from start to end goes through the thing."""
    room = np.array([mob.width, mob.height]) * 0.45
    return any(all(abs(start + (end - start) * t - mob.get_center())[:2] < room) for t in np.linspace(0, 1, 15))


def _edge(mob: Mobject, way: np.ndarray) -> np.ndarray:
    """Where a line in this direction leaves the box around the thing."""
    w, h = max(mob.width, 1e-3) / 2, max(mob.height, 1e-3) / 2
    reach = min(w / abs(way[0]) if abs(way[0]) > 1e-6 else 1e9, h / abs(way[1]) if abs(way[1]) > 1e-6 else 1e9)
    return mob.get_center() + way * reach
