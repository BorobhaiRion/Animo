"""Six more ready-made ways to explain. Each picture knows its own moments: ``go(scene, 0)``, ``go(scene, 1)`` and so on, one for each sentence.

The AI only says what is in them. What moves, how, and where it stands is worked out here, so it cannot go wrong.
"""

from __future__ import annotations

import numpy as np
from manim import DOWN, LEFT, ORIGIN, RIGHT, UP, Arrow, Circle, Create, DashedLine, Dot, FadeIn, FadeOut, Flash, GrowFromPoint, LaggedStart, Line, MoveAlongPath, Rectangle, RoundedRectangle, Text, VGroup, linear, smooth

from clawkit_words import COLOURS, colour_in

from . import known, theme
from .layout import building_area, wrapped_text
from .works import _picture, _tint

AMOUNT = {"none": 0, "few": 1, "some": 2, "many": 3}


def _words(text, size, width, color=None, bold=False):
    return wrapped_text(str(text)[:1].upper() + str(text)[1:], size, width, color=color or theme.INK, font=theme.FONT, **({"weight": "BOLD"} if bold else {}))


def _place(name: str, draw: str, size: float = 0.95, width: float = 2.4, side=DOWN) -> VGroup:
    """A round plate with a drawing and its name. Without a drawing, the name stands on the plate."""
    plate = Circle(radius=size, color=theme.MUTED, stroke_width=4).set_fill(theme.PANEL, 1)
    drawn = _picture(draw, name, 1.2 * size)
    if drawn is None:
        return VGroup(plate, _words(name, theme.SMALL, size * 1.45, bold=True))
    drawn.scale(min(1, 0.92 * size / max(np.hypot(drawn.width, drawn.height) / 2, 0.01)))  # a wide one stays on the plate too
    if not known.labels:
        return VGroup(plate, drawn, VGroup())
    return VGroup(plate, drawn, _words(name, theme.SMALL, width, bold=True).next_to(plate, side, buff=0.14))


def _own(words, index: int):
    """The colour that the words name, such as "Red team", or the usual one."""
    from .stage import _colour

    named = _colour(colour_in(str(words)))
    return theme.ACCENTS[index] if named is None else named


def _lit(place: VGroup, on: bool):
    return place[0].animate.set_stroke(theme.ACCENTS[1] if on else theme.MUTED, 9 if on else 4)


def _fly(scene, start, end, color, count: int = 5, time: float = 1.6, fade: bool = True) -> None:
    """Small dots from one point to another."""
    line = Line(start, end)
    dots = [Dot(radius=0.12, color=color).move_to(start).set_z_index(3) for _ in range(count)]
    if scene.travels is not None:
        scene.travels += [Dot(radius=0.12, color=color).move_to(line.point_from_proportion(t)) for t in (0.2, 0.4, 0.6, 0.8)]
    scene.play(LaggedStart(*(MoveAlongPath(d, line, rate_func=linear) for d in dots), lag_ratio=0.2, run_time=time))
    if fade:
        scene.play(*(FadeOut(d) for d in dots), run_time=0.25)


def _ready(group: VGroup, go, aim=None) -> VGroup:
    group.claw_go = go
    if aim:  # where the camera looks at each moment: things and how close, one after the other. No things: everything
        group.claw_aim = aim
    return group


def way(names, draws=(), carries=(), travels=True, link=True) -> VGroup:
    """3 to 5 places in a row. Something travels from one to the next, or one thing causes the next. ``carries`` is what goes on from each place.
    Without ``link`` they only stand side by side, like the points of a text."""
    names = [str(n) for n in names][:6]
    count, area = len(names), building_area()
    draws, carries = [*draws, *[""] * count][:count], [*carries, *[""] * count][:count - 1]
    wide = area.width > area.height
    span = (area.width - 0.4) / count if wide else (area.height - 0.3) / count
    size = min(0.95, span * 0.34 if wide else span * 0.36)
    places, arrows, notes = VGroup(), VGroup(), VGroup()
    for i, (name, draw) in enumerate(zip(names, draws)):
        place = _place(name, draw, size, span * 0.92 if wide else area.width - 2 * size - 1.2, DOWN if wide else RIGHT)
        places.add(place.shift((RIGHT if wide else DOWN) * i * span - place[0].get_center()))
    for a, b, what in zip(places, places[1:], carries):
        toward = RIGHT if wide else DOWN
        arrow = Arrow(a[0].get_center() + toward * (size + 0.08), b[0].get_center() - toward * (size + 0.08), buff=0, color=_tint(str(what), 0), stroke_width=8, max_tip_length_to_length_ratio=0.3, max_stroke_width_to_length_ratio=20)
        arrows.add(arrow if link else Line(arrow.get_start(), arrow.get_end(), color=theme.MUTED, stroke_width=3))
        if str(what).strip():
            note = _words(what, theme.SMALL - 2, span * 0.8 if wide else area.width / 2 - 0.6)
            notes.add(note.next_to(arrow, UP, buff=size + 0.12 if wide else 0) if wide else note.next_to(arrow, LEFT, buff=0.25))
        else:
            notes.add(VGroup())
    group = VGroup(arrows, places, notes)
    for later in (*places[1:], *arrows, *notes):
        later.set_opacity(0.22)

    def go(scene, n: int) -> None:
        n = min(n, count - 1)
        if n:
            line, note = arrows[n - 1], notes[n - 1]
            scene.play(line.animate.set_opacity(1), *([note.animate.set_opacity(1)] if len(note) else []), _lit(places[n - 1], False), run_time=0.5)
            if travels:
                _fly(scene, line.get_start(), line.get_end(), theme.INK, 4, 1.2)
        scene.play(places[n].animate.set_opacity(1), run_time=0.5)
        scene.play(_lit(places[n], True), run_time=0.4)

    def aim(n: int) -> list:  # along the way, always with the place before
        n = min(n, count - 1)
        return [([*places[max(0, n - 1):n + 1], *notes[max(0, n - 1):n]], 1.7)]
    return _ready(group.center(), go, aim)


def mix(names, draws=(), result="", result_draw="", what="") -> VGroup:
    """2 or 3 things come together, and something new appears. ``what`` is what they need for it, such as "heat"."""
    names = [str(n) for n in names][:3]
    count, area = len(names), building_area()
    draws = [*draws, *[""] * count][:count]
    wide = area.width > area.height * 1.1
    size = 0.85 if count == 3 else 1.0
    step = min(size * 2 + 0.9, (area.width * 0.6) / count) if wide else min(size * 2 + 0.45, area.width / count)
    size = min(size, step * 0.38)
    parts, signs = VGroup(), VGroup()
    for i, (name, draw) in enumerate(zip(names, draws)):
        place = _place(name, draw, size, step * 0.92)
        parts.add(place.shift(RIGHT * i * step - place[0].get_center()))
        if i:
            signs.add(Text("+", font_size=theme.TITLE, color=theme.INK, font=theme.FONT).move_to([(i - 0.5) * step, 0, 0]))
    new = _place(result, result_draw, min(1.35, size * 1.5), 3)
    last = parts[-1][0].get_center()
    if wide:
        arrow = Arrow(last + RIGHT * (size + 0.2), last + RIGHT * (size + 1.7), buff=0, color=theme.ACCENTS[1], stroke_width=10, max_stroke_width_to_length_ratio=20)
        new.shift(arrow.get_end() + RIGHT * (new[0].width / 2 + 0.2) - new[0].get_center())
    else:
        middle = np.array([(count - 1) * step / 2, 0, 0])
        arrow = Arrow(middle + DOWN * (size + 0.9), middle + DOWN * (size + 2.1), buff=0, color=theme.ACCENTS[1], stroke_width=10, max_stroke_width_to_length_ratio=20)
        new.shift(arrow.get_end() + DOWN * (new[0].height / 2 + 0.2) - new[0].get_center())
    note = _words(what, theme.SMALL, 2.2, color=theme.ACCENTS[1], bold=True) if str(what).strip() else VGroup()
    if len(note):
        note.next_to(arrow, UP if wide else RIGHT, buff=0.15)
    group = VGroup(parts, signs, arrow, note, new)
    group[2:].set_opacity(0)
    group.claw_hidden = True

    def go(scene, n: int) -> None:
        if n < count:
            scene.play(*(_lit(p, i == n) for i, p in enumerate(parts)), run_time=0.5)
            scene.play(Flash(parts[n][0].get_center(), color=theme.ACCENTS[1], line_length=0.2, flash_radius=size + 0.15), run_time=0.6)
        elif n == count:
            copies = [p[:2].copy().set_z_index(4) for p in parts]
            scene.play(*(_lit(p, False) for p in parts), arrow.animate.set_opacity(1), *([note.animate.set_opacity(1)] if len(note) else []), run_time=0.5)
            scene.play(*(c.animate.move_to(new[0].get_center()).scale(0.5) for c in copies), run_time=1.3, rate_func=smooth)
            scene.play(*(FadeOut(c, scale=0.3) for c in copies), new.animate.set_opacity(1), run_time=0.7)
            scene.play(Flash(new[0].get_center(), color=theme.ACCENTS[1], line_length=0.35, num_lines=16, flash_radius=new[0].width / 2 + 0.1), _lit(new, True), run_time=0.7)
        else:
            scene.play(new[0].animate.scale(1.12), run_time=0.4)
            scene.play(new[0].animate.scale(1 / 1.12), run_time=0.4)
    return _ready(group.center(), go, lambda n: [([parts[n]], 1.5)] if n < count else [([], 1)] if n == count else [([new], 1.5)])


def forces(name, draw="", one="", other="", steps=(), around="", sideways=False) -> VGroup:
    """Two pushes on one thing, up and down, or left and right. ``steps`` has the strength of both for each moment. The stronger one moves it.
    ``around`` "water" puts it into water, so it floats, hangs or sinks."""
    area = building_area()
    water = "water" in str(around).lower() and not sideways
    tall, wide = min(area.height - 0.3, 5.2), min(area.width - 0.4, 9)
    along = RIGHT if sideways else UP
    room = Rectangle(width=min(wide, 6.4), height=tall * 0.72, stroke_width=0, fill_color=theme.ACCENTS[0], fill_opacity=0.3).align_to([0, -tall / 2, 0], DOWN) if water else VGroup()
    surface = Line(room.get_corner(UP + LEFT), room.get_corner(UP + RIGHT), color=theme.ACCENTS[0], stroke_width=5) if water else Line(LEFT * wide / 2, RIGHT * wide / 2, color=theme.MUTED, stroke_width=4).shift(DOWN * (0.85 if sideways else tall / 2))
    thing = _picture(draw, name, 1.5)
    thing = thing if thing is not None else _place(name, "", 0.8)
    label = _words(name, theme.SMALL, 2.2, bold=True) if len(thing) != 2 or thing[0].width < 1.59 else VGroup()
    body = VGroup(thing, *([label.next_to(thing, DOWN if sideways else RIGHT, buff=0.12)] if len(label) else []))
    reach = wide * 0.24 if sideways else tall * 0.2
    where = {1: surface.get_center()[1] - 0.25 if water else reach, 0: -0.35 if water else 0, -1: room.get_bottom()[1] + 0.85 if water else -reach}

    def spot(way: int):
        return np.array([where[way], 0, 0]) if sideways else np.array([0, where[way], 0])

    amounts = [(AMOUNT.get(str(a), 2), AMOUNT.get(str(b), 2)) for a, b in steps] or [(2, 2)]
    ways, now = [], 0
    for a, b in amounts:
        now = now if a == b and ways else (a > b) - (a < b)
        ways.append(now)

    def arrows(n: int):
        a, b = amounts[min(n, len(amounts) - 1)]
        centre, half = spot(ways[min(n, len(ways) - 1)]), (thing.width if sideways else thing.height) / 2 + 0.08
        found = VGroup()
        for strength, sign, words, colour in ((a, 1, one, _own(one, 2)), (b, -1, other, _own(other, 3))):
            if strength:
                from_, to = centre - along * sign * (half + 0.35 + 0.42 * strength), centre - along * sign * half
                arrow = Arrow(from_, to, buff=0, color=colour, stroke_width=6 + 4 * strength, max_stroke_width_to_length_ratio=30, max_tip_length_to_length_ratio=0.4)
                note = _words(words, theme.SMALL, 2.3, color=colour, bold=True).next_to(arrow, UP if sideways else LEFT, buff=0.15)
                found.add(VGroup(arrow, note.align_to(arrow, RIGHT if sign > 0 else LEFT) if sideways else note))
        return found

    body.shift(spot(ways[0]) - thing.get_center())
    held = {"arrows": arrows(0)}
    group = VGroup(room, surface, body, held["arrows"])
    whole = VGroup(*(arrows(n) for n in range(len(amounts))))  # room for every moment
    frame = Rectangle(width=max(whole.width, group.width), height=max(whole.height, group.height), stroke_width=0, fill_opacity=0).move_to(VGroup(whole, group).get_center())
    group.add(frame)

    def go(scene, n: int) -> None:
        if n == 0 or n >= len(amounts):
            scene.play(*(a[0].animate(rate_func=lambda t: np.sin(np.pi * t)).scale(1.15) for a in held["arrows"]), run_time=0.8)
            return
        fresh, scale = arrows(n), group.claw_scale if hasattr(group, "claw_scale") else 1
        move = (spot(ways[n]) - spot(ways[n - 1])) * scale
        fresh.scale(scale, about_point=ORIGIN).shift(frame.get_center() - frame_start * scale)
        scene.play(FadeOut(held["arrows"]), run_time=0.3)
        scene.play(FadeIn(fresh), body.animate.shift(move) if np.linalg.norm(move) > 0 else thing.animate(rate_func=lambda t: np.sin(np.pi * t)).scale(1.06), run_time=1.3)
        held["arrows"] = fresh
        group.add(fresh)
    frame_start, width = frame.get_center().copy(), frame.width

    def ready() -> None:
        group.claw_scale = frame.width / width
    group.claw_placed = ready
    return _ready(group, go, lambda n: [([], 1)] if n else [([body, held["arrows"]], 1.35)])


def barrier(source, source_draw="", target="", target_draw="", wall="", wall_draw="", what="", steps=()) -> VGroup:
    """Something goes from one side to the other, until something in between stops it. ``steps`` says for each moment whether the wall is there and how much gets through."""
    area = building_area()
    wide = min(area.width - 0.4, 10.4)
    upright = area.width < area.height * 1.1
    along = DOWN if upright else RIGHT
    reach = (min(area.height - 0.6, 7) if upright else wide) / 2 - 1.1
    a, b = _place(source, source_draw, 1.0, 3, RIGHT if upright else DOWN), _place(target, target_draw, 1.0, 3, RIGHT if upright else DOWN)
    a.shift(-along * reach - a[0].get_center())
    b.shift(along * reach - b[0].get_center())
    colour = _tint(str(what), 1)
    slab = RoundedRectangle(corner_radius=0.12, width=3.2 if upright else 0.42, height=0.42 if upright else 3.2, stroke_width=0, fill_color=theme.ACCENTS[4], fill_opacity=1)
    drawn = _picture(wall_draw, wall, 1.15)
    name = _words(wall, theme.SMALL, 2.6, color=theme.ACCENTS[4], bold=True)
    block = VGroup(slab, *([drawn.move_to(slab)] if drawn is not None else []), name.next_to(slab, LEFT if upright else UP, buff=0.15))
    told = " ".join(w for w in str(what).split() if w.lower() not in COLOURS)  # everybody sees that the rays are yellow
    note = _words(told, theme.SMALL, 2.6, color=colour, bold=True).next_to(a[0], RIGHT if not upright else LEFT, buff=0.2).shift((UP if not upright else ORIGIN) * 1.2) if told else VGroup()
    states = [(bool(w), AMOUNT.get(str(t), 3)) for w, t in steps] or [(False, 3), (True, 0)]
    group = VGroup(a, b, note, block)
    there = {"now": states[0][0]}
    if not there["now"]:
        block.set_opacity(0)

    def go(scene, n: int) -> None:
        on, through = states[min(n, len(states) - 1)]
        if on != there["now"]:
            scene.play(block.animate.set_opacity(1 if on else 0), run_time=0.7)
            there["now"] = on
        side = (b[0].get_center() - a[0].get_center()) / np.linalg.norm(b[0].get_center() - a[0].get_center())
        across = np.array([-side[1], side[0], 0])
        start, end = a[0].get_center() + side * a[0].width / 2, b[0].get_center() - side * b[0].width / 2
        stop = slab.get_center() - side * (0.35 * a[0].width / 2 + 0.2)
        passing = [i for i in range(6) if (i % 2 == 0 if through == 2 else i == 2 if through == 1 else through == 3)] if on else list(range(6))
        dots = [Dot(radius=0.13, color=colour).move_to(start + across * (i - 2.5) * 0.28 * a[0].width / 2).set_z_index(3) for i in range(6)]
        scene.add(*dots)
        half = [d.get_center() + side * np.linalg.norm(stop - start) for d in dots]
        scene.play(*(d.animate(rate_func=linear).move_to(p) for d, p in zip(dots, half)), run_time=1.0)
        if scene.travels is not None:
            scene.travels += [d.copy() for d in dots] + [Dot(radius=0.13, color=colour).move_to(p + side * np.linalg.norm(end - stop) * 0.6) for i, p in enumerate(half) if i in passing]
        scene.play(*(d.animate(rate_func=linear).move_to(p + side * (np.linalg.norm(end - stop) if i in passing else -0.9 * a[0].width / 2)) for i, (d, p) in enumerate(zip(dots, half))), run_time=1.0)
        scene.play(*(FadeOut(d) for d in dots), *([_lit(b, True)] if passing else [_lit(b, False)]), run_time=0.4)
    return _ready(group.center(), go)


def race(one, one_draw="", other="", other_draw="", start="", start_draw="", goal="", goal_draw="") -> VGroup:
    """Two things on the same way. The first one is much faster."""
    area = building_area()
    wide, upright = min(area.width - 0.4, 11), area.width < area.height * 1.1
    a, b = (_place(n, d, 0.8, 2) for n, d in ((start, start_draw), (goal, goal_draw)))
    length = wide - 1.8
    a.shift(LEFT * length / 2 - a[0].get_center())
    b.shift(RIGHT * length / 2 - b[0].get_center())
    lanes, runners = VGroup(), VGroup()
    gap = 1.5 if upright else 1.05
    for n, (name, draw) in enumerate(((one, one_draw), (other, other_draw))):
        y, colour = gap * (0.5 - n) * 1.25, theme.ACCENTS[(1, 0)[n]]
        lane = DashedLine([-length / 2 + 1.35, y, 0], [length / 2 - 1.35, y, 0], color=colour, stroke_width=4, dash_length=0.18)
        drawn = _picture(draw, name, 0.8)
        runner = VGroup(drawn if drawn is not None else Dot(radius=0.24, color=colour)).move_to(lane.get_start())
        lanes.add(VGroup(lane, _words(name, theme.SMALL, 3, color=colour, bold=True).next_to(lane, UP if n == 0 else DOWN, buff=0.45)))
        runners.add(runner)
    group = VGroup(a, b, lanes, runners)
    done = {"n": 0}

    def go(scene, n: int) -> None:
        begin, end = lanes[0][0].get_start()[0], lanes[0][0].get_end()[0]
        if n == 0:
            scene.play(*(r.animate(rate_func=lambda t: np.sin(np.pi * t)).scale(1.2) for r in runners), _lit(a, True), run_time=0.9)
        elif done["n"] == 0:
            done["n"] = 1
            scene.play(_lit(a, False), run_time=0.2)
            scene.play(runners[0].animate(rate_func=linear).set_x(end), runners[1].animate(rate_func=linear).set_x(begin + (end - begin) * 0.18), run_time=0.9)
            scene.play(_lit(b, True), Flash(runners[0].get_center(), color=theme.ACCENTS[1], line_length=0.2, flash_radius=0.45), runners[1].animate(rate_func=linear).set_x(begin + (end - begin) * 0.3), run_time=0.7)
        elif done["n"] == 1:
            done["n"] = 2
            scene.play(runners[1].animate(rate_func=linear).set_x(end), run_time=2.6)
            scene.play(Flash(runners[1].get_center(), color=theme.ACCENTS[0], line_length=0.2, flash_radius=0.45), run_time=0.6)
        else:
            scene.play(*(r.animate(rate_func=lambda t: np.sin(np.pi * t)).scale(1.15) for r in runners), run_time=0.8)
    return _ready(group.center(), go)


def zoom(name, draw="", inside="", steps=(), color="", other="", other_color="") -> VGroup:
    """A look into a thing. Its tiny parts stand "still", "shake", fly "around", drift "apart", line up "in rows", crowd "together" or "mix" with a few others."""
    area, random = building_area(), np.random.default_rng(5)
    upright = area.width < area.height * 1.1
    big = min(area.height * 0.44, area.width * 0.24, 2.6) if not upright else min(area.width * 0.4, area.height * 0.27)
    thing = _place(name, draw, min(1.25, big * 0.55), 2.8, DOWN if not upright else RIGHT)
    lens = Circle(radius=big, color=theme.ACCENTS[1], stroke_width=8).set_fill(theme.PANEL, 1)
    lens.shift(DOWN * (big + 1.9) if upright else RIGHT * (big + 3.1))
    thing.shift(-thing[0].get_center() + (UP * 0.2 if upright else ORIGIN))
    spot = Circle(radius=0.22, color=theme.ACCENTS[1], stroke_width=6).move_to(thing[0])
    rays = VGroup(*(Line(spot.get_center() + d1, lens.get_center() + d2, color=theme.ACCENTS[1], stroke_width=3, stroke_opacity=0.7) for d1, d2 in (
        ((LEFT * 0.22, LEFT * big), (RIGHT * 0.22, RIGHT * big)) if upright else ((UP * 0.22, UP * big), (DOWN * 0.22, DOWN * big))))).set_z_index(-1)
    title = _words(inside, theme.SMALL, big * 2, color=theme.ACCENTS[1], bold=True).next_to(lens, DOWN, buff=0.15)
    from .stage import _colour

    tint = _colour(str(color).split()[0].lower() if str(color).split() else "") or theme.ACCENTS[0]
    second = _colour(str(other_color).split()[0].lower() if str(other_color).split() else "") or theme.ACCENTS[3]
    if tint == second:  # two kinds that look the same cannot be told apart
        second = next(c for c in (theme.ACCENTS[3], theme.ACCENTS[0], theme.ACCENTS[1]) if c != tint)
    count, few = 16, 5 if str(other).strip() else 0
    size = big * 0.095
    dots = VGroup(*(Dot(radius=size, color=tint) for _ in range(count)))
    guests = VGroup(*(Dot(radius=size * 1.25, color=second) for _ in range(few)))
    key = _words(other, theme.SMALL, big * 2, color=second, bold=True).next_to(title, DOWN, buff=0.08) if few else VGroup()

    def grid(scale: float) -> list:
        return [np.array([(i % 4 - 1.5) * big * 0.32 * scale, (1.5 - i // 4) * big * 0.32 * scale, 0]) for i in range(count)]

    def loose() -> list:
        spots: list = []
        while len(spots) < count:
            p = np.array([*random.uniform(-0.8, 0.8, 2) * big, 0])
            if np.linalg.norm(p) < 0.82 * big and all(np.linalg.norm(p - q) > 0.24 * big for q in spots):
                spots.append(p)
        return spots

    forms = {"still": grid(1), "shake": grid(1.1), "in rows": grid(1), "together": grid(0.72), "apart": loose(), "around": loose(), "mix": loose()}
    outside = [np.array([np.cos(t), np.sin(t), 0]) * big * 0.86 for t in np.linspace(0.3, 0.3 + 2 * np.pi, few, endpoint=False)]
    within = [p * 0.55 for p in outside]
    does = [str(s) if str(s) in forms else "still" for s in steps] or ["still"]
    for d, p in zip(dots, forms[does[0]]):
        d.move_to(lens.get_center() + p)
    for d, p in zip(guests, within if does[0] == "mix" else outside):
        d.move_to(lens.get_center() + p)
    group = VGroup(thing, spot, rays, lens, dots, guests, title, key)
    state, inside_ = {"now": does[0], "open": False}, VGroup(rays, lens, dots, guests, title, key)
    inside_.set_opacity(0)  # first one sees the thing alone, and then what is in it comes out of it
    group.claw_hidden = True

    def open_up(scene) -> None:
        state["open"] = True
        lens.set_stroke(opacity=1).set_fill(theme.PANEL, 1)
        rays.set_stroke(opacity=0.7)
        for m in (dots, guests, title, key):
            m.set_opacity(1)
        scene.play(GrowFromPoint(VGroup(lens, dots, guests), spot.get_center()), *(Create(ray) for ray in rays), *scene.film.whole(1.3), run_time=1.3)
        scene.play(FadeIn(title), *([FadeIn(key)] if len(key) else []), run_time=0.4)

    def go(scene, n: int) -> None:
        what = does[min(n, len(does) - 1)]
        if not state["open"]:
            open_up(scene)
        scale, centre = lens.width / 2 / big, lens.get_center()
        if what != state["now"]:
            scene.play(*(d.animate.move_to(centre + p * scale) for d, p in zip(dots, forms[what])), *(d.animate.move_to(centre + p * scale) for d, p in zip(guests, within if what == "mix" else outside)), run_time=1.2)
            state["now"] = what
        for turn in range(3 if what == "shake" else 2 if what in ("around", "apart", "mix") else 0):
            step = {"shake": 0.07, "around": 0.3, "apart": 0.12, "mix": 0.14}[what] * big * scale
            moves = []
            for i, d in enumerate([*dots, *guests]):
                angle = i * 2.4 + turn * 2.1
                goal = d.get_center() + step * np.array([np.cos(angle), np.sin(angle), 0]) * (1 if turn % 2 == 0 else -1)
                if np.linalg.norm(goal - centre) > 0.84 * big * scale:
                    goal = d.get_center() + (centre - d.get_center()) * 0.25
                moves.append(d.animate(rate_func=linear if what == "around" else smooth).move_to(goal))
            scene.play(*moves, run_time=0.3 if what == "shake" else 0.8)
        if what in ("still", "in rows", "together"):
            scene.play(LaggedStart(*(d.animate(rate_func=lambda t: np.sin(np.pi * t)).scale(1.25) for d in dots), lag_ratio=0.05, run_time=1.0))
    return _ready(group.center(), go, lambda n: [([thing], 1.8)] if n == 0 and not state["open"] else [])
