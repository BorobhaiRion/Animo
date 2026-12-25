"""A stick figure that can walk, wave, jump, point and talk, with a drawn head or a photo."""

from __future__ import annotations

import math

import numpy as np
from manim import (
    PI, UP, Animation, Arc, CapStyleType, Circle, Dot, LineJointType, Mobject, Polygon, RoundedRectangle, VGroup, VMobject, linear, smooth,
)

from . import pictures, theme
from .layout import wrapped_text
from .tidy import forgiving

# Angles of the upper and lower part of each limb, in degrees. 0 hangs down, 90 points right, 180 points up.
STAND = {"left_arm": (-24, -12), "right_arm": (24, 12), "left_leg": (-13, -8), "right_leg": (13, 8)}
_LENGTHS = {"arm": (0.52, 0.52), "leg": (0.54, 0.54)}  # compared with the body
_SHOULDER = 0.86


def _limb(start: np.ndarray, angles, lengths, right: np.ndarray, up: np.ndarray) -> list[np.ndarray]:
    points = [start]
    for angle, length in zip(angles, lengths):
        a = math.radians(angle)
        points.append(points[-1] + length * (math.sin(a) * right - math.cos(a) * up))
    return points


class StickFigure(VGroup):
    """Knows where its joints are, so it can take any pose, wherever it stands and whatever its size."""

    def __init__(self, name="", color=None, height: float = 3.3):
        color = color or theme.INK
        photo = bool(str(name).strip()) and pictures.exists(name)
        style = {"color": color, "stroke_width": 7, "cap_style": CapStyleType.ROUND, "joint_type": LineJointType.ROUND}
        self.body = VMobject(**style)
        self.limbs = {part: VMobject(**style) for part in STAND}
        self.head_size = 0.62 if photo else 0.44  # compared with the body. A face needs room to be recognised.
        if photo:
            self.head = VGroup(pictures.round_picture(name, 1).set_stroke(color, 4))
        else:
            self.head = VGroup(Circle(1, color=color, stroke_width=7, fill_color=theme.BACKGROUND, fill_opacity=1),
                               Dot([-0.33, 0.18, 0], radius=0.09, color=color), Dot([0.33, 0.18, 0], radius=0.09, color=color),
                               Arc(radius=0.5, start_angle=-0.8 * PI, angle=0.6 * PI, color=color, stroke_width=5))
        arms, legs = ([self.limbs[f"{side}_{kind}"] for side in ("left", "right")] for kind in ("arm", "leg"))
        super().__init__(*legs, self.body, self.head, *arms)  # a waving arm passes in front of the head
        self.pose = dict(STAND)
        self.take(np.zeros(3), 1.0, UP, STAND)
        self.scale(height / self.height)
        self.move_to([0, 0, 0])

    # -- where it is -------------------------------------------------------------------

    @property
    def size(self) -> float:
        """Length of the body. All other lengths follow from it."""
        return float(np.linalg.norm(self.body.get_end() - self.body.get_start()))

    @property
    def up(self) -> np.ndarray:
        return (self.body.get_end() - self.body.get_start()) / max(self.size, 1e-6)

    @property
    def feet(self) -> np.ndarray:
        """The point on the ground between the feet."""
        hip, up = self.body.get_start(), self.up
        return hip - up * max(float(np.dot(hip - self.limbs[leg].get_end(), up)) for leg in ("left_leg", "right_leg"))

    def take(self, feet: np.ndarray, size: float, up: np.ndarray, pose: dict) -> StickFigure:
        """Stand at a place in a pose. The lower foot always touches the ground."""
        right = np.array([up[1], -up[0], 0.0])
        lengths = {kind: [size * part for part in parts] for kind, parts in _LENGTHS.items()}
        legs = {leg: _limb(np.zeros(3), pose[leg], lengths["leg"], right, up) for leg in ("left_leg", "right_leg")}
        hip = feet + up * max(-float(np.dot(points[-1], up)) for points in legs.values())
        neck, shoulder = hip + up * size, hip + up * size * _SHOULDER
        self.body.set_points_as_corners([hip, neck])
        for leg, points in legs.items():
            self.limbs[leg].set_points_as_corners([hip + p for p in points])
        for arm in ("left_arm", "right_arm"):
            self.limbs[arm].set_points_as_corners(_limb(shoulder, pose[arm], lengths["arm"], right, up))
        circle = self.head[0]
        self.head.scale(self.head_size * size * 2 / max(circle.width, 1e-6), about_point=circle.get_center())
        self.head.shift(neck + up * self.head_size * size - circle.get_center())
        self.pose = dict(pose)
        return self


class Act(Animation):
    """Moves a stick figure. ``motion`` gives the pose and the place for every moment from 0 to 1."""

    def __init__(self, figure: StickFigure, motion, run_time: float, rate_func=linear, travels: bool = False, **kwargs):
        self.motion, self.travels = motion, travels
        self.carries: Mobject | None = None  # a speech bubble that moves with the head
        super().__init__(figure, run_time=run_time, rate_func=rate_func, **kwargs)

    def begin(self) -> None:
        f = self.mobject
        self.start = (f.feet, f.size, f.up)
        self.head_before = f.head[0].get_center()
        super().begin()

    def interpolate_mobject(self, alpha: float) -> None:
        feet, size, up = self.start
        pose, shift = self.motion(self.rate_func(alpha))
        self.mobject.take(feet + shift, size, up, {**STAND, **pose})
        if self.carries is not None:
            head = self.mobject.head[0].get_center()
            self.carries.shift(head - self.head_before)
            self.head_before = head


def figures_in(mob: Mobject) -> list[StickFigure]:
    return [m for m in mob.get_family() if isinstance(m, StickFigure)]


def _figure(thing) -> StickFigure:
    found = next((m for m in thing.get_family() if isinstance(m, StickFigure)), None) if isinstance(thing, Mobject) else None
    if found is None:
        raise ValueError(f"Only a stick_figure() can do this, not a {type(thing).__name__}.")
    return found


def _ease(alpha: float, edge: float = 0.2) -> float:
    """0 at the start and end, 1 in between, so poses begin and end standing."""
    return smooth(min(1.0, alpha / edge, (1 - alpha) / edge))


def _blend(goal: dict, share: float) -> dict:
    return {part: tuple(s + (g - s) * share for s, g in zip(STAND[part], goal[part])) for part in goal}


def _bubble_places(figure: StickFigure, width: float, height: float):
    center, reach = figure.head[0].get_center(), figure.head[0].width / 2
    side, above = reach + 0.35 + width / 2, reach + 0.35 + height / 2
    return [center + np.array(p) for p in ((side, 0.15, 0), (-side, 0.15, 0), (0, above, 0), (width / 3, above, 0), (-width / 3, above, 0))]


def speech(figure: StickFigure, words: str, others: list[Mobject], area) -> VGroup:
    """A speech bubble next to the head, where it hides the least."""
    taken = [m for m in others if m is not figure]

    def cost(place, width, height) -> float:
        x0, x1, y0, y1 = place[0] - width / 2, place[0] + width / 2, place[1] - height / 2, place[1] + height / 2
        outside = sum(max(0, d) for d in (area.left - x0, x1 - area.right, area.bottom - y0, y1 - area.top - 0.2))
        room = 0.15
        hidden = sum(max(0, min(x1, m.get_right()[0]) - max(x0, m.get_left()[0]) + room)
                     * max(0, min(y1, m.get_top()[1]) - max(y0, m.get_bottom()[1]) + room) for m in taken)
        return 10 * outside + 5 * hidden

    options = []
    for widest in (4.2, 6.5, 2.8):  # a long, flat bubble may fit where a tall one does not
        ink = wrapped_text(words, theme.SMALL + 2, min(widest, area.width - 0.6), color=theme.BACKGROUND, font=theme.FONT)
        size = ink.width + 0.6, ink.height + 0.5
        options += [(cost(place, *size), i, place, ink, size) for i, place in enumerate(_bubble_places(figure, *size))]
    _, _, place, ink, (width, height) = min(options, key=lambda o: o[0])
    # Stay on screen, even if that means coming closer to the head.
    place = np.array([np.clip(place[0], area.left + width / 2, area.right - width / 2),
                      np.clip(place[1], area.bottom + height / 2, area.top + 0.2 - height / 2), 0])
    bubble = RoundedRectangle(corner_radius=0.22, width=width, height=height, stroke_width=0, fill_color=theme.INK, fill_opacity=1).move_to(place)
    group = VGroup(_tail(figure, bubble), bubble, ink.move_to(bubble).set_z_index(1))
    group.speaker = figure
    return group


def _tail(figure: StickFigure, bubble: Mobject) -> Polygon:
    """The small triangle that points from the bubble to the head."""
    head = figure.head[0]
    way = head.get_center() - bubble.get_center()
    across = abs(way[0]) / bubble.width > abs(way[1]) / bubble.height
    if across:
        edge, spread = bubble.get_edge_center([np.sign(way[0]), 0, 0]), np.array([0, 0.13, 0])
        inward = np.array([-np.sign(way[0]) * 0.05, 0, 0])
    else:
        edge = bubble.get_edge_center([0, np.sign(way[1]), 0]) + np.array([np.clip(way[0], -bubble.width / 3, bubble.width / 3), 0, 0])
        spread, inward = np.array([0.13, 0, 0]), np.array([0, -np.sign(way[1]) * 0.05, 0])
    toward = head.get_center() - edge
    tip = head.get_center() - toward / max(np.linalg.norm(toward), 1e-6) * (head.width / 2 + 0.08)
    return Polygon(edge + spread + inward, edge - spread + inward, tip, stroke_width=0, fill_color=theme.INK, fill_opacity=1)


@forgiving
def stick_figure(name="", color=None, height: float = 3.3) -> StickFigure:
    """A person. With the name of a head the user added, that photo is the head."""
    from .icons import is_animal_or_plant

    if not pictures.exists(name) and is_animal_or_plant(name):
        raise ValueError(f'"{name}" is not a person. Draw it with icon("{name}").')
    return StickFigure(name, color, height)


@forgiving
def walk(figure, to=None, run_time: float | None = None) -> Act:
    """Animation: walk by a distance such as RIGHT * 3, or until next to an object."""
    figure = _figure(figure)
    if isinstance(to, Mobject):
        side = 1 if to.get_center()[0] >= figure.get_center()[0] else -1
        gap = side * (to.get_center()[0] - figure.get_center()[0]) - (to.width + figure.width) / 2 - 0.35
        way = np.array([side * max(gap, 0), 0, 0])
    else:
        way = np.array([2.0, 0, 0] if to is None else [*np.array(to, dtype=float)[:2], 0])
    distance = float(np.linalg.norm(way))
    steps = max(1, round(distance / (figure.size * 0.85)))
    ahead = 1 if way[0] >= 0 else -1

    def motion(alpha):
        turn, share = PI * steps * alpha, _ease(alpha, 0.12)

        def leg(phase):
            thigh = 27 * math.sin(phase)
            return ahead * thigh, ahead * (thigh - 34 * max(0.0, math.cos(phase)))

        swing = 26 * math.sin(turn)
        goal = {"left_leg": leg(turn), "right_leg": leg(turn + PI),
                "left_arm": (-ahead * swing, ahead * (18 - swing)), "right_arm": (ahead * swing, ahead * (18 + swing))}
        return _blend(goal, share), way * alpha

    return Act(figure, motion, run_time or min(5.0, max(1.0, distance / 1.8)), travels=True)


@forgiving
def wave(figure, run_time: float = 2.0) -> Act:
    """Animation: wave hello."""
    def motion(alpha):
        return _blend({"right_arm": (98, 150 + 22 * math.sin(6 * PI * alpha))}, _ease(alpha)), np.zeros(3)
    return Act(_figure(figure), motion, run_time)


@forgiving
def jump(figure, run_time: float = 1.0, height: float | None = None) -> Act:
    """Animation: jump for joy."""
    figure = _figure(figure)
    top = height or figure.size * 0.7

    def motion(alpha):
        crouch = max(0.0, 1 - abs(alpha - 0.12) / 0.12, 1 - abs(alpha - 0.9) / 0.1)
        air = min(1.0, max(0.0, (alpha - 0.24) / 0.56))
        share = math.sin(PI * air)
        pose = _blend({"left_arm": (-108, -140), "right_arm": (108, 140)}, share)
        pose |= {"left_leg": (-13 - 32 * crouch, -8 + 34 * crouch), "right_leg": (13 + 32 * crouch, 8 - 34 * crouch)}
        return pose, UP * top * 4 * air * (1 - air)

    return Act(figure, motion, run_time)


@forgiving
def point_at(figure, thing, run_time: float = 1.0) -> Act:
    """Animation: raise an arm towards an object and keep it there."""
    figure = _figure(figure)
    goal = thing.get_center() if isinstance(thing, Mobject) else np.array([*thing[:2], 0], dtype=float)
    way = goal - (figure.body.get_start() + figure.up * figure.size * _SHOULDER)
    angle = math.degrees(math.atan2(way[0], -way[1]))
    arm = "right_arm" if way[0] >= 0 else "left_arm"
    angle = float(np.clip(angle, 35, 150) if arm == "right_arm" else np.clip(angle, -150, -35))
    before = figure.pose[arm]

    def motion(alpha):
        share = smooth(alpha)
        return {arm: tuple(b + (angle - b) * share for b in before)}, np.zeros(3)

    return Act(figure, motion, run_time)
