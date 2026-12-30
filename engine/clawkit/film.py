"""How a scene is filmed: a camera that comes closer, follows and steps back, and livelier ways to appear, to go and to become something else.

The camera only changes how the picture is drawn. Everything keeps its place, so the layout and all checks work as before,
and the title and the caption stay where they are. The program decides where to look, not the AI.
"""

from __future__ import annotations

import cairo
import numpy as np
from manim import (
    DOWN, LEFT, ORIGIN, RIGHT, UP, Animation, Camera, Circle, FadeIn, FadeOut, GrowFromCenter, GrowFromEdge, ManimColor, Mobject, MoveToTarget, ReplacementTransform, VMobject, config, smooth,
)
from manim.utils.rate_functions import ease_in_back, ease_out_back, ease_out_cubic

from . import known, theme
from .cast import cast_in
from .layout import regions

CLOSEST = 1.8  # closer than this, one loses where one is
_rng = np.random.default_rng(12)
_DUST = np.column_stack([_rng.uniform(-1.15, 1.15, (90, 2)), _rng.uniform(0.012, 0.03, 90), _rng.uniform(0.1, 0.42, 90)])  # place, size, brightness


class View(Mobject):
    """Where the camera looks (``centre``), and how close it is."""

    def __init__(self):
        super().__init__()
        self.centre, self.close = np.zeros(2), 1.0
        self.rest()

    def rest(self) -> None:
        self.centre, self.close = regions()["main"].center[:2].copy(), 1.0

    @property
    def whole(self) -> bool:
        return self.close < 1.0005


class Shot(Animation):
    """The camera goes to another view."""

    def __init__(self, view: View, centre, close: float, run_time: float = 1.3, **kwargs):
        self.goal = np.array(centre[:2], dtype=float), float(close)
        super().__init__(view, run_time=run_time, **kwargs)

    def begin(self) -> None:
        self.start = self.mobject.centre.copy(), self.mobject.close
        super().begin()

    def interpolate_mobject(self, alpha: float) -> None:
        t, (c0, z0), (c1, z1) = self.rate_func(alpha), self.start, self.goal
        z = z0 * (z1 / z0) ** t
        # The centre goes along with the size, so the goal comes straight closer and does not swing by.
        share = t if abs(1 / z1 - 1 / z0) < 1e-3 else (1 / z - 1 / z0) / (1 / z1 - 1 / z0)
        self.mobject.centre, self.mobject.close = c0 + (c1 - c0) * share, z


class FilmCamera(Camera):
    """Draws everything as the view says, except what is ``claw_fixed``."""

    view: View | None = None
    clock = None  # tells how far the scene is
    _behind = None  # the empty background, for the soft edges

    def _moves(self, mobject) -> bool:
        return self.view is not None and not self.view.whole and not getattr(mobject, "claw_fixed", False)

    def transform_points_pre_display(self, mobject, points):
        points = super().transform_points_pre_display(mobject, points)
        if not len(points) or not self._moves(mobject):
            return points
        seen, middle = points.copy(), regions()["main"].center[:2]
        seen[:, :2] = (points[:, :2] - self.view.centre) * self.view.close + middle
        return seen

    def apply_stroke(self, ctx, vmobject, background=False):
        usual = self.cairo_line_width_multiple
        if self._moves(vmobject):
            self.cairo_line_width_multiple = usual * self.view.close
        try:
            return super().apply_stroke(ctx, vmobject, background)
        finally:
            self.cairo_line_width_multiple = usual

    def reset(self):
        super().reset()
        if known.world and self.clock:  # the world is filmed already. It lies behind everything
            self.pixel_array[:, :, :3] = known.world["film"].at(self.clock(), self.pixel_width, self.pixel_height)
            if self.view is not None and not self.view.whole:
                self._behind = self.pixel_array.copy()
            return self
        if not config.dry_run:
            self._backdrop()
            if self.view is not None and not self.view.whole:
                self._behind = self.pixel_array.copy()
        return self

    def _backdrop(self) -> None:
        """Something far away, so that one sees the camera move. It moves less than what is in front."""
        if theme.STYLE not in ("night", "blueprint", "paper", "cartoon"):
            return
        if theme.STYLE == "cartoon":
            self._place()
            return
        ctx, w, h = self.get_cairo_context(self.pixel_array), config.frame_width / 2, config.frame_height / 2
        centre, close = (self.view.centre * 0.4, 1 + (self.view.close - 1) * 0.4) if self.view is not None else (np.zeros(2), 1.0)
        # Manim's pixels have red first and cairo's blue first, so the order is turned around, as Manim does it itself.
        if theme.STYLE == "night":
            for x, y, size, bright in _DUST:
                ctx.new_path()
                ctx.set_source_rgba(0.95, 0.94, 0.9, bright)
                ctx.arc((x * w - centre[0]) * close, (y * h - centre[1]) * close, size * close, 0, 2 * np.pi)
                ctx.fill()
            return
        r, g, b = theme.MUTED.to_rgb()
        ctx.set_source_rgba(b, g, r, 0.2 if theme.STYLE == "paper" else 0.16)
        ctx.set_line_width(0.012)
        ctx.new_path()
        for reach, across in ((w * 1.3, True), (h * 1.3, False)):
            for at in np.arange(-np.floor(reach), reach, 1.0):
                p = (at - centre[0 if across else 1]) * close
                ctx.move_to(*((p, -h) if across else (-w, p)))
                ctx.line_to(*((p, h) if across else (w, p)))
        ctx.stroke()

    def _place(self) -> None:
        """The colourful place of a cartoon: a sky, something far away, and the ground on which everybody stands. The caption is written on the ground."""
        ctx, w, h = self.get_cairo_context(self.pixel_array), config.frame_width / 2, config.frame_height / 2
        far, near = (self.view.centre * 0.35, 1 + (self.view.close - 1) * 0.35) if self.view is not None else (np.zeros(2), 1.0)
        *colours, seen = theme.PLACES[theme.PLACE]
        sky, light, ground = ([ManimColor(c).to_rgb()[i] for i in (2, 1, 0)] for c in colours)  # blue first, as above
        horizon = regions()["main"].bottom + 0.3
        full = cairo.LinearGradient(0, h, 0, horizon if theme.PLACE else -h)
        full.add_color_stop_rgb(0, *sky)
        full.add_color_stop_rgb(0.22, *sky)
        full.add_color_stop_rgb(1, *light)
        ctx.set_source(full)
        ctx.paint()

        def put(x: float, y: float) -> tuple[float, float]:
            return (x - far[0]) * near, (y - far[1]) * near

        def dot(x: float, y: float, size: float, rgb, bright: float) -> None:
            ctx.new_path()
            ctx.set_source_rgba(*rgb, bright)
            ctx.arc(*put(x, y), size * near, 0, 2 * np.pi)
            ctx.fill()

        between = [(a + b) / 2 for a, b in zip(light, ground)]
        if seen in ("stars", "dots", "bubbles"):
            for i, (x, y, size, bright) in enumerate(_DUST):
                grown = {"stars": 1.6, "dots": 7 if i % 3 == 0 else 0, "bubbles": 5 if i % 2 else 0}[seen]
                if grown:
                    dot(x * w, y * h, size * grown, (1, 1, 1), bright * {"stars": 2.2, "dots": 0.35, "bubbles": 0.6}[seen])
        elif seen == "hills":
            for x, size, share in ((-0.75, 2.6, 0.35), (0.05, 3.3, 0.25), (0.8, 2.4, 0.4)):
                rgb = [a * (1 - share) + b * share for a, b in zip(light, ground)]
                dot(x * w * 1.1, horizon - size * 0.55, size, rgb, 1)
            for x, y, size in ((-0.62, 0.42, 0.34), (0.3, 0.55, 0.28), (0.78, 0.36, 0.38)):
                ctx.new_path()
                ctx.set_source_rgba(1, 1, 1, 0.4)
                for step in (-1, 0, 1):
                    ctx.new_sub_path()
                    ctx.arc(*put(x * w + step * size * 0.95, y * h - (size * 0.25 if step else 0)), size * (1 if step == 0 else 0.7) * near, 0, 2 * np.pi)
                ctx.fill()
        else:
            for i in range(17):
                x, tall, wide = (i / 8 - 1) * w * 1.15, 0.8 + 2.1 * abs(np.sin(i * 2.7)), w * 0.13
                left, low = put(x, horizon - 0.2)
                ctx.new_path()
                ctx.set_source_rgb(*between)
                ctx.rectangle(left, low, wide * near, (tall + 0.2) * near)
                ctx.fill()
                for k in range(int(tall / 0.45)):
                    if (i + k) % 3:
                        ctx.rectangle(left + wide * near * 0.3, low + (0.4 + k * 0.42) * near, wide * near * 0.35, 0.16 * near)
                        ctx.set_source_rgba(0.55, 0.88, 1, 0.75)
                        ctx.fill()
        if theme.PLACE:
            ctx.new_path()
            ctx.set_source_rgb(*ground)
            ctx.rectangle(-w, -h, 2 * w, horizon + h)  # it stays where it is, because the caption is on it
            ctx.fill()

    def capture_mobjects(self, mobjects, **kwargs):
        if self.view is None or self.view.whole or config.dry_run:
            return super().capture_mobjects(mobjects, **kwargs)
        mobjects = list(mobjects)
        super().capture_mobjects([m for m in mobjects if not getattr(m, "claw_fixed", False)], **kwargs)
        self._soft_edges()
        super().capture_mobjects([m for m in mobjects if getattr(m, "claw_fixed", False)], **kwargs)

    def _soft_edges(self) -> None:
        """What comes too close to the title or the caption fades away, so both can always be read."""
        if self._behind is None:
            return
        area, per = regions()["main"], self.pixel_height / config.frame_height
        y = config.frame_height / 2 - (np.arange(self.pixel_height) + 0.5) / per
        inside = np.minimum(area.top + 0.12 - y, y - area.bottom + 0.12) / 0.4
        cover = np.clip(1 - inside, 0, 1) * min(1, (self.view.close - 1) / 0.12)
        rows = np.nonzero(cover > 0.004)[0]
        a = cover[rows, None, None]
        self.pixel_array[rows] = (self.pixel_array[rows] * (1 - a) + self._behind[rows] * a).astype(self.pixel_array.dtype)


class Film:
    """Decides on the shots of a scene. Every method returns a list, which is empty if the camera should stay."""

    def __init__(self, scene):
        self.scene, self.view = scene, scene.view

    def on(self, things, most: float = 1.6, time: float = 1.3, fill: float = 0.72) -> list[Animation]:
        """Come closer, so that these things fill the picture. ``fill`` is how much of its height they may take."""
        things = [t for t in things if t is not None and t.family_members_with_points()]
        if not things or known.in_world:  # a 3D world has its own camera
            return []
        area = regions()["main"]
        low = np.min([t.get_corner(DOWN + LEFT)[:2] for t in things], axis=0)
        high = np.max([t.get_corner(UP + RIGHT)[:2] for t in things], axis=0)
        wide, tall = np.maximum(high - low, 0.1)
        close = min(most, CLOSEST, area.width * 0.84 / wide, area.height * fill / tall)
        if close < 1.1:
            return self.whole(time)
        room = np.array([area.width, area.height]) / 2 * min(1, 1 - 1 / close + 0.34)  # a little past the edge is fine, because there is still sky
        centre = np.clip((low + high) / 2, area.center[:2] - room, area.center[:2] + room)
        if abs(np.log(close / self.view.close)) < 0.1 and np.linalg.norm((centre - self.view.centre) * close) < 0.7:
            return []  # it is good as it is, and a camera that never rests makes people dizzy
        return [Shot(self.view, centre, close, time)]

    def open_on(self, thing, close: float = 1.5) -> None:
        """Begin close to somebody who is about to appear, without a move."""
        if known.in_world:
            return
        area = regions()["main"]
        close = min(close, area.width * 0.8 / max(thing.width, 0.1), area.height * 0.72 / max(thing.height, 0.1))
        if close > 1.1:
            self.view.centre, self.view.close = thing.get_center()[:2].copy(), close

    def sees(self, things) -> bool:
        """Are all of these inside the picture as it is filmed now?"""
        if self.view.whole:
            return True
        area = regions()["main"]
        half = np.array([area.width, area.height]) / 2 / self.view.close + 0.15
        return all(np.all(np.abs(t.get_center()[:2] - self.view.centre) + np.array([t.width, t.height]) / 2 < half) for t in things if t is not None and t.family_members_with_points())

    def whole(self, time: float = 1.2) -> list[Animation]:
        """Step back, so that everything can be seen."""
        return [] if self.view.whole else [Shot(self.view, regions()["main"].center, 1.0, time)]

    def drift(self, seconds: float) -> Animation:
        """While people read, the camera comes a tiny bit closer. So the picture is never dead."""
        return Shot(self.view, self.view.centre, min(self.view.close * (1 + 0.011 * seconds), CLOSEST * 1.08), seconds, rate_func=lambda t: t * t * (3 - 2 * t) * 0.4 + t * 0.6)


# -- appearing, going, becoming ----------------------------------------------------------

_DRIVES = frozenset("automobile taxi bus trolleybus minibus ambulance fire-engine police-car delivery-truck articulated-lorry tractor motorcycle motor-scooter bicycle locomotive railway-car sport-utility-vehicle pickup-truck ship motor-boat "
                    "speedboat sailboat horse dog cat cow pig elephant fish tropical-fish shark whale dolphin person-running person-walking person-biking submarine canoe".split())
_FLIES = frozenset("cloud cloud-with-rain cloud-with-snow cloud-with-lightning sun full-moon crescent-moon star glowing-star airplane small-airplane helicopter bird eagle dove butterfly honeybee balloon kite rocket parachute snowflake droplet comet".split())
_GROWS = frozenset("seedling evergreen-tree deciduous-tree palm-tree potted-plant herb sunflower tulip rose cherry-blossom blossom hibiscus cactus mushroom four-leaf-clover house houses office-building school factory hospital castle bank mountain snow-capped-mountain volcano".split())
_HOPS = frozenset("rabbit rabbit-face frog kangaroo cricket chipmunk mouse grasshopper cricket-insect".split())


def _photo(group: Mobject) -> bool:
    return not isinstance(group, VMobject)


def enter(group: Mobject, drawing: str | None, quiet: bool = False) -> Animation:
    """Everything comes in its own way: a car drives in, a cloud floats down, a tree grows out of the ground, and the rest pops up."""
    if quiet or _photo(group):
        return FadeIn(group, scale=0.85)
    if cast_in([group]) and drawing not in _FLIES:  # people and animals come on foot
        return FadeIn(group, shift=LEFT * 2.6 if group.get_center()[0] >= 0 else RIGHT * 2.6, rate_func=ease_out_cubic)
    if drawing in _DRIVES:
        return FadeIn(group, shift=LEFT * 2.2 if group.get_center()[0] >= 0 else RIGHT * 2.2, rate_func=ease_out_cubic)
    if drawing in _FLIES:
        return FadeIn(group, shift=DOWN * 1.1, rate_func=ease_out_cubic)
    if drawing in _GROWS:
        return GrowFromEdge(group, DOWN, rate_func=ease_out_back)
    return GrowFromCenter(group, rate_func=ease_out_back)


class Travel(MoveToTarget):
    """On the way to its new place, a rabbit hops and a bird flies in a bow."""

    def __init__(self, mobject: Mobject, hops: int = 0, bow: float = 0.0, thing: Mobject | None = None, roll: float = 0.0, **kwargs):
        self.hops, self.bow, self.thing, self.roll = hops, bow, thing, roll
        super().__init__(mobject, **kwargs)

    def interpolate_mobject(self, alpha: float) -> None:
        super().interpolate_mobject(alpha)
        t = min(max(self.rate_func(alpha), 0), 1)
        if lift := (0.55 * abs(np.sin(np.pi * self.hops * t)) if self.hops else self.bow * np.sin(np.pi * t)):
            self.mobject.shift(UP * lift)
        if self.thing is not None and self.roll:
            self.thing.rotate(self.roll * t, about_point=self.thing.get_center())


def travel(group: Mobject, target: Mobject, drawing: str | None, plain, thing: Mobject | None = None) -> Animation:
    way = target.get_center() - group.get_center()
    far = np.linalg.norm(way)
    if _photo(group) or far < 0.8 or abs(way[0]) < abs(way[1]):
        return plain(group, target)
    group.generate_target()
    group.target.become(target)
    if drawing in ROLLS and thing is not None:  # whole turns, so it ends as it began
        return Travel(group, thing=thing, roll=-2 * np.pi * np.sign(way[0]) * max(1, round(far / max(np.pi * thing.width, 1e-6))))
    if drawing in _HOPS:
        return Travel(group, hops=max(2, round(far / 1.6)))
    return Travel(group, bow=0.7 if drawing in _FLIES else 0.0)


class Morph(ReplacementTransform):
    """One simple outline flows into another. The scene leaves these alone, while it turns other changes of drawings into a fade."""


def _simple(mob: Mobject) -> bool:
    return isinstance(mob, VMobject) and len(mob.family_members_with_points()) <= 2 and not any(hasattr(m, "claw_filling") for m in mob.get_family())


def become(scene, old: Mobject, new: Mobject, old_thing: Mobject, new_thing: Mobject, shots=()) -> None:
    """Simple shapes flow into each other. A drawing whirls into a point, and the next one springs out of it."""
    if _photo(old) or _photo(new):
        scene.play(FadeIn(new), *shots, run_time=0.6)
        scene.remove(old)
        return
    if _simple(old_thing) and _simple(new_thing):
        scene.play(Morph(old_thing, new_thing), *(FadeOut(m) for m in old if m is not old_thing), *(FadeIn(m) for m in new if m is not new_thing), *shots, run_time=1.2)
        scene.remove(old, new_thing, *new)
        scene.add(new)
        return
    middle, size = new_thing.get_center(), max(new_thing.width, new_thing.height) / 2
    old.generate_target()
    old.target.rotate(-np.pi / 2, about_point=old_thing.get_center()).scale(0.05, about_point=old_thing.get_center())
    scene.play(MoveToTarget(old, rate_func=ease_in_back), *shots, run_time=0.55)
    scene.remove(old)
    ring = Circle(radius=size * 0.25, color=theme.ACCENTS[1], stroke_width=8).move_to(middle)
    ring.generate_target()
    ring.target.scale(5.2).set_stroke(theme.ACCENTS[1], width=0.5, opacity=0)
    scene.play(GrowFromCenter(new, rate_func=ease_out_back), MoveToTarget(ring, rate_func=ease_out_cubic), run_time=0.8)
    scene.remove(ring)


def arrive(mob: Mobject) -> Animation:
    """Somebody who gets something swells a little."""
    return mob.animate(rate_func=lambda t: np.sin(np.pi * smooth(t))).scale(1.09, about_point=mob.get_center() + ORIGIN)


# -- small life while people read ----------------------------------------------------------

_SWAYS = frozenset("evergreen-tree deciduous-tree palm-tree potted-plant herb sunflower tulip rose cherry-blossom hibiscus seedling four-leaf-clover balloon kite bell mushroom".split())
_FLOATS = frozenset("cloud cloud-with-rain cloud-with-snow bird eagle dove butterfly honeybee fish tropical-fish shark whale dolphin octopus jellyfish ship sailboat motor-boat canoe airplane helicopter rocket satellite parachute astronaut full-moon crescent-moon submarine ghost".split())
_TURNS = frozenset("sun gear wheel cyclone globe-showing-europe-africa ferris-wheel atom-symbol dvd optical-disk".split())
_BEATS = frozenset("anatomical-heart red-heart fire light-bulb star glowing-star sparkles brain lungs high-voltage candle alarm-clock".split())
ROLLS = frozenset("soccer-ball basketball tennis-ball baseball volleyball american-football wheel coin yarn billiards bowling red-circle blue-circle orange-circle green-circle".split())


class Alive(Animation):
    """A tree sways, a boat bobs, the sun turns, a heart beats. At the end, everything stands exactly as before."""

    def __init__(self, thing: Mobject, how: str, seconds: float, lead: float = 0.0, **kwargs):
        self.how, self.lead, self.now = how, lead, (0.0, 0.0, 1.0)
        self.beats = max(1, round(seconds / {"sway": 2.6, "float": 2.4, "beat": 1.1, "breathe": 1.7}.get(how, 1)))
        self.seconds = seconds
        super().__init__(thing, run_time=seconds, rate_func=lambda t: t, **kwargs)

    def begin(self) -> None:
        self.foot = self.mobject.get_bottom().copy()  # a tree turns around the place where it stands
        super().begin()

    def interpolate_mobject(self, alpha: float) -> None:
        wave = np.sin(2 * np.pi * self.beats * alpha) if 0 < alpha < 1 else 0.0
        lift, angle, size = 0.0, 0.0, 1.0
        if self.how == "sway":
            angle = 0.045 * wave
        elif self.how == "float":
            lift = 0.09 * wave
        elif self.how == "turn":
            angle = 0.22 * self.seconds * alpha
        else:
            size = 1 + (0.025 if self.how == "breathe" else 0.07) * max(0.0, wave) ** 2
        lift0, angle0, size0 = self.now
        self.now = lift, angle, size
        foot = self.foot if self.how in ("sway", "breathe") else self.mobject.get_center()
        self.mobject.shift(UP * (lift - lift0))
        if angle != angle0:
            self.mobject.rotate(angle - angle0, about_point=foot)
        if size != size0:
            self.mobject.scale(size / size0, about_point=self.foot if self.how == "breathe" else self.mobject.get_center())


def life(drawing: str | None) -> str | None:
    return "sway" if drawing in _SWAYS else "float" if drawing in _FLOATS else "turn" if drawing in _TURNS else "beat" if drawing in _BEATS else None


def go_away(group: Mobject, drawing: str | None) -> Animation:
    """Cars drive off, birds and balloons fly up, and the rest shrinks away."""
    if (drawing in _DRIVES or cast_in([group])) and drawing not in _FLIES and not _photo(group):
        return FadeOut(group, shift=(LEFT if group.get_center()[0] < 0 else RIGHT) * 2.4)
    if drawing in _FLIES and not _photo(group):
        return FadeOut(group, shift=UP * 1.6)
    return FadeOut(group, scale=0.5)


def sign(drawing: str | None) -> str:
    """The small sound of somebody who appears."""
    return "whoosh" if drawing in _DRIVES or drawing in _FLIES else "pop"
