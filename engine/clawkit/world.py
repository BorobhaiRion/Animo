"""A 3D world behind everything. Another program has filmed it already (``generator/worlds.py``). Here it is shown picture by picture, and labels follow the things in it.

    self.stage.board(world("space", ["the Earth", "day and night"], [["Earth"], ["day", "night"]]))

The first run of a scene has no film yet. It only finds out at which moment the world has to change.
"""

from __future__ import annotations

import numpy as np
from manim import DOWN, UP, Ellipse, FadeIn, FadeOut, Line, ManimColor, Rectangle, RoundedRectangle, Scene, VGroup, config

from . import known, theme
from .cast import Character
from .layout import building_area, regions, wrapped_text
from .tidy import forgiving

_DARK, _LIGHT = ManimColor("#0B1020"), ManimColor("#FFFFFF")


class Film:
    """The pictures of the world, one after the other. Only a few are in the memory at any time."""

    def __init__(self, file: str, fps: int, still: bool = False):
        self.file, self.fps, self.number, self.picture, self.pictures = file, fps, -1, None, None
        self.still = still  # only the first picture. A background that moves would have to be drawn again with everything in front of it, which takes twice as long

    def _open(self) -> None:
        import av

        self.box, self.number = av.open(self.file), -1
        self.pictures = self.box.decode(video=0)

    def at(self, seconds: float, width: int, height: int) -> np.ndarray:
        wish = max(0, int(seconds * self.fps + 1e-3))
        wish = 0 if self.still else wish
        if self.pictures is None or wish < self.number:
            self._open()
        while self.number < wish:
            new = next(self.pictures, None)
            if new is None:  # it is a little shorter than the video, so the last picture stays
                break
            self.number, self.frame = self.number + 1, new
            self.picture = None
        if self.picture is None or self.picture.shape[:2] != (height, width):
            self.picture = self.frame.to_ndarray(format="rgb24", width=width, height=height)
        return self.picture


def _spot(name: str, seconds: float) -> tuple[float, float, float] | None:
    """Where a thing is now, in the units of the scene: the middle and half of its height."""
    spots = (known.world or {}).get("spots") or []
    if not spots:
        return None
    here = spots[min(len(spots) - 1, max(0, int(seconds * known.world["fps"] + 1e-3)))].get(name)
    return here and ((here[0] - 0.5) * config.frame_width, (here[1] - 0.5) * config.frame_height, here[2] * config.frame_height)


class Tag(VGroup):
    """A name on a dark plate, with a thin line to the thing it belongs to."""

    def __init__(self, thing: str, words: str, clock, taken: list[Tag], number: int):
        self.thing, self.clock, self.taken, self.number, self.seen, self.side = thing, clock, taken, number, 1.0, ""
        text = wrapped_text(words, theme.SMALL * 0.95, 3.4, color=_LIGHT, font=theme.FONT, weight="BOLD")
        plate = RoundedRectangle(corner_radius=0.14, width=text.width + 0.4, height=text.height + 0.24, stroke_width=0).set_fill(_DARK, 0.62)
        self.line, self.plate, self.words = Line([0, 0, 0], [0, 0.3, 0], stroke_width=3, color=_LIGHT), plate, text
        super().__init__(self.line, plate, text)
        self.place()
        self.add_updater(lambda tag: tag.place())

    def _fits(self, at: np.ndarray, area) -> bool:
        w, h = self.plate.width / 2, self.plate.height / 2
        if not (area.left + w <= at[0] <= area.right - w and area.bottom + h <= at[1] <= area.top - h):
            return False
        return all(abs(at[0] - c[0]) >= w + a or abs(at[1] - c[1]) >= h + b for c, a, b in self._others())

    def _others(self):
        """The other names, the bubble and the host: their middles, and half of their size with a little room."""
        for other in self.taken:
            if other is self:
                return
            box = other.plate if isinstance(other, Tag) else other
            yield box.get_center(), box.width / 2 + 0.08, box.height / 2 + 0.08

    def place(self) -> None:
        area, spot = regions()["main"], _spot(self.thing, self.clock())
        w, h = self.plate.width / 2, self.plate.height / 2
        start = None
        if spot is None:  # the first run knows no places, or the thing is not to be seen
            at = np.array([area.left + (area.right - area.left) * (0.35 + 0.22 * self.number), area.top - 0.6 - 0.75 * (self.number % 3), 0])
        else:
            x, y, r = spot
            free = 0.32
            places = {"above": ((0, r + free + h), (0, r * 0.94)), "below": ((0, -r - free - h), (0, -r * 0.94)), "right": ((r + free + w, 0.2 * r), (r * 0.94, 0.2 * r)), "left": ((-r - free - w, 0.2 * r), (-r * 0.94, 0.2 * r)),
                      "inside, high": ((0, 0.55 * r), None), "inside, low": ((0, -0.55 * r), None), "inside": ((0.35 * r, 0), None)}
            for side in ([self.side] if self.side else []) + list(places):  # it stays on its side as long as there is room
                away, touch = places[side]
                at = np.array([x + away[0], y + away[1], 0])
                if self._fits(at, area):
                    self.side = side
                    break
            else:
                touch = None
                at = np.array([np.clip(x, area.left + w, area.right - w), np.clip(y + r + free + h, area.bottom + h, area.top - h), 0])
            if touch:
                start = np.array([x + touch[0], y + touch[1], 0])
        self.plate.move_to(at)
        self.words.move_to(at)
        inside = spot is not None and abs(spot[0]) < config.frame_width / 2 and abs(spot[1]) < config.frame_height / 2
        end = at if start is None else at + (np.array([w * np.sign(start[0] - at[0]), 0, 0]) if self.side in ("left", "right") else np.array([0, h * np.sign(start[1] - at[1]), 0]))
        self.line.set_points_as_corners([end, start if start is not None else end + [0, 0.01, 0]])
        seen = 1.0 if inside or not known.world else 0.0
        if seen != self.seen:
            self.seen = seen
            self.line.set_stroke(opacity=seen)
            self.plate.set_fill(opacity=0.62 * seen)
            self.words.set_fill(opacity=seen)


@forgiving
def world(name: str, looks, labels=(), host: str = "", says=()) -> VGroup:
    """``looks``: the look of the world for each sentence. ``labels``: for each sentence, the things that get a name, as "Earth" or ("Earth", "Tierra").
    ``host`` is somebody who stands in front and comments with ``says``, one short remark for each sentence."""
    known.in_world, known.world_name = True, str(name)
    area, looks = building_area(), [str(x) for x in looks]
    frame = Rectangle(width=area.width, height=area.height, stroke_width=0, fill_opacity=0).move_to(area.center)
    picture, now = VGroup(frame), []
    ledge = who = None
    if host:
        tall = min(2.3, area.height * 0.42)
        foot = np.array([area.left + 0.95, area.bottom + 0.42, 0])
        who = Character(host, tall, "host")
        who.move_to(foot, aligned_edge=DOWN)
        ledge = VGroup(Ellipse(width=1.9, height=0.42, stroke_width=0).set_fill(theme.ACCENTS[0], 0.35), Ellipse(width=1.55, height=0.3, stroke_width=0).set_fill(_LIGHT, 0.85)).move_to(foot + DOWN * 0.03)

    def go(scene, n: int) -> None:
        from types import SimpleNamespace

        from .story import _bubble

        clock = lambda: scene.time  # noqa: E731
        known.world_moments.append((float(scene.time), looks[min(n, len(looks) - 1)]))
        gone = [FadeOut(x) for x in now]
        now.clear()
        if gone:  # the old names leave with the old look, even if the new sentence is still being read
            Scene.play(scene, *gone, run_time=0.25)
        if n == 0 and who is not None:
            picture.add(ledge, who)
            scene.add(ledge)
            scene.play(FadeIn(VGroup(ledge, who), shift=UP * 0.6), run_time=0.6)
        if n:
            scene.wait(0.9)  # the world changes, and nothing covers it
        named = labels[n] if n < len(labels) else ()
        crowd: list = [who] if who is not None else []  # what a name may not cover
        for i, one in enumerate([named] if isinstance(named, str) else list(named)[:3]):
            thing, words = (one, one) if isinstance(one, str) else one
            tag = Tag(str(thing), str(words)[:1].upper() + str(words)[1:], clock, crowd, i)
            crowd.append(tag)
            now.append(tag)
        if now:
            scene.hear("pop")
            scene.play(*(FadeIn(t) for t in now), run_time=0.4)
        if who is not None:
            who.face_to(1)
            who.do(("points", "looks", "thinks", "cheers", "waves")[n % 5], 1.6)
            if n < len(says) and str(says[n]).strip():
                made = _bubble(str(says[n]).strip(), SimpleNamespace(thing=who), area)
                now.append(made)
                who.do("talks", max(1.2, 0.36 * len(str(says[n]).split())))
                scene.hear("pop")
                scene.play(FadeIn(made, scale=0.7), run_time=0.3)

    picture.claw_go, picture.claw_alive = go, lambda seconds: []
    picture.claw_enter = lambda: FadeIn(frame, run_time=0.05)
    picture.claw_world = True
    return picture


__all__ = ["world", "Film", "Tag"]
