"""Ready-made moving parts that show how things work. The AI only names what is in them, and the drawing and the movement are always right.

``round_trip``: something goes round and round between 2 to 4 places and changes on its way, such as blood or the water of a heating.
``two_sides``: two sides push against a wall between them. The stronger side wins, such as air inside and outside of a balloon.
"""

from __future__ import annotations

import re

import numpy as np
from manim import DOWN, LEFT, RIGHT, UP, Arrow, Circle, Dot, FadeIn, FadeOut, LaggedStart, MoveAlongPath, RoundedRectangle, Transform, VGroup, VMobject, linear

from clawkit_words import COLOURS, colour_in, drawing_for

from . import theme
from .icons import icon
from .layout import building_area, wrapped_text

_WARM = re.compile(r"\b(warm|hot|heat\w*|boiling|steam)\b", re.I)
_COOL = re.compile(r"\b(cold|cool\w*|chilled|icy|used|poor)\b", re.I)
_FULL = re.compile(r"\b(oxygen|rich|fresh)\b", re.I)
PUSH = {"few": 5, "some": 11, "many": 22}


def _tint(what: str, index: int):
    """Warm is red and cold is blue, everywhere. A colour that is named counts first."""
    from .stage import _colour

    if named := colour_in(what):
        if (c := _colour(named)) is not None:
            return c
    blue, _, _, red, *_ = theme.ACCENTS
    return red if _WARM.search(what) else blue if _COOL.search(what) else red if _FULL.search(what) else theme.ACCENTS[index % 2]


def _picture(draw: str, name: str, height: float):
    if draw == "-":  # the user said that the drawing for this name was wrong
        return None
    found = next((w for w in (draw, name) if w and drawing_for(w)), None)
    if not found:
        return None
    from .stage import _colour, _paint

    drawn, color = icon(drawing_for(found), height=height), _colour(colour_in(found))
    return drawn if color is None or not hasattr(drawn, "picture") else _paint(drawn, color)


def round_trip(names, draws=(), carries=()) -> VGroup:
    """A closed pipe with 2 to 4 places on it. ``carries`` says what leaves each place, such as "warm water"."""
    names = [str(n) for n in names][:4]
    count, area = len(names), building_area()
    draws, carries = [*draws, *[""] * count][:count], [str(c) for c in [*carries, *[""] * count]][:count]
    wide, tall = min(area.width - 2.6, 8.4), min(area.height - 2.2, 3.9 if area.width > area.height * 1.5 else 7)
    flat, size = wide > tall, min(0.95, 0.95 * tall / 2.9) if count == 4 else 0.95
    pipe = RoundedRectangle(corner_radius=min(wide, tall) * 0.32, width=wide, height=tall)
    # Clockwise from the left. Where a place is on the pipe is found by its position, because the drawing program starts somewhere else.
    line = np.array([pipe.point_from_proportion(t) for t in np.linspace(0, 1, 400, endpoint=False)])
    if line[0][0] * line[5][1] - line[0][1] * line[5][0] > 0:
        line = line[::-1]
    spots = {2: [LEFT, RIGHT], 3: [LEFT, RIGHT, DOWN], 4: [LEFT, UP, RIGHT, DOWN]}[max(2, count)]
    at = [int(np.argmin(np.linalg.norm(line - s * [wide / 2, tall / 2, 0], axis=1))) for s in spots[:count]]
    pieces, places, notes = VGroup(), VGroup(), VGroup()
    for i, start in enumerate(at):
        end = at[(i + 1) % count] if count > 1 else start
        steps = (end - start) % len(line) or len(line)
        points = [line[(start + k) % len(line)] for k in range(0, steps + 1, 4)]
        pieces.add(VMobject(stroke_color=_tint(carries[i], i), stroke_width=20, stroke_opacity=0.55).set_points_smoothly(points))
        if carries[i].strip():
            middle = line[(start + steps // 2) % len(line)]
            note = wrapped_text(carries[i][:1].upper() + carries[i][1:], theme.SMALL, 3.2 if flat else max(1.3, wide / 2 - 0.6), color=theme.INK, font=theme.FONT)
            if flat and (count == 4 or count == 3 and middle[1] < 0):  # outside the pipe, because the names of the places need the room inside
                inside = [np.sign(middle[0]) * max(0.0, 2.1 + note.width / 2 - abs(middle[0])), np.sign(middle[1]) * (note.height / 2 + 0.3), 0]
            elif flat or count < 3 or count == 3 and middle[1] > 0:
                inside = np.sign(-middle) * [(note.width / 2 + 0.35) * (abs(middle[0]) > wide * 0.4), (note.height / 2 + 0.35) * (abs(middle[1]) > tall * 0.4), 0]
            else:  # a tall ring has its room in the middle of each side
                inside = np.sign(-middle) * [note.width / 2 + 0.3, max(0.0, abs(middle[1]) - tall / 2 + 1.9), 0]
            notes.add(note.move_to(middle + inside))
    for i, (name, draw) in enumerate(zip(names, draws)):
        plate = Circle(radius=size, color=theme.MUTED, stroke_width=4).set_fill(theme.PANEL, 1)
        drawn = _picture(draw, name, 1.2 * size)
        side = spots[i] is LEFT or spots[i] is RIGHT  # the pipe goes on below these, so their names stand inside the ring
        label = wrapped_text(name, theme.SMALL, 1.25 if drawn is None else max(1.0, min(2.2, wide / 2 - 1.25)) if side else 2.4, color=theme.INK, font=theme.FONT, weight="BOLD")
        place = VGroup(plate, *([drawn, label.next_to(plate, DOWN, buff=0.12)] if drawn is not None else [label]))
        spot = line[at[i]]
        place.shift(spot - plate.get_center())
        if drawn is not None and spots[i] is UP:
            label.next_to(plate, UP, buff=0.12)
        elif drawn is not None and side:
            label.next_to(plate, -spots[i], buff=0.18)
        places.add(place)
    group = VGroup(pieces, places, notes)
    group.pieces, group.places, group.claw_trip = pieces, places, names
    return group


def go(scene, trip: VGroup, name: str = "") -> None:
    """The stuff in the pipe moves on: from one place to the next one, or once around everywhere."""
    chosen = [i for i, n in enumerate(trip.claw_trip) if n.lower() == name.lower()] or range(len(trip.claw_trip))
    paths = [trip.pieces[i] for i in chosen]
    if len(chosen) == 1:
        plate = trip.places[chosen[0]][0]
        scene.play(plate.animate.set_stroke(theme.ACCENTS[1], 9), run_time=0.4)
    dots = [[Dot(radius=0.13, color=theme.INK).move_to(p.get_start()).set_z_index(1) for _ in range(6)] for p in paths]
    for p in trip.places:
        p.set_z_index(2)
    if scene.travels is not None:
        scene.travels += [Dot(radius=0.13, color=theme.INK).move_to(p.point_from_proportion(t)) for p in paths for t in (0.25, 0.4, 0.55, 0.7)]
    scene.play(*(LaggedStart(*(MoveAlongPath(d, p, rate_func=linear) for d in some), lag_ratio=0.18, run_time=2.6) for some, p in zip(dots, paths)))
    scene.play(*(FadeOut(d) for some in dots for d in some), *([trip.places[chosen[0]][0].animate.set_stroke(theme.MUTED, 4)] if len(chosen) == 1 else []), run_time=0.3)


def two_sides(left, right, push=("some", "some"), wall="", draws=("", ""), open=False) -> VGroup:  # noqa: A002 - the word people use
    """Two sides full of small particles with a wall between them. More particles push harder, so the wall bends to the other side."""
    area, random = building_area(), np.random.default_rng(7)
    wide, tall = min(area.width - 0.6, 9.6), min(area.height - 2.6, 3.5)
    counts = [PUSH.get(str(p).lower(), 11) for p in push][:2]
    if open:  # through a hole, both sides become the same
        counts = [round(sum(counts) / 2)] * 2
    lean = float(np.clip((counts[0] - counts[1]) / 17, -1, 1)) * min(1.1, wide * 0.12)
    frame = RoundedRectangle(corner_radius=0.3, width=wide, height=tall, color=theme.MUTED, stroke_width=5).set_fill(theme.PANEL, 0.6)
    top, bottom = np.array([0, tall / 2, 0]), np.array([0, -tall / 2, 0])

    def curve(a: float, b: float) -> VMobject:
        points = [top + (bottom - top) * t + RIGHT * lean * np.sin(np.pi * t) for t in np.linspace(a, b, 9)]
        return VMobject(stroke_color=theme.ACCENTS[1], stroke_width=12).set_points_smoothly(points)

    skin = VGroup(curve(0, 0.36), curve(0.64, 1)) if open else VGroup(curve(0, 0.5), curve(0.5, 1))
    dots, arrows, heads = VGroup(), VGroup(), VGroup()
    for side, (name, draw, count) in enumerate(zip((left, right), draws, counts)):
        sign, colour = (-1, 1)[side], theme.ACCENTS[(0, 3)[side]]
        room = wide / 2 - 0.35
        spots, tries = [], 0
        while len(spots) < count:
            tries += 1
            y = random.uniform(-tall / 2 + 0.25, tall / 2 - 0.25)
            edge = lean * np.sin(np.pi * (0.5 - y / tall))
            x = random.uniform(0.3, room) * sign
            if (x - edge) * sign > 0.28 and (tries > 900 or all(np.hypot(x - a, y - b) > 0.42 for a, b in spots)):
                spots.append((x, y))
        dots.add(VGroup(*(Dot([x, y, 0], radius=0.11, color=colour) for x, y in spots)))
        if not open:
            size = {5: 0.7, 11: 1.25, 22: 2.0}[count]
            tip = np.array([lean + sign * 0.18, 0, 0])
            arrows.add(Arrow(tip + RIGHT * sign * size, tip, buff=0, color=theme.INK, stroke_width=5 + size * 5, max_stroke_width_to_length_ratio=20, max_tip_length_to_length_ratio=0.4).set_z_index(2))
        head = wrapped_text(str(name), theme.BODY, wide / 2 - 1.3, color=colour, font=theme.FONT, weight="BOLD")
        drawn = _picture(str(draw), "", 0.95) if draw else None
        head = VGroup(*([drawn] if drawn is not None else []), head).arrange(RIGHT, buff=0.2)
        heads.add(head.next_to(frame, UP, buff=0.22).set_x(sign * wide / 4))
    under = wrapped_text(str(wall), theme.SMALL, 4, color=theme.ACCENTS[1], font=theme.FONT, weight="BOLD").next_to(frame, DOWN, buff=0.18) if str(wall).strip() else VGroup()
    group = VGroup(frame, skin, dots, arrows, heads, under)
    group.dots, group.claw_sides, group.claw_room = dots, (str(left), str(right), str(wall)), (frame, skin)
    return group


def change_sides(scene, old: VGroup, new: VGroup) -> None:
    """The same two sides with another push. Particles come or go, and then the wall gives way."""
    leaving, coming, staying = [], [], []
    for a, b in zip(old.dots, new.dots):
        staying += list(zip(a, b))
        leaving += list(a[len(b):])
        coming += list(b[len(a):])
    if leaving or coming:
        scene.play(*(FadeOut(d, scale=0.3) for d in leaving), *(FadeIn(d, scale=0.3) for d in coming), run_time=0.9)
    arrows = [FadeOut(old[3])] if len(old[3]) else []
    scene.play(*(Transform(a, b) for a, b in staying), Transform(old[1], new[1]), *arrows, run_time=1.1)
    scene.remove(*old.get_family(), *(m for a, _ in staying for m in a.get_family()), *coming)
    scene.add(new)


def bounce(scene, sides: VGroup) -> None:
    """The particles fly around on their side. A picture that stands still would not show that they push."""
    for turn in (1, 2):
        moves = []
        for side in sides.dots:
            places = [d.get_center() for d in side]
            for d, target in zip(side, places[turn:] + places[:turn]):
                gap = target - d.get_center()
                moves.append(d.animate(rate_func=linear).shift(gap / max(np.linalg.norm(gap), 1e-6) * min(np.linalg.norm(gap), 0.3)))
        scene.play(*moves, run_time=0.7)
