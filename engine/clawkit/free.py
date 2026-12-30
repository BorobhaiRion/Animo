"""For scenes that the AI writes freely: all of Manim, and a box of things it cannot draw itself.

Nothing here decides what a scene looks like. ``FreeScene`` only keeps new things on the screen, and says when one drawing hides another.
"""

from __future__ import annotations

import re
from types import SimpleNamespace

import manim
import numpy as np
from manim import DOWN, LEFT, PI, RIGHT, UP, Animation, Arc, Dot, FadeIn, FadeOut, Mobject, Rectangle, Transform, VGroup, config, linear
from manim.mobject.mobject import _AnimationBuilder

from clawkit_words import drawing_for, is_shape, scenery_for

from . import film, known, theme
from .cast import cast_in
from .geometry import is_visible
from .layout import regions, wrapped_text
from .scene import _ENTRANCES, ClawScene
from .tidy import forgiving

FEELS = ("happy", "sad", "scared", "angry", "surprised", "proud", "in love", "sleepy", "calm")


def _point(place) -> np.ndarray:
    return place.get_center() if isinstance(place, Mobject) else np.array([*np.asarray(place, dtype=float)[:3], 0, 0])[:3]


def _color(color, usual):
    from .stage import _colour

    return usual if color is None else (_colour(color.lower()) or color) if isinstance(color, str) else color


def _wall(words: str) -> VGroup | None:
    """A wall of bricks. There is a drawing of one brick only, and a grey stick is no wall."""
    from clawkit_words import colour_in

    if not re.search(r"\b(wall|brick wall)s?$", words.lower().strip()):
        return None
    color, bricks = _color(colour_in(words), "#B5533C"), VGroup()
    for row in range(8):
        for x in ((0, 1) if row % 2 else (-0.25, 0.5, 1.25)):
            wide = 0.94 if row % 2 or x == 0.5 else 0.44
            bricks.add(Rectangle(width=wide, height=0.34, stroke_width=0).set_fill(color, 1 if (row + int(2 * x)) % 3 else 0.82).move_to([x, row * 0.4, 0]))
    return bricks


@forgiving
def draw(words, height: float = 2.0, name: str = "", color=None, lively: bool = True) -> VGroup:
    """A colour drawing of an everyday thing, such as "red car", with its name below it if there is one. ``words`` can also name a simple shape."""
    from .stage import Stage

    words = str(words)
    said = f"{color} {words}" if isinstance(color, str) and not color.startswith("#") else words
    if re.fullmatch(r"(blue )?water", words.lower().strip()):  # a drop is easier to recognise than a flat strip
        said = "droplet"
    picture = _wall(said) or Stage._draw(said, lively)
    if getattr(picture, "claw_card", False) or not (hasattr(picture, "picture") or drawing_for(said) or is_shape(said) or scenery_for(said) or len(picture) > 9):
        picture = wrapped_text(words, theme.BODY, 4, color=_color(color, theme.ACCENTS[1]), font=theme.FONT, weight="BOLD")  # nobody has drawn this, so it is a word that people can read
    else:
        picture.scale(float(height) / max(picture.height, picture.width * 0.6, 1e-6))
    picture.move_to([0, 0, 0])
    made = VGroup(picture)
    if name:
        made.add(wrapped_text(str(name), theme.SMALL, max(2.4, picture.width * 1.3), color=theme.INK, font=theme.FONT).next_to(picture, DOWN, buff=0.15))
    made.claw_drawn = words
    return made


@forgiving
def face(thing: Mobject, feels: str = "happy") -> Mobject:
    """Eyes and a mouth on a drawing, or another mood for the ones it has. Animals and people have a face already."""
    from .story import _alive, _face, _photo

    if cast := cast_in([thing]):
        for somebody in cast:
            somebody.feel(feels, at_once=somebody.time == 0)
            somebody.time or somebody.at_rest()
        return thing
    head = thing[0] if getattr(thing, "claw_drawn", None) else thing
    if _photo(head) or (getattr(thing, "claw_drawn", None) and (name := drawing_for(thing.claw_drawn)) and _alive(name)):
        return thing
    new = _face(feels if feels in FEELS else "calm", 0.5 * min(head.width, head.height)).move_to(head.get_center() + UP * 0.03 * head.height)
    if old := getattr(thing, "claw_face", None):
        old.become(new)
    else:
        thing.add(new)
        thing.claw_face = new
    return thing


@forgiving
def crowd(words, count: int = 8, inside: Mobject | None = None, height: float = 0.4, color=None) -> VGroup:
    """Many small ones of the same thing, spread out evenly but not in rows: in the middle, or inside something."""
    count, random = max(1, min(int(count), 40)), np.random.default_rng(3)
    wide, tall = (inside.width * 0.68, inside.height * 0.62) if inside is not None else (5.0, 2.6)
    across = max(1, min(count, round(np.sqrt(count * wide / max(tall, 1e-6)))))
    down = -(-count // across)
    size = min(float(height), 0.85 * wide / across, 0.85 * tall / down)
    known_thing = drawing_for(str(words)) or is_shape(str(words))
    one = draw(words, size, color=color, lively=count < 5) if known_thing and str(words).lower() not in ("dot", "dots") else VGroup(Dot(radius=size / 2, color=_color(color, theme.ACCENTS[1])))  # many small things that nobody can draw are dots
    middle, made = _point(inside) if inside is not None else np.zeros(3), VGroup()
    for i in range(count):
        row, column = divmod(i, across)
        here = min(across, count - row * across)
        spot = np.array([(column - (here - 1) / 2) * wide / across, ((down - 1) / 2 - row) * tall / down, 0])
        made.add(one.copy().move_to(middle + spot + 0.16 * np.array([wide / across, tall / down, 0]) * random.uniform(-1, 1, 3) * [1, 1, 0]))
    made.claw_inside = inside
    return made


class Triangle(manim.Triangle):
    """Manim's triangle, which also understands a width and a height like all other shapes. Models often write that."""

    def __init__(self, width=None, height=None, **kwargs):
        for name in ("angle", "side_length", "base", "radius"):
            kwargs.pop(name, None)
        super().__init__(**kwargs)
        if width is not None:
            self.stretch_to_fit_width(float(width)).stretch_to_fit_height(float(height if height is not None else width))


@forgiving
def ground(kind: str = "grass") -> VGroup:
    """A strip along the bottom of the picture, for things to stand on: grass, sand, water, road, snow or floor."""
    from .stage import _colour

    colors = {"sand": "#E6C98F", "road": "#5B636B", "street": "#5B636B", "snow": "#E8F1F8", "floor": "#9A6840", "wood": "#9A6840", "soil": "#7A5230", "rock": "#7C7F86"}
    color = _colour("blue") if kind in ("water", "sea") else colors.get(kind, _colour("green"))
    strip = Rectangle(width=config.frame_width, height=0.5, stroke_width=0).set_fill(color, 1)
    strip.move_to([0, regions()["main"].bottom, 0], aligned_edge=DOWN).set_z_index(-2)
    made = VGroup(strip)
    made.claw_ground = True
    return made


class _Journey(Animation):
    """Small things travel from one place to another, one after the other, and are gone at the end."""

    def __init__(self, things: VGroup, start, end, run_time: float = 2.0, grows: float = 0.0, **kwargs):
        self.start, self.way, self.grows = start, end - start, grows
        self.size = [max(t.width, t.height, 1e-6) for t in things]
        self.seen = [[(p, p.get_fill_opacity(), p.get_stroke_opacity()) for p in t.family_members_with_points()] for t in things]
        super().__init__(things, run_time=run_time, rate_func=linear, introducer=True, remover=True, **kwargs)

    def interpolate_mobject(self, alpha: float) -> None:
        count = len(self.mobject)
        for i, thing in enumerate(self.mobject):
            t = np.clip(alpha * 1.9 - 0.9 * i / max(count - 1, 1), 0, 1)
            thing.scale(self.size[i] * (1 + self.grows * t) / max(thing.width, thing.height, 1e-6)).move_to(self.start + self.way * t)
            strong = min(1.0, 6 * t, 6 * (1 - t))
            for part, fill, stroke in self.seen[i]:
                part.set_fill(opacity=fill * strong, family=False).set_stroke(opacity=stroke * strong, family=False)


def _edge(place, toward) -> np.ndarray:
    """Where a way from the middle of something leaves it, so that nothing travels across the drawing itself."""
    middle, way = _point(place), _point(toward) - _point(place)
    if not isinstance(place, Mobject) or np.linalg.norm(way) < 1e-6:
        return middle
    share = min((half / abs(w) for half, w in ((place.width / 2, way[0]), (place.height / 2, way[1])) if abs(w) > 1e-6), default=0)
    return middle + way * min(share, 0.45)


def waves(start, end, color=None, count: int = 5, run_time: float = 2.0) -> Animation:
    """Sound, light or shaking on its way: curved lines that run from one place to another."""
    a, b = _edge(start, end), _edge(end, start)
    turn = np.arctan2(*(b - a)[1::-1])
    lines = VGroup(*(Arc(radius=0.55, start_angle=-PI / 3.2, angle=2 * PI / 3.2, stroke_width=7, color=_color(color, theme.ACCENTS[0])).rotate(turn) for _ in range(max(1, min(int(count), 12)))))
    return _Journey(lines, a, b, run_time=run_time, grows=0.35)


def stream(start, end, what="", color=None, count: int = 7, run_time: float = 2.0) -> Animation:
    """Dots, or small drawings such as "yellow bolt", that run from one place to another."""
    a, b = _edge(start, end), _edge(end, start)
    count = max(1, min(int(count), 20))
    if what and not isinstance(what, str):
        what = ""
    one = draw(what, 0.45) if what and what not in ("dot", "dots") else Dot(radius=0.12, color=_color(color, theme.ACCENTS[1]))
    return _Journey(VGroup(*(one.copy() for _ in range(count))), a, b, run_time=run_time)


class _Swap(Animation):
    """One drawing becomes another. Their shapes would melt into a mess, so one gets small and the other grows in its place."""

    def __init__(self, mob: Mobject, goal: Mobject, **kwargs):
        self.old, self.goal, self.new = mob.copy(), goal, False
        super().__init__(mob, **kwargs)

    def interpolate_mobject(self, alpha: float) -> None:
        t = self.rate_func(alpha)
        source = self.old if t < 0.5 else self.goal
        self.mobject.become(source.copy().scale(max(0.05, abs(2 * t - 1))) if t < 1 else self.goal.copy())
        if t >= 1:
            self.mobject.claw_drawn = getattr(self.goal, "claw_drawn", None)


class _Sway(Animation):
    """There and back again, so it ends where it began."""

    def __init__(self, mob, path, run_time: float = 1.0, **kwargs):
        self.path, self.now = path, np.zeros(3)
        super().__init__(mob, run_time=run_time, rate_func=linear, **kwargs)

    def interpolate_mobject(self, alpha: float) -> None:
        there = np.array(self.path(min(max(alpha, 0), 1)), dtype=float)
        self.mobject.shift(there - self.now)
        self.now = there


def shake(mob: Mobject, run_time: float = 1.0) -> Animation:
    return _Sway(mob, lambda t: 0.13 * np.sin(t * 14 * PI) * (1 - t) * RIGHT, run_time)


def hop(mob: Mobject, times: int = 2, run_time: float = 1.0) -> Animation:
    return _Sway(mob, lambda t: 0.5 * abs(np.sin(t * PI * int(times))) * UP, run_time)


def grow(mob: Mobject, factor: float = 1.5):
    """Bigger or smaller, with its feet where they are."""
    return mob.animate.scale(float(factor), about_edge=DOWN)


def paint(mob: Mobject, color):
    """The same thing in another colour. Its face and its name stay as they are."""
    from .stage import _paint

    goal, color = mob.copy(), _color(color, theme.ACCENTS[0])
    part = goal[0] if getattr(mob, "claw_drawn", None) else goal
    _paint(part, color)
    return mob.animate.become(goal)


def _follow(thing: Mobject):
    """A speech bubble goes where its speaker goes."""
    last = [thing.get_top()]

    def go(bubble: Mobject) -> None:
        now = thing.get_top()
        bubble.shift(now - last[0])
        last[0] = now

    return go


class FreeScene(ClawScene):
    """A scene in which everything is allowed. ``title``, ``say``, ``wipe`` and ``shout`` help, and ``play`` keeps things on the screen."""

    def setup(self) -> None:
        super().setup()
        self._loud: Mobject | None = None
        self._hidden: set[frozenset] = set()

    def _wait_until(self, moment: float) -> None:
        """While people read, the drawings live a little instead of standing still."""
        left = moment - self.time
        there = [m for m in self.mobjects if getattr(m, "claw_drawn", None) and not cast_in([m]) and m in self._drawn() and not getattr(m, "updaters", None)]
        if left > 0.9 and there and self._loud is None:
            self._waits = True
            super(ClawScene, self).play(*(film.Alive(m, film.life(drawing_for(m.claw_drawn)) or "breathe", left) for m in there[:4]))
            self._waits = False
        else:
            super()._wait_until(moment)

    def play(self, *animations, **kwargs) -> None:
        animations, along = tuple(self._in_place(a) for a in animations), []
        busy = {id(a.mobject) for a in self._flatten(animations) if getattr(a, "mobject", None) is not None}
        for a in self._flatten(animations):
            if isinstance(a, Mobject):
                self._keep_in(a)
            elif isinstance(a, _AnimationBuilder):
                self._beside(a.mobject.target, a.mobject)
                self._keep_in(a.mobject.target, a.mobject)
                along += self._take_along(a, busy)
            elif isinstance(a, _ENTRANCES) and a.mobject is not None and not self._is_shown(a.mobject):
                self._keep_in(a.mobject)
        super().play(*animations, *along, **kwargs)
        self._look_for_hidden()

    def _take_along(self, a, busy: set[int]) -> list:
        """The small ones inside a thing go where it goes."""
        way = a.mobject.target.get_center() - a.mobject.get_center()
        inside = [m for m in self.mobjects if getattr(m, "claw_inside", None) is a.mobject and id(m) not in busy and self._is_shown(m)]
        return [m.animate(**a.anim_args).shift(way) for m in inside] if np.linalg.norm(way) > 0.05 else []

    def _in_place(self, a):
        """What something turns into appears where that thing is, unless it was given another place."""
        goal = getattr(a, "target_mobject", None)
        if not isinstance(a, Transform) or goal is None or not getattr(goal, "claw_drawn", None):
            return a
        if np.linalg.norm(goal[0].get_center()) < 1e-3:
            goal.shift(a.mobject.get_center() - goal[0].get_center())
        return _Swap(a.mobject, goal, run_time=a.run_time) if type(a) is Transform else a

    def _beside(self, goal: Mobject, mob: Mobject) -> None:
        """Somebody who goes to somebody else stops next to them, and not in front of their face."""
        if not getattr(mob, "claw_drawn", None):
            return
        for other in self.mobjects:
            if other is mob or not getattr(other, "claw_drawn", None) or not self._is_shown(other) or mob.width * mob.height < 0.2 * other.width * other.height:
                continue
            if np.linalg.norm(goal.get_center() - other.get_center()) < 0.3 * max(other.width, other.height):
                way = mob.get_center() - other.get_center()
                if np.linalg.norm(way) < 0.1:
                    return
                across = abs(way[0]) * other.height >= abs(way[1]) * other.width
                goal.move_to(other.get_center() + (RIGHT * np.sign(way[0]) * 0.46 * (other.width + goal.width) if across else UP * np.sign(way[1]) * 0.46 * (other.height + goal.height)))
                return

    def _keep_in(self, mob: Mobject, was: Mobject | None = None) -> None:
        """What would stick out of the picture, or cover the title or the caption, moves just as far as it has to. What leaves on purpose may leave."""
        if mob is None or getattr(mob, "claw_ground", False) or getattr(was, "claw_ground", False) or not mob.family_members_with_points():
            return
        area = regions()["main"]
        if was is not None and (mob.get_right()[0] < -config.frame_width / 2 or mob.get_left()[0] > config.frame_width / 2 or mob.get_bottom()[1] > config.frame_height / 2 or mob.get_top()[1] < -config.frame_height / 2):
            return
        too_big = max(mob.width / area.width, mob.height / area.height)
        if too_big > 1:
            mob.scale(0.98 / too_big)
        floors = [m[0].get_top()[1] - 0.2 for m in self.mobjects if getattr(m, "claw_ground", False) and cast_in([mob])]
        if floors and mob.get_bottom()[1] < max(floors) < mob.get_top()[1]:  # people and animals stand on the ground, and not in it
            mob.shift(UP * (max(floors) - mob.get_bottom()[1]))
        right = max(area.left - mob.get_left()[0], 0) - max(mob.get_right()[0] - area.right, 0)
        up = max(area.bottom - mob.get_bottom()[1], 0) - max(mob.get_top()[1] - area.top, 0)
        if abs(right) + abs(up) > 0.02:
            mob.shift(RIGHT * right + UP * up)

    def _look_for_hidden(self) -> None:
        """Two drawings of about the same size in the same place are a mistake. A small one on a big one is not."""
        there = [m for top in self.mobjects for m in top.get_family() if getattr(m, "claw_drawn", None) and any(is_visible(p) for p in m.get_family())]
        for i, a in enumerate(there[:25]):
            for b in there[i + 1:25]:
                wide = min(a.get_right()[0], b.get_right()[0]) - max(a.get_left()[0], b.get_left()[0])
                tall = min(a.get_top()[1], b.get_top()[1]) - max(a.get_bottom()[1], b.get_bottom()[1])
                one, two = a.width * a.height, b.width * b.height
                pair = frozenset((id(a), id(b)))
                if wide > 0 and tall > 0 and wide * tall > 0.55 * min(one, two) and min(one, two) > 0.3 * max(one, two) and min(one, two) > 0.5 and pair not in self._hidden:
                    self._hidden.add(pair)
                    self.claw_notes.append(f'The "{b.claw_drawn}" stands on top of the "{a.claw_drawn}", so one hides the other. Give them different places with .move_to(...), or fade one out first.')

    def say(self, content: str) -> Mobject:
        self._quiet()
        return super().say(content)

    def shout(self, thing: Mobject, words: str) -> None:
        """Any drawing says something in a speech bubble, until the next sentence."""
        from .story import _bubble

        self._quiet()
        self._remember_words(words, "talk", str(id(thing)))
        self.finish_reading()
        self._loud = _bubble(str(words), SimpleNamespace(thing=thing), regions()["main"])
        self._loud.add_updater(_follow(thing))
        for somebody in cast_in([thing]):
            somebody.do("talks", max(1.0, 0.32 * len(str(words).split())))
        spoken = self.time + self._speak()
        super(ClawScene, self).play(FadeIn(self._loud, scale=0.7), run_time=0.3)
        self._read_until = max(self._read_until, spoken, self.time + known.pace * max(1.2, 0.3 * len(str(words).split())))

    def _quiet(self) -> None:
        loud, self._loud = self._loud, None
        if loud is not None and loud in self.mobjects:
            self.finish_reading()
            loud.clear_updaters()
            super(ClawScene, self).play(FadeOut(loud), run_time=0.2)

    def wipe(self, *keep: Mobject) -> None:
        """Everything leaves except the title, and what is named here."""
        self._quiet()
        stays = {id(p) for k in keep for p in k.get_family()}
        self.finish_reading()
        gone = [m for m in self._drawn() if not any(id(p) in stays for p in m.get_family())]
        self._clear(gone, 0.5)


__all__ = ["FreeScene", "Triangle", "crowd", "draw", "face", "grow", "ground", "hop", "paint", "shake", "stream", "waves"]
